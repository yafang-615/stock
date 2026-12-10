# 無障礙檢查表

WCAG 2.2 AA 的快速參考。建立介面時搭配 `frontend-ui-engineering`，稽核與修復時搭配 `accessibility-engineering`。

## 目錄

- [必要檢查](#必要檢查)
- [常見 HTML 模式](#常見-html-模式)
- [測試工具](#測試工具)
- [ARIA Live Region 快速參考](#aria-live-region-快速參考)
- [常見反模式](#常見反模式)

## 必要檢查

### 鍵盤操作

- [ ] 所有互動元素都能用 Tab 聚焦
- [ ] 焦點順序符合視覺與邏輯順序
- [ ] 焦點可見（外框或焦點環）
- [ ] 自訂元件支援鍵盤（Enter 啟用、Escape 關閉）
- [ ] 沒有鍵盤陷阱，使用者永遠能 Tab 離開
- [ ] 頁面頂端有跳至主要內容連結，鍵盤聚焦時可見
- [ ] 對話框開啟時困住焦點，關閉時歸還焦點

### 螢幕閱讀器

- [ ] 所有圖片有 `alt`；裝飾圖片用 `alt=""`
- [ ] 所有表單欄位有對應 label（`<label>` 或 `aria-label`）
- [ ] 按鈕與連結有描述性文字，不是「點這裡」
- [ ] 只有圖示的按鈕有 `aria-label`
- [ ] 頁面只有一個 `<h1>`，標題不跳級
- [ ] 動態內容變更會被宣告（`aria-live`）
- [ ] 表格有 `<th>` 與 `scope`

### 視覺

- [ ] 一般文字對比 ≥ 4.5:1；大字 ≥ 3:1（至少 18pt／24 CSS px，或粗體 14pt／約 18.67 CSS px）。不要把小數四捨五入成合格。
- [ ] UI 元件與背景對比 ≥ 3:1
- [ ] 顏色不是唯一資訊管道
- [ ] 文字可放大到 200% 而不破版
- [ ] 沒有每秒閃爍超過 3 次的內容

### 表單

- [ ] 每個輸入都有可見 label
- [ ] 必填欄位有標示，且不只靠顏色
- [ ] 錯誤訊息具體，並與欄位關聯
- [ ] 錯誤狀態不只靠顏色（圖示、文字、邊框）
- [ ] 送出錯誤有摘要，且可聚焦
- [ ] 常用欄位使用 autocomplete，例如 `type="email" autocomplete="email"`

### 內容

- [ ] 宣告語言，例如 `<html lang="zh-Hant-TW">`
- [ ] 頁面有描述性的 `<title>`
- [ ] 連結與周圍文字可區分，不只靠顏色
- [ ] 觸控目標至少 24×24 CSS px（SC 2.5.8，AA，含間距與例外）；44×44 是 AAA 目標（SC 2.5.5）
- [ ] 空白狀態有說明，不是整片空白

## 常見 HTML 模式

### 按鈕與連結

```html
<!-- 動作用 button -->
<button type="button">刪除任務</button>

<!-- 導覽用 a -->
<a href="/tasks/123">查看任務</a>

<!-- 不要用 div／span 假裝按鈕 -->
<div onclick="deleteTask()">刪除</div> <!-- 錯誤 -->
```

### 表單 label

```html
<!-- 明確關聯 -->
<label for="email">電子郵件</label>
<input id="email" type="email" autocomplete="email" required />

<!-- 包裹式 -->
<label>
  電子郵件
  <input type="email" autocomplete="email" required />
</label>

<!-- 沒有可見文字時才用 aria-label -->
<input type="search" aria-label="搜尋教材" />
```

### ARIA 角色

```html
<nav aria-label="主要導覽">...</nav>
<nav aria-label="頁尾連結">...</nav>

<!-- 狀態訊息 -->
<div role="status" aria-live="polite">已儲存</div>

<!-- 錯誤訊息 -->
<div role="alert">錯誤：請填寫標題</div>

<!-- 對話框 -->
<dialog aria-modal="true" aria-labelledby="dialog-title">
  <h2 id="dialog-title">確認刪除</h2>
  ...
</dialog>

<!-- 載入狀態 -->
<div role="status" aria-busy="true" aria-label="正在載入教材">
  ...
</div>
```

### 可存取清單

```html
<ul role="list" aria-label="待辦事項">
  <li>
    <input type="checkbox" id="task-1" />
    <label for="task-1">買菜</label>
  </li>
</ul>
```

## 測試工具

```powershell
# 自動稽核；版本固定以利重現
npx.cmd --yes @axe-core/cli@4.13.0 http://127.0.0.1:5000 --exit
npx.cmd --yes pa11y@9.1.1 http://127.0.0.1:5000

# 瀏覽器
# Chrome DevTools → Lighthouse → Accessibility
# Chrome DevTools → Elements → Accessibility tree

# 螢幕閱讀器
# Windows：NVDA（免費）或 JAWS
# macOS：VoiceOver（Cmd + F5）
```

## ARIA Live Region 快速參考

| 值 | 行為 | 適用 |
| --- | --- | --- |
| `aria-live="polite"` | 下次閒置時宣告 | 狀態更新、儲存完成、教練回覆 |
| `aria-live="assertive"` | 立即宣告 | 錯誤、時間敏感警告 |
| `role="status"` | 同 polite | 狀態訊息 |
| `role="alert"` | 同 assertive | 錯誤訊息 |

## 常見反模式

| 反模式 | 問題 | 修法 |
| --- | --- | --- |
| 用 `div` 當按鈕 | 無法聚焦、沒有鍵盤支援 | 改用 `<button>` |
| 缺 `alt` | 螢幕閱讀器看不到圖片 | 補描述性 `alt` |
| 只用顏色表示狀態 | 色覺障礙者無法分辨 | 加圖示、文字或圖案 |
| 自動播放媒體 | 令人不適且無法停止 | 提供控制項，不要自動播放 |
| 自訂下拉選單沒有 ARIA | 鍵盤與螢幕閱讀器無法使用 | 用原生 `<select>` 或正確的 ARIA listbox |
| 移除焦點外框 | 使用者不知道焦點在哪 | 設計可見外框，不要移除 |
| 空白連結或按鈕 | 只會被唸成「連結」 | 補文字或 `aria-label` |
| `tabindex > 0` | 破壞自然 Tab 順序 | 只用 `tabindex="0"` 或 `-1` |
