# 無障礙聲明與檢查方式

日期 2026-12-10。範圍為 FinCoach 教室的公開頁面與互動流程。

## 目標

網站以 **WCAG 2.2 AA** 為目標。無障礙是上線前的品質門檻，不是最後的裝飾；自動工具只能抓一部分問題，鍵盤、螢幕閱讀器、縮放與高對比仍需人工驗證。

## 已落實

- **語意結構**：使用 `header`、`nav`、`main`、`footer` 與正確的標題階層。
- **跳至主要內容**：頁首提供鍵盤可見的「跳到主要內容」連結。
- **鍵盤操作**：互動元素以原生 `button`、`a`、`input` 為主；`:focus-visible` 有明顯外框。
- **動態訊息**：通知區使用 `role="status"`，對話與圖表輸出使用 `aria-live`。
- **圖表替代**：SVG 圖表有 `role="img"` 與 `aria-label`，並提供可見的文字摘要。
- **表單標籤**：輸入欄位使用可見 `label`，圖示按鈕提供名稱。
- **響應式**：以行動優先排版，桌面與手機都不應出現水平溢出。
- **減少動態**：支援 `prefers-reduced-motion`，使用者要求減少動態時關閉動畫與轉場。
- **文字安全**：使用者輸入、教材與模型文字顯示時跳脫，不直接注入 HTML。

## 已知限制

- 尚未完成具名螢幕閱讀器（NVDA／VoiceOver）的全流程實測；目前以自動工具與鍵盤檢查為主。
- 語音輸入與朗讀依瀏覽器支援、麥克風權限與作業系統而異，尚未在實體手機完成完整驗收。
- 圖表以 SVG 呈現，複雜資料的替代描述仍可再加強。
- 自動稽核不能證明所有鍵盤與輔助技術行為；對比、200% 縮放與高對比模式仍需人工檢查。
- 目前沒有無障礙使用者的使用性研究數據。

## 回報問題

請到 [GitHub Issues](https://github.com/isofuckungtired/115-1-AI/issues) 回報，並附上：

1. 頁面或操作步驟
2. 瀏覽器、作業系統與輔助技術（例如 NVDA 版本）
3. 預期結果與實際結果
4. 若可，附截圖或錄影

## 開發與驗收

先啟動本機教室：

```powershell
.\.venv\Scripts\python.exe app.py
```

另開終端執行：

```powershell
npm.cmd run a11y
```

腳本會依序執行 `@axe-core/cli` 與 `pa11y`，預設檢查首頁與 `/#about` 兩個網址，將報告寫到 `a11y-reports/`，並在出現 axe critical／serious 或 pa11y error 時失敗。pa11y 的 `NoSuchID` 規則已排除，因為本站使用 SPA 的 hash 路由，不是文件內錨點。也可指定其他網址（設定 `A11Y_URLS` 可改為逗號分隔的清單）：

```powershell
$env:A11Y_URL = "https://1151ai.vercel.app"
npm.cmd run a11y
```

GitHub Actions 的 `.github/workflows/a11y.yml` 會在 Pull Request 與推送 `main` 時執行同一套檢查，並上傳報告 artifact。

2026-12-10 本機驗證：首頁與 `/#about` 的 axe 違規 0 項（critical／serious／moderate／minor 皆 0）、pa11y error 0 項。視覺整理後，輸入框邊框色為 `#968d79`，在白色與紙色背景上分別約 3.24:1、3.1:1，達到 3:1 的非文字對比；主要文字、次要文字與強調色在紙色背景上分別約 13:1、5:1、7.5:1。此結果只涵蓋自動檢查；鍵盤、200% 縮放、高對比與螢幕閱讀器仍需人工驗收。

同一套檢查已於 GitHub Actions 通過（PR #3，2026-12-10）：首頁與 `/#about` 的 axe critical／serious 0 項、pa11y error 0 項，報告以 workflow artifact 保存。

## 開發用 Skills

以下 skill 供 coding agent 開發與驗收使用，放在 `.claude/skills/`，**不參與教學路由**，也不會出現在 Agent／Skill 執行紀錄：

- [Frontend UI Engineering](https://github.com/addyosmani/agent-skills/blob/main/skills/frontend-ui-engineering/SKILL.md)
- [Accessibility Engineering](https://github.com/addyosmani/agent-skills/blob/main/skills/accessibility-engineering/SKILL.md)
- [unslop](https://github.com/heydamir/unslop/blob/main/skills/unslop/SKILL.md)（Damir Sokolovsky，CC BY 4.0）
- [無障礙檢查表](https://github.com/isofuckungtired/115-1-AI/blob/main/.claude/skills/accessibility-engineering/references/shared/accessibility-checklist.md)

網站「系統介紹 → 開發與維運 Skills」會顯示這三項的用途與來源。執行期的教學 Skills 仍以 `skills/` 與 `coach/registry.py` 為準。
