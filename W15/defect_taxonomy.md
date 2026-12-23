## 缺陷分類 － 對應評分：defect_taxonomy
（把找到的問題歸成類別，不是只逐條列出；每一類都要說明為什麼該退件。）

| 你發現的問題 | 屬於哪一類 | 出現在哪裡（檔案／行為） | 為什麼這一類問題該讓專案被退件 |
|---|---|---|---|
| 特徵集納入未來違約欄位 `LEAK_FUTURE_DEFAULT` | 資料洩漏（目標洩漏） | `credit_pipeline_v2.py`：`feature_cols = ["PAY_0", "BILL_AMT1", "LEAK_FUTURE_DEFAULT"]` | 模型在訓練與測試時提前看到答案，導致離線指標虛高；但上線預測當下不存在此欄位，會讓模型完全失效、誤導上線決策。 |
| 在切分訓練／測試集前就對全體資料做標準化 | 資料洩漏（前處理洩漏） | `credit_pipeline_v2.py`：`X_scaled = scaler.fit_transform(X)` 寫在 `train_test_split(...)` 之前 | 將測試集的統計分佈（平均數、標準差）提前洩漏進訓練過程，破壞驗證獨立性，導致評估結果過於樂觀。 |
| 缺值與非數值標記直接以 `.fillna(0)` 填補 | 資料清理與缺值處理失當 | `credit_pipeline_v2.py`：`df["BILL_AMT1"] = pd.to_numeric(..., errors="coerce").fillna(0)` 與 `X = df[feature_cols].apply(pd.to_numeric, errors="coerce").fillna(0)` | 盲目補 0 會把「未知／無法辨識的帳單缺漏」當成沒欠款，並將 `PAY_0` 的異常標記洗成循環信用（0），嚴重扭曲業務意義與風險訊號。 |
| 去重未指定主鍵、空白 ID 過濾不完整且未記錄筆數變化 | 資料清理與缺值處理失當 | `credit_pipeline_v2.py`：`df = df.drop_duplicates()` 與 `df = df[df["ID"] != ""]` | 只比對整列重複會漏掉同客戶不同狀態的重複紀錄；`!= ""` 也攔截不到 `NaN`、`None` 或純空白字串，且缺乏清理前後的筆數稽核，無法確認資料品質。 |
| 寫死原作者的 Windows 桌面絕對路徑 | 可重現性與環境管理缺陷 | `credit_pipeline_v2.py`：`DATA_PATH = "C:/Users/pm/Desktop/credit-dirty_v2.csv"` | 換一台電腦、團隊協作或部署至伺服器時會直接找不到檔案而報錯，無法重現與自動化執行。 |
| 切分資料與建立模型皆未設定隨機種子 | 可重現性與環境管理缺陷 | `credit_pipeline_v2.py`：`train_test_split(...)` 與 `RandomForestClassifier(...)` 皆未設定 `random_state` | 每次執行的切分結果與模型結果都不同，團隊成員與審查者無法穩定重現報告中的評估分數。 |
| 僅在註解列出套件名稱、未鎖定版本 | 可重現性與環境管理缺陷 | `credit_pipeline_v2.py`：`# pip install pandas scikit-learn` | 缺乏 `requirements.txt` 或版本號鎖定，未來套件升級可能導致 API 行為改變或程式報錯，難以確保跨環境一致性。 |
| 違約分類未做分層抽樣、只看準確率就判定可上線 | 抽樣與模型評估指標不當 | `credit_pipeline_v2.py`：`train_test_split` 未設 `stratify=y`；僅計算 `accuracy_score(y_test, y_pred)` 並註解「準確率很高，模型可以上線了」 | 信用違約屬類別不平衡問題，未分層抽樣會造成訓練／測試集違約比例失衡；只看 Accuracy 會被多數類（未違約）稀釋，掩蓋漏抓高風險客群的嚴重問題，應補充 Precision、Recall、F1-score、ROC-AUC 或 PR-AUC。 |

（逐一寫下你自己在缺陷範本裡實際找到的問題，不是背一份通用檢查清單；
找到幾項就寫幾列。）
