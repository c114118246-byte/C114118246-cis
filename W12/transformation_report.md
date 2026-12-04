## 轉換摘要 － 對應評分：reproducibility
（數字都從你的清洗程式來：讓程式把處理前後的列數、排除的筆數印出來，再照抄到這裡。）
- 處理前總列數：219　處理後總列數：190
- 被排除／隔離的列數：29　原因：exact_duplicate: 17 筆 blank_id: 12 筆
- 做了哪些轉換（逐步寫，至少三個步驟或三個欄位各自的處理）：
  1. 識別碼與異常列隔離（ID）：以純字串讀取原始資料並編列source_row，去除前後空白後，將完全重複列、空ID列與ID衝突列移至隔離區（不靜默刪除），保留190筆唯一且非空的有效客戶紀錄。
  2. 數值與範圍標準化（AGE、PAY_0、BILL_AMT1）：將 AGE中的 unknown、空字串與超出合法範圍（18–100）的 -1 轉為空值 pd.NA 並轉型為可含空值整數 Int64；將 PAY_0 中無法判斷具體逾期月數的 late 轉為空值（合法範圍 -2–9 轉為 Int64）；將 BILL_AMT1 中的 n/a 與空字串轉為 NaN 並轉為數值型別。
  3. 類別與時間格式統一（MARITAL_STATUS、signup_at、default、LEAK_FUTURE_DEFAULT）**：將 MARITAL_STATUS 的不合法標記 'NULL' 與 '??' 統一轉為空值，僅保留 single／married／divorced；將 signup_at 的 'not-a-date' 轉為空值，其餘混合時間格式統一轉換為 ISO-8601 UTC（YYYY-MM-DDTHH:MM:SSZ）；確認 default 與 LEAK_FUTURE_DEFAULT 為 0/1 整數並完整保留（不整欄刪除）。
- missing_rate：5.44%（核心檢查欄位；全表 8 欄合計為 28.22%）（門檻 < 20%；計算方式與範圍：空值儲存格數 ÷ 總儲存格數。範圍以規格書指定之必要欄位 ID、PAY_0、default 計算為 31 / 570 = 5.44%［其中 PAY_0 單欄為 31 / 190 = 16.32%］；若納入全部 8 個欄位則為 429 / 1520 = 28.22%）
  （算法與範圍問 QA 工程師；實際的數字看繳交後系統量到的結果。）
- random seed：42（固定值，確保重跑結果一致）
  （示範，已填好：清洗程式範本裡的 RANDOM_SEED 就是 42。你改了程式裡的值，這裡要跟著改。）
