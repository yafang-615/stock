# Skill 開發與組員貢獻

原 README 列出莊維仁、郭雅芳、李科翰、許安杰。許安杰已完成 `finance-hallucination-check`（理財敘述幻覺查核）；其餘組員請在審查後登錄負責人、變更摘要、測試證據與 PR。

| Skill | 可認領工作 | 實作與驗收 | 已確認組員 |
| --- | --- | --- | --- |
| socratic-tutoring | 改進單一問題、提示衰退與完整解釋 | teaching.py；複利作答、完整解說及 Live 輸出測試 | 待補 |
| learner-diagnosis | 新增同義詞、矛盾與否定語句標註 | courses.json、diagnose/adapt；比較首次錯誤與遷移證據 | 待補 |
| knowledge-grounding | 評估查詢詞、結果相關度及引用 | materials.py；測 TXT/CSV/PDF、外部來源 ID 被拒 | 待補 |
| financial-visualization | 校對公式、圖例、單位、鍵盤操作 | finance.mjs、widgets.mjs；Node 公式與瀏覽器測試 | 待補 |
| adaptive-assessment | 校訂誘答項、分數與回饋 | assessment.py；六門課組卷、重送防護及成績重載 | 待補 |
| financial-scenario | 編寫不重複的案例與新情境 | courses.json、teaching.py；檢查情境標示及遷移題 | 待補 |
| finance-hallucination-check | 檢查理財敘述高風險承諾、誇大報酬與查核清單 | `coach/hallucination.py`、`/api/hallucination-check`、`output.schema.json` 驗證、互動實驗室介面與單元測試通過 | 許安杰（已完成） |

## 修改一個 Skill

1. 在功能分支選取 skills/ 下對應目錄。修改 SKILL.md 的名稱、說明、啟用條件、輸入輸出、限制與範例。新技能應在 coach/registry.py 註冊角色，並加入 output.schema.json。
2. 調整對應角色的伺服器處理與啟用條件。純規則 Skills 的行為由程式與教材共同定義，僅改說明文件不會改變公式或診斷。Live 教師與回饋指令會載入經核對的 Skill 文字。
3. 在 tests/test_classroom.py 增加正例、不該啟用的情境及無效輸出。圖表改動也跑 tests/finance.test.mjs。測試需確認 skillId、agentId、狀態與結果摘要。
4. 重啟後在「系統介紹 → Skills Center」核對用途與流程，再到教室觸發對應操作，回到執行紀錄核對實際結果。
5. 小組可分為教案與評量、角色與模型、檢索與資料、前端與可用性四項工作。每項指定一位交叉審查人；姓名與貢獻由小組決定。
