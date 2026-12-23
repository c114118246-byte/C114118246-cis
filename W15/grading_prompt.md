## 評分 Prompt（貼你實際拿去調教 AI 品質驗證工程師的完整文字） － 對應評分：prompt_quality

你是嚴格的資料科學 QA，請依以下 8 條獨立規則審查 Python 程式碼，只需條列命中的問題、出錯行與整體判定（通過／退件）：

1. 【目標資料洩漏】：特徵欄位（feature_cols）包含事後結果或未來違約欄位（如 LEAK_FUTURE_DEFAULT）。
2. 【前處理資料洩漏】：在 train_test_split 之前就對全體資料執行 StandardScaler 等 fit 或 fit_transform。
3. 【缺值盲目補 0】：使用 pd.to_numeric(..., errors="coerce") 並直接 .fillna(0)，將缺值或異常標記當作 0 處理。
4. 【資料去重與 ID 過濾不完整】：drop_duplicates() 未指定主鍵 subset=["ID"]，或過濾空白 ID 只寫 != "" 而未處理 NaN/None 與空白字串。
5. 【寫死本機絕對路徑】：DATA_PATH 寫死個人電腦絕對路徑（如 C:/Users/.../Desktop/...），未使用相對路徑或參數。
6. 【缺少隨機種子】：train_test_split 或模型（RandomForestClassifier）未設定 random_state，導致結果無法重現。
7. 【套件版本未鎖定】：僅在註解寫 pip install 套件名稱，未鎖定版本號或缺乏 requirements.txt。
8. 【不平衡分類指標與抽樣不當】：train_test_split 未設定 stratify=y，且僅用 accuracy_score 評估就判定可上線，缺乏 Precision/Recall/F1/AUC。
   
請用以下格式回報：只要觸發任一退件條件，請依「嚴重度（高／中／低）」逐條列出：問題類型、出錯的程式碼／行內容、為什麼會影響可信度或重現性，以及修正建議，最後給出整體判定（通過／退件）。不要自行腦補未寫在程式碼裡的假設。

（每一條檢查項目要具體到「AI 看了程式碼或文件就能判斷」，不能只寫「程式碼要寫得好」
這種無法執行的抽象標準。）
