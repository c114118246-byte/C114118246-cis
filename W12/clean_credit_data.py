import pandas as pd
import numpy as np

RANDOM_SEED = 42  # 固定 seed，任何隨機步驟都要用它，確保可重現
np.random.seed(RANDOM_SEED)

SOURCE_FILE = "credit-dirty.csv"
CLEAN_FILE = "credit-clean.csv"
QUARANTINE_FILE = "credit-quarantine.csv"
GENERIC_MISSING = {"", "NA", "N/A", "null", "None", "nan", "NaN", "NULL", "?", "??", "-"}


def main():
    # =========================================================
    # 1. 讀取原始資料（純字串模式，避免 pandas 自動轉型掩蓋問題）
    # =========================================================
    df = pd.read_csv(SOURCE_FILE, dtype="string", keep_default_na=False)
    before_count = len(df)
    original_cols = list(df.columns)

    required_cols = ["ID", "PAY_0", "default"]
    missing_cols = sorted(set(required_cols) - set(original_cols))
    if missing_cols:
        raise ValueError(f"缺少必要欄位：{missing_cols}")

    # 加上原始 CSV 列號，方便追蹤與寫入 decision_log.md
    df["source_row"] = range(2, before_count + 2)

    # =========================================================
    # 2. 識別欄位（ID）與列級別異常隔離（不靜默丟棄）
    # 規格：ID 為字串、非空、不重複
    # =========================================================
    id_clean = df["ID"].str.strip()

    # (a) 整列完全重複（保留第一筆，其餘隔離）
    is_exact_dup = df.duplicated(subset=original_cols, keep="first")

    # (b) ID 為空值
    is_blank_id = id_clean.isin(GENERIC_MISSING) & ~is_exact_dup

    # (c) 扣除上述兩者後，同一 ID 出現多筆衝突紀錄
    valid_so_far = ~is_exact_dup & ~is_blank_id
    dup_id_mask = id_clean[valid_so_far].duplicated(keep=False)
    is_conflict_id = pd.Series(False, index=df.index)
    is_conflict_id.loc[dup_id_mask[dup_id_mask].index] = True

    # 彙整隔離資料並記錄原因
    quarantine_mask = is_exact_dup | is_blank_id | is_conflict_id
    quarantine = df[quarantine_mask].copy()
    quarantine["quarantine_reason"] = np.select(
        [is_exact_dup[quarantine_mask], is_blank_id[quarantine_mask], is_conflict_id[quarantine_mask]],
        ["exact_duplicate", "blank_id", "conflicting_id"],
        default="unknown",
    )

    clean = df[~quarantine_mask].copy()

    # 先去除所有欄位前後空白
    for col in original_cols:
        clean[col] = clean[col].str.strip()

    # =========================================================
    # 3. 依 credit_schema.md 逐欄轉換型別、格式與合法範圍
    # =========================================================

    # (1) ID：字串、非空、不重複
    clean["ID"] = clean["ID"].astype("string")

    # (2) AGE：整數、合法範圍 18–100（'unknown'、''、'-1' 等超出範圍或非整數轉為空值）
    age_num = pd.to_numeric(clean["AGE"], errors="coerce")
    age_valid = age_num.where((age_num >= 18) & (age_num <= 100) & (age_num % 1 == 0), np.nan)
    clean["AGE"] = age_valid.astype("Int64")

    # (3) MARITAL_STATUS：類別、僅允許 single / married / divorced（'NULL'、'??' 轉為空值）
    valid_marital = {"single", "married", "divorced"}
    clean["MARITAL_STATUS"] = clean["MARITAL_STATUS"].where(
        clean["MARITAL_STATUS"].isin(valid_marital), pd.NA
    )

    # (4) PAY_0：整數、合法範圍 -2–9（無法判定月數的 'late' 轉為空值）
    pay_num = pd.to_numeric(clean["PAY_0"], errors="coerce")
    pay_valid = pay_num.where((pay_num >= -2) & (pay_num <= 9) & (pay_num % 1 == 0), np.nan)
    clean["PAY_0"] = pay_valid.astype("Int64")

    # (5) BILL_AMT1：數值（'n/a' 與空字串轉為空值）
    clean["BILL_AMT1"] = pd.to_numeric(clean["BILL_AMT1"], errors="coerce")

    # (6) default：整數、0 或 1（目標變數不可有空值，若發現異常則隔離）
    bad_default = ~clean["default"].isin(["0", "1"])
    if bad_default.any():
        bad_rows = clean[bad_default].copy()
        bad_rows["quarantine_reason"] = "invalid_default"
        quarantine = pd.concat([quarantine, bad_rows], ignore_index=True)
        clean = clean[~bad_default].copy()
    clean["default"] = clean["default"].astype("int64")

    # (7) signup_at：時間、統一轉為 ISO-8601 UTC 格式（YYYY-MM-DDTHH:MM:SSZ），'not-a-date' 轉為空值
    signup_raw = clean["signup_at"].replace({"not-a-date": pd.NA, "": pd.NA})
    signup_utc = pd.to_datetime(signup_raw, format="mixed", utc=True, errors="coerce")
    clean["signup_at"] = signup_utc.dt.strftime("%Y-%m-%dT%H:%M:%SZ").astype("string")

    # (8) LEAK_FUTURE_DEFAULT：整數、0 或 1（保留欄位不刪除，於 decision_log 註記資料洩漏）
    clean["LEAK_FUTURE_DEFAULT"] = pd.to_numeric(clean["LEAK_FUTURE_DEFAULT"], errors="coerce").astype("Int64")

    # 移除追蹤用欄位，確保輸出欄位順序與原始資料完全一致
    clean = clean[original_cols]

    # =========================================================
    # 4. 驗證筆數守恆、印出隔離明細與各欄最終缺漏率 (missing_rate)
    # =========================================================
    assert before_count == len(clean) + len(quarantine), "錯誤：筆數加總不符！"

    print("=== [1] 資料列處理摘要 ===")
    print(f"原始總筆數 : {before_count}")
    print(f"乾淨輸出數 : {len(clean)}")
    print(f"隔離資料數 : {len(quarantine)}")
    if len(quarantine) > 0:
        print("隔離原因明細:")
        for reason, cnt in quarantine["quarantine_reason"].value_counts().items():
            print(f"  * {reason}: {cnt} 筆")
        quarantine.to_csv(QUARANTINE_FILE, index=False)

    print("\n=== [2] 輸出檔（credit-clean.csv）各欄規格與缺漏率檢查 ===")
    out_rows = len(clean)
    for col in clean.columns:
        miss_cnt = clean[col].isna().sum()
        miss_rate = (miss_cnt / out_rows) * 100 if out_rows > 0 else 0.0
        print(f"- {col:<20} | 型別: {str(clean[col].dtype):<8} | 缺漏: {miss_cnt:>3} 筆 ({miss_rate:6.2f}%)")

    # =========================================================
    # 5. 輸出最終乾淨檔案
    # =========================================================
    clean.to_csv(CLEAN_FILE, index=False)
    print(f"\n完成！已儲存至 {CLEAN_FILE}")


if __name__ == "__main__":
    main()
