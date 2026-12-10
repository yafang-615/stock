# V1 驗收紀錄

日期 2026-12-09。環境為 Windows、Python 3.13.5、Node.js 26.13、Flask、SQLite 與桌面 Chrome。瀏覽器測試使用臨時資料庫，沒有寫入展示使用者的歷程。

| 驗收項目 | 實際驗證方法與結果 |
| --- | --- |
| 1 無金鑰 Demo | Flask 整合與瀏覽器實測：展示標記、初始空紀錄及預寫回合。 |
| 2 Live AI | 以 HTTP 替身驗證 Gemini 請求、Schema、圖片與錯誤處理；有效金鑰的供應商端回覆尚未驗證。 |
| 3 選課並學習 | 桌面與手機視窗從首頁進入複利教室，提交作答並開啟圖表。 |
| 4 適性鷹架 | 首次錯誤、連續困難、無先備知識、完整講解、轉入遷移、複述與獨立新情境。 |
| 5 Agent／Skill 紀錄 | 測試觸發六個 Skills，檢查負責角色、狀態、耗時、摘要；瀏覽器檢視 Skills Center。 |
| 6 檔案解析 | 產生兩頁文字 PDF、無文字 PDF、UTF-8 TXT、含逗號的 CSV 與 JPEG/PNG。文字實測；圖片驗證解碼與多模態輸入封包，辨識品質待 Live 測。 |
| 7 真實引用 | 比對回覆片段與資料庫中的文件識別、段落與原文，無命中測資訊不足；額外測模型捏造的 chunkId 遭拒。 |
| 8 模擬器 | 複利兩年 11,025、單利 11,000、股票含息虧 100、配置 4%、通膨與非法值；瀏覽器調本金後查期末值。 |
| 9 測驗 | 六課組卷與計分；瀏覽器送出股票三題並查看逐題結果。 |
| 10 重載 | 同 Cookie 重載後仍有測驗、對話、活動與回饋；過長心跳空檔不計入時間。 |
| 11 隔離 | 第二個匿名 Session 無法讀取片段、刪除教材或看見對話。SQLite 與本機 PostgreSQL 均測資料版本衝突。 |
| 12 服務錯誤 | 模型替身模擬逾時、429、403、無效 JSON 結構；回覆錯誤訊息、保留失敗紀錄且不提交半輪進度。 |
| 13 桌面／手機 | Chrome 1440×850 與 390×850 都走完主流程，檢查七頁無水平溢出與頁面 JS 例外。實體 Safari、手機語音權限與朗讀效果待驗。 |
| 14 金鑰保護 | 模型請求由伺服器傳送；測試金鑰不出現在前端 API 狀態。public/ 建置資產不包含後端設定。 |
| 15 可建置與部署 | npm run build 產出 dist；Flask 由 app.py 匯出。提供 Vercel 設定。未執行遠端部署。 |

## 實際執行結果

啟用本機 PostgreSQL 後執行 unittest discovery，11 項通過（9 項教室 API 整合、1 項雙尺寸瀏覽器流程、1 項 PostgreSQL）。Node 的 3 項公式測試通過。Ruff、9 個 Python 模組的 mypy 檢查、JavaScript 語法檢查、pip check 及靜態建置通過。六個 Skill 目錄均通過 frontmatter 驗證。

## 重現

執行 README 的 lint、mypy、Node 測試、Python unittest 和 build。tests/test_browser.py 會啟動臨時 localhost 伺服器。Windows 可自動選取 Chrome 或 Edge，其餘環境可用 BROWSER_BIN 或 Playwright 安裝的 Chromium。

PostgreSQL 測試可在具備完整 initdb、pg_ctl 與 share/postgres.bki 的環境，設定 TEST_LOCAL_POSTGRES=1 再執行全套測試。測試建立隔離叢集、亂數密碼與隨機 loopback 埠，完成後停止。此次實測 PostgreSQL 18.1、本地 SCRAM，核對 private schema、兩個 Session、額度更新與舊版本寫入被拒。本機測試連線關閉 TLS；程式對正式連線要求 SSL。Supabase 交易池、TLS 憑證與 Vercel Preview 尚待小組帳號複驗。

## 外部服務複驗步驟

1. 在 Preview 設定自己的 DATABASE_URL、GEMINI_MODEL 與 GEMINI_API_KEY。開啟教室，確認模式並送出「請換一種方式解釋」；核對教師摘要及模型服務端用量。
2. 上傳一張帶有已知標題與刻度的 PNG，在預覽比對辨識結果。以該圖建立主題並詢問圖中文字，核對來源。
3. 在第二個瀏覽器確認看不到第一個瀏覽器的檔案。重新部署 Preview，再用第一個瀏覽器檢查紀錄。
4. 在實體手機測試朗讀停止、麥克風拒絕權限與文字替代，記錄瀏覽器、作業系統、日期與觀察結果。

## 階段檢查紀要

初次建立靜態骨架時建置成功，JS 檢查因 tests/ 尚未建立而失敗。加入課程、公式與測試後重跑通過。建立後端時 mypy 找到資料庫型別聯集、模型多模態欄位與片段型別註記問題，已修正。整合時一併驗證教學、教材、評量與紀錄。瀏覽器測試曾在頁面切換完成前操作舊輸入框，已改為等待目標頁面的標題後實際操作。未在每個 Phase 各自留下完整獨立的執行證據。
