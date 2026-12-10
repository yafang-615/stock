# 系統架構與執行流程

```mermaid
flowchart TD
  UI["瀏覽器：七頁、語音、受控模擬器"] --> API["Flask 同源 API / HttpOnly 匿名 Cookie"]
  API --> O["Orchestrator：條件路由與交易邊界"]
  O --> R["角色 / Skill Registry / 輸出 Schema"]
  R --> T["教學、診斷、查證、視覺與評量"]
  T --> M["Gemini Adapter 或 Demo 規則"]
  API --> P["教材解析：PDF、文字、CSV、圖片"]
  P --> I["切分、位置、中文雙字與英數詞頻索引"]
  I --> T
  API --> DB["SQLite 或私有 PostgreSQL schema"]
  DB --> UI
```

```mermaid
flowchart TD
  A["文字、按鈕、教材或測驗操作"] --> O["Orchestrator"]
  O --> D{"作答還是查詢？"}
  D -->|作答| DG["Diagnostic：觀察證據並調整鷹架"]
  D -->|選取教材| K["Knowledge：取最多三個片段"]
  D -->|案例或遷移| S["Tutor：選取新情境"]
  D -->|第三級或要求圖表| V["Visual：選擇受控元件"]
  D -->|一般引導| T["Tutor：形成單一問題"]
  DG --> T
  K --> T
  S --> T
  V --> T
  O -->|組卷、交卷或回饋| E["Assessment：題庫、答案鍵與證據"]
  T --> SAVE["驗證輸出、記錄摘要、寫入 Session"]
  E --> SAVE
```

## 資料、授權與一致性

瀏覽器只持有 32 隨機位元組產生的匿名憑證。伺服器以 SHA-256 查自己的 Session。GET /api/state 取得狀態；寫入經同源限制與 X-Request-Id 去重。不同 Session 可以同時呼叫模型，資料版本不符回傳 409。模型失敗時只保存本輪執行摘要。SQLite 與 PostgreSQL 共用結構，fc_sessions 以 id、rev、data 保存一個學員的資料集合；fc_limits 保存每小時的模型額度。Vercel 缺少 PostgreSQL 設定時會報錯。

## API 與模型

| 入口 | 作用 |
| --- | --- |
| GET /api/state | 學員自己的課程、狀態、歷程、可見題目與紀錄 |
| POST /api/learn | 三種教學模式與六種協助操作 |
| POST /api/material、GET /api/material/{id} | 上傳及讀取自己的教材片段 |
| POST /api/material/topic、/api/material/delete | 建立閱讀主題或刪除 |
| POST /api/quiz/start、/api/quiz/submit | 建立題組、伺服器批改、保存結果 |
| POST /api/feedback、/api/activity | 回饋、前景活動與時間 |

Live 使用 Gemini generateContent REST。每次請求最多呼叫模型一次，連線／讀取逾時分別為 4／22 秒，輸出上限 1,600 tokens。每 Session 每小時上限 40 次，全站 180 次。模型回覆先驗 JSON Schema，再套字數、教學及引用檢查。工具由程式執行，介面跳脫模型與教材文字。Skill loader 從版本控制中的白名單目錄載入六份角色指令與輸出 Schema；各角色依任務使用固定函式或受約束的模型。傳給模型的教材和過往對話位於資料區。

## 教材生命週期

上傳限 3 MiB；文字層 PDF 最多 60 頁，圖片最多 1,200 萬畫素。TXT 以行、CSV 以資料筆、PDF 以頁、圖片以辨識結果定位，單段再按 600 字切分。每份教材最多 600 段，每階段最多 12 份。索引保存正規化中文雙字、英數詞與詞頻，查詢只在選取文件搜尋。引用由伺服器從命中集組裝；Live 教材回答的來源 ID 必須屬於本輪命中集。無命中標記資訊不足。此版採關鍵字檢索。

每次 Agent 與 Skill 都記錄開始時間、耗時、狀態、結果摘要及關聯識別碼。模型 API Key、原始模型回傳與隱性推理均不寫入執行摘要。
