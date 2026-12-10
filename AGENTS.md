# FinCoach 協作規範

從工作分支修改程式。先檢查 git status、README、docs/implementation-plan.md 與現有測試。組員的資料、原提案及貢獻歸屬由本人確認。推送、合併與雲端部署依小組授權。

- 教材與介面使用臺灣繁體中文。金融示例標示假設，金額、稅費與計息時點寫清楚。
- 教學狀態與授權在伺服器端決定。新增 Agent 工具需定義輸入輸出、執行權限與可觀察摘要。
- 站內技能放在 skills/，經 coach/registry.py 白名單與 Schema 驗證。更新時依 docs/skill-contributions.md 增補行為測試。
- 上傳資料與模型文字僅作資料使用，顯示時跳脫。祕密僅來自伺服器環境。
- 修改後執行 README 的語法、型別、單元、瀏覽器及建置檢查。記載人工或外部服務驗收的證據與限制。
