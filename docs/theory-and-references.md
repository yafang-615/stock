# 教育理論、資料來源與設計對照

核對日期為 2026-12-09。下表說明從研究轉為設計的選擇；系統互動紀錄可供日後評估，目前沒有 FinCoach 自身的學習成效研究。

| 已核對的出版資訊 | 對應本版設計 | 可檢查的行為與適用範圍 |
| --- | --- | --- |
| Wood, D., Bruner, J. S., & Ross, G. (1976). *The role of tutoring in problem solving*. Journal of Child Psychology and Psychiatry, 17(2), 89–100. [DOI](https://doi.org/10.1111/j.1469-7610.1976.tb00381.x) | 困難時提高協助量，能解釋時換一個情境。 | 複利第一次答錯進入方向提示，後續才提高概念與圖像支援。Level 0–5 是本專案的實作選擇。 |
| Mayer, R. E. (2021). *Cognitive Theory of Multimedia Learning*. The Cambridge Handbook of Multimedia Learning, 第三版，57–72。 [Cambridge](https://doi.org/10.1017/9781108894333.008) | 用圖與文字呈現同一計息機制，以互動整合數字、公式與假設。 | 調整年數時數值與曲線共同改變。手機可摺疊輔助區，控制同時顯示的資訊量。 |
| OECD (2024). *PISA 2022 Results (Volume IV): How Financially Smart Are Students?* [OECD](https://doi.org/10.1787/5a849c2a-en) | 用收支、購買力、風險與資訊判讀情境連接概念及決策依據。 | 學員以統一期間、成本、含息口徑比較績效。大學課堂對象與 PISA 評量族群不同。 |
| Bastani et al. (2025). *Generative AI without guardrails can harm learning: Evidence from high school mathematics*. PNAS, 122(26), e2422633122。 [原文](https://doi.org/10.1073/pnas.2422633122) · [更正紀錄](https://pubmed.ncbi.nlm.nih.gov/40833419/) | 在輔助表現之外記錄獨立作答及提示使用，安排新情境檢查。 | 可分別查看提示後作答、遷移題與測驗結果。原研究情境是高中數學。 |
| Lewis et al. (2020). *Retrieval-Augmented Generation for Knowledge-Intensive NLP Tasks*. Advances in Neural Information Processing Systems 33. [NeurIPS](https://proceedings.neurips.cc/paper/2020/hash/6b493230-Abstract.html) | 在生成前擷取外部資料並保留來源。 | 知識庫上傳後可逐段核對引用。FinCoach 採中文雙字與關鍵字詞頻，檢索實作與原論文的密集向量方法不同。 |
| Ayberkin, D., & Yirik, E. (2026). *A pilot pre–post study of a scaffolded AI chatbot for financial literacy education among university students*. Discover Education, 5, 1068. [Springer](https://doi.org/10.1007/s44217-026-02226-x) | 採用有教學鷹架的金融對話，留下後續評估所需的任務與回饋紀錄。 | 原研究為單組前後測先導研究。若小組要評估長期保留，可另訂前測、延宕後測與比較條件。 |

## 金融教材與來源界線

六門課的文字、數值案例、答案鍵與簡化假設存於 content/courses.json。圖表由 public/finance.mjs 計算。複利可用固定年利率、每年計息及零追加投入的條件交叉核對。[Investor.gov 複利計算器](https://www.investor.gov/financial-tools-calculators/calculators/compound-interest-calculator)

課程中的報酬率、價格與股利均為教學假設。學員上傳的教材各自保有文件名稱、頁碼或段落、片段識別碼；來源命中僅代表能定位原文，仍須檢查原文的日期、計算口徑與可信度。
