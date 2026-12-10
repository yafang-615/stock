# FinCoach AI V1.0｜AI 蘇格拉底式金融學習教練

給金融初學者的繁體中文教室。可以從「複利與時間價值」開始，先回答第二年如何計息，再調整圖表、上傳教材並完成單元測驗。教學資料與模擬均供課堂使用。

## 在本機開啟

需要 Python 3.13。建置與前端測試使用 Node.js 22.14 以上。前端沒有 npm 套件依賴。在此儲存庫根目錄執行：

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe app.py
```

開啟 [本機教室](http://127.0.0.1:5000)。macOS／Linux 將 Python 指令的路徑換成 `.venv/bin/python`。可選用環境變數 PORT 更換連接埠。

## Demo、Live AI 與資料庫

| 設定 | 用途 |
| --- | --- |
| GEMINI_API_KEY | 空白時為 Demo。Live 使用 Google AI Studio 的伺服器端金鑰。 |
| GEMINI_MODEL | Live 必填。填入該金鑰目前可用、支援 generateContent、JSON Schema 與圖片輸入的模型 ID。 |
| DATABASE_URL | 本機選填，Vercel 必填。填入 PostgreSQL 連線字串，例如 Supabase Connect 顯示的 transaction pooler URI。 |
| FINCOACH_SQLITE | 本機資料庫路徑。預設 instance/fincoach.sqlite3。 |

需要 Live 時在本機執行 `Copy-Item .env.example .env`，以文字編輯器填寫並重新啟動。金鑰只由 Flask 讀取。Demo 使用固定教案、規則診斷及 SQLite，支援文字教材與 PDF；圖片會顯示需要 Live 的原因。Live 以同一套教室、工具與紀錄呼叫 Gemini，失敗會顯示錯誤。設定金鑰後請送出一個教學回合確認權限。

SQLite 與瀏覽器匿名 Cookie 配對使用。重新整理可繼續學習；清除 Cookie 會建立另一個階段，目前沒有跨裝置帳號復原。雲端使用 SSL 與 fincoach_private schema，連線角色需有建立 schema、資料表及讀寫權限。schema 請保持私有，不加入 Supabase Data API 的 exposed schemas。請勿把 DB 密碼、金鑰或本機資料庫提交到 Git。資料庫若暫時失效，服務回傳明確錯誤。[Supabase 連線說明](https://supabase.com/docs/guides/database/connecting-to-postgres)

## 建置與驗收

```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
npm.cmd run lint
npm.cmd test
npm.cmd run build
.\.venv\Scripts\ruff.exe check app.py coach tests
.\.venv\Scripts\mypy.exe --check-untyped-defs app.py coach
.\.venv\Scripts\python.exe -X utf8 -m unittest discover -s tests -v
```

瀏覽器測試優先使用本機 Chrome／Edge，亦可設定 BROWSER_BIN 或安裝 Playwright Chromium。Node 的 build 檢查入口資產並產生 dist/；本機由 Flask 直接提供 public/。完整驗收、PostgreSQL 測試與外部服務複驗步驟見 [測試紀錄](docs/testing.md)。

## GitHub 與 Vercel

1. 在功能分支檢視 `git status` 與差異，確認只納入本專案。由小組決定提交及推送時機。可依序執行 `git add .`、`git commit -m "Implement FinCoach classroom V1"`、`git push -u origin codex/fincoach-v1`，並在 GitHub 開草稿 PR 供組員審查。
2. 在 Vercel 匯入此 GitHub 儲存庫，以專案根目錄為 Root Directory、Flask 為框架，保留框架的 Output Directory 預設值。Flask 入口是 app.py；public/ 由 CDN 提供，vercel.json 指定建置指令與需打包的 Skill、教材及文件。[Vercel Flask 指引](https://vercel.com/docs/frameworks/backend/flask)
3. 為 Preview 設定獨立的 DATABASE_URL。用 Demo 驗證後，再按需要加入 GEMINI_API_KEY 和 GEMINI_MODEL 並重新部署。正式環境另設變數及資料庫。
4. 在功能分支 Preview 走完上傳、查詢、作答、測驗與重新整理，再以無痕視窗確認紀錄隔離。經小組審查合併後才發布正式版。驗收記錄應列出實測版本與日期。

## 開發索引

- [實作計畫與原始基線](docs/implementation-plan.md)
- [動機](docs/motivation.md)、[Design Thinking](docs/design-thinking.md)、[專案結構與下一代方向](docs/project-design.md)
- [架構、路由與協作流程](docs/architecture.md)、[六篇文獻與設計對照](docs/theory-and-references.md)
- [Skill 開發與組員分工](docs/skill-contributions.md)、[開發規範](AGENTS.md)
- [無障礙聲明與檢查方式](docs/accessibility.md)

---

## 原始課程提案（保留原文）


# AI理財學習教練

> **介紹**：協助理財新手學習投資理財的 AI 助教，透過引導式提問釐清觀念、以案例教學練習判斷，並以幻覺提醒標示 AI 可能出錯之處，培養使用者查證資訊、不盲信 AI 的習慣。

> **目標使用者**:
- 18-35歲的年輕族群
- 對個人理財及投資缺乏基本認識，希望從基礎觀念開始學習
- 想了解股票、ETF、基金等投資工具，以及基本風險概念
- 缺乏財務決策經驗，希望學習如何分析情境、評估風險

---

## 1. 背景與動機

- 青年與初入社會者普遍缺乏理財素養，容易在預算、儲蓄、信用與投資上做出不佳決策。
- 傳統理財課程偏重知識講授，缺少個人化回饋與情境練習，學習後不易落實到生活。
- 新手難以分辨 AI 回答是否正確，容易被幻覺誤導。
- 生成式 AI 可引導提問並即時回饋，適合擔任理財學習教練。

## 2. 專題目標

- 協助理財新手理解基礎金融與投資理財知識。
- 透過引導式提問，培養自主思考與財務判斷能力。
- 運用生活化案例，提升金融知識的理解與應用能力。
- 建立 AI 資訊查證與幻覺提醒機制，提升使用者對 AI 理財資訊的辨識能力。
- 
## 3. 核心功能
- AI 引導式學習： 透過循序漸進的提問，引導使用者理解金融概念，而非直接提供答案。
- 投資案例教學： 提供股票、ETF、基金、定期定額等情境案例，讓使用者練習分析與判斷。
- AI 理財知識問答： 使用者可自由詢問投資理財問題，AI 依照使用者程度提供解釋。
- AI 幻覺與風險提醒： 對不確定、缺乏來源或可能過時的資訊進行標示，提醒使用者查證，並區分一般知識與投資建議。
- 學習紀錄與能力回饋： 記錄學習歷程、案例作答及常見觀念錯誤，提供個人化學習建議。

## 4. 系統流程
```mermaid
flowchart TD
    %% 樣式定義
    classDef startEnd fill:#f5ebe0,stroke:#8d6e63,stroke-width:2px,color:#3e2723,font-weight:bold
    classDef decision fill:#fff3cd,stroke:#d4a373,stroke-width:2px,color:#5c4033,font-weight:bold
    classDef aiNode fill:#e8f4f8,stroke:#457b9d,stroke-width:1.5px,color:#1d3557
    classDef userNode fill:#e9f5db,stroke:#718355,stroke-width:1.5px,color:#2b3a1e
    classDef safetyNode fill:#fde2e4,stroke:#e56b6f,stroke-width:1.5px,color:#6d1a26,font-weight:bold

    A(["① 進入 AI 理財學習教練"]):::startEnd --> B{"② 選擇學習路徑"}:::decision

    %% 路徑一：自由提問
    B -->|自由提問| C["③-A AI 理財即時問答"]:::aiNode
    C --> F["④ AI 知識解釋與概念回饋"]:::aiNode

    %% 路徑二：主題學習（加入子區塊凸顯鷹架流程）
    subgraph Guided ["主題式決策鷹架路徑"]
        direction TB
        D["③-B AI 引導式提問<br/>釐清目標與風險承受度"]:::aiNode --> E["投資情境與案例解析"]:::aiNode
        E --> G["使用者模擬分析與決策"]:::userNode
    end

    B -->|主題學習| D
    G --> F

    %% 收斂與安全把關
    F --> H["⑤ 資訊查證與 AI 幻覺提醒<br/>（強調非投資建議）"]:::safetyNode
    H --> I["⑥ 生成學習紀錄與成效回饋"]:::aiNode
    I --> J{"⑦ 是否繼續學習？"}:::decision

    J -->|是，切換或延伸主題| B
    J -->|否，結束練習| K(["⑧ 完成本次理財學習"]):::startEnd
```
## 5. 系統模組

- 使用者互動模組：提供對話介面、學習主題選擇及案例操作。
- AI 對話教練模組：運用大型語言模型進行自然語言理解、提問及個人化教學。
- 案例學習模組：管理投資情境、案例題目與學習回饋。
- 資訊查證模組：結合可信資料來源、知識檢索及不確定性提示，降低錯誤資訊造成的誤導。
- 學習管理模組：儲存學習紀錄、作答結果及學習進度。

## 6. 技術架構

```mermaid
flowchart TD
    A["前端<br/>Web UI／LINE Bot"]
    B["後端<br/>Python、Flask"]
    C["AI<br/>LLM API、Prompt Engineering"]
    D["知識檢索<br/>RAG（檢索增強生成）"]
    E["資料庫<br/>MySQL／SQLite"]
    F["資訊來源<br/>政府金融教育資源及可信金融機構公開資料"]

    A --> B
    B --> C
    C <--> D
    D <--> F
    B <--> E
```

| 架構層 | 使用技術 | 說明 |
| --- | --- | --- |
| 前端 | HTML、CSS、JavaScript（原生） | 建立理財學習介面，支援電腦與平板操作 |
| 後端 | Vercel Functions | 處理前端請求、串接 AI API，保護 API 金鑰 |
| AI | Google Gemini API | 提供 AI 理財問答、引導式提問、案例教學與學習回饋 |
| 知識檢索 | RAG（檢索增強生成） | 從可信賴的金融教育資料中檢索資訊，輔助 AI 回答並提供參考來源 |
| 資料庫 | Supabase / SQLite | 儲存使用者學習紀錄、案例作答與學習進度 |
| 部署 | Vercel（連結 GitHub 儲存庫） | 推送程式碼後自動部署，更新網站 |

## 7. 預期成效

- 提升使用者對個人收支及消費習慣的掌握程度。
- 協助使用者建立預算管理與儲蓄規劃能力。
- 透過 AI 互動引導，提升理財知識與財務決策能力。
- 建立結合 AI 技術與個人化學習的理財輔助系統。

## 8. 組員分工

| 組員 | 主要工作 |
| --- |--- |
| 莊維仁 |  | 
| 郭雅芳 |  | 
| 李科翰 |  | 
| 許安杰 | 完成 `finance-hallucination-check`（理財敘述幻覺查核）：包含 `skills/finance-hallucination-check/`、`coach/hallucination.py`、`/api/hallucination-check` 端點、`registry.run` Schema 驗證與互動實驗室前端查核介面，單元測試通過 |
## 資料夾結構
```
isofuckungtired/
└── README.md 
```
