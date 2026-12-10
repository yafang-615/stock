import { chart, widget, esc as e } from "./widgets.mjs";
import { simulate, tools } from "./finance.mjs";
export const names = {
  home: "首頁",
  courses: "學習中心",
  room: "AI 互動教室",
  library: "教材知識庫",
  lab: "互動實驗室",
  history: "學習歷程",
  about: "系統介紹",
};
const link = (href, label, primary = false) =>
  `<a class="button ${primary ? "primary" : ""}" href="#${e(href)}">${e(label)}</a>`;
const btn = (key, label, extra = "") =>
  `<button data-act="${key}" ${extra}>${e(label)}</button>`;
const card = (title, body) =>
  `<article class="card"><h3>${e(title)}</h3>${body}</article>`;
const section = (title, html) =>
  `<section class="section"><h2>${e(title)}</h2>${html}</section>`;
const options = (items, selected) =>
  items
    .map(
      ([id, name]) =>
        `<option value="${e(id)}" ${id === selected ? "selected" : ""}>${e(name)}</option>`,
    )
    .join("");
const roleCards = (s) =>
  Object.values(s.roles)
    .map(([name, desc]) => card(name, `<p>${e(desc)}</p>`))
    .join("");
const devSkillCards = (s) =>
  (s.devSkills || [])
    .map((sk) =>
      card(
        sk.name,
        `<p>${e(sk.description)}</p><p><span class="tag">開發用 · 不參與教學路由</span></p><small>${e(sk.license)} · 更新 ${e(sk.updated)}</small><p><a href="${e(sk.source)}" target="_blank" rel="noreferrer">SKILL.md 來源</a>${sk.checklist ? ` · <a href="${e(sk.checklist)}" target="_blank" rel="noreferrer">無障礙檢查表</a>` : ""}</p>`,
      ),
    )
    .join("");
function courseCards(s) {
  return s.courses
    .map(
      (c) =>
        `<article class="card course"><h3>${e(c.title)}</h3><p>${e(c.goal)}</p>${link("courses/" + c.id, "閱讀單元 →")}</article>`,
    )
    .join("");
}
export function home(s) {
  const heroChart = chart(
    simulate("compound", [10000, 5, 20]),
    ["單利", "複利"],
    true,
  );
  return `<section class="hero"><div><p class="eyebrow">先判斷，再查證</p><h1>金融學習教室</h1><p>從一個問題開始，練習用自己的話解釋金融概念。與 AI 教師對話，用圖表檢查想法，再到新情境試一次。</p><div class="row">${link("courses", "開始學習 →", true)}${link("room/" + s.current, "繼續學習")}</div></div><figure><figcaption>同樣的一萬元，二十年後差多少？</figcaption>${heroChart}<figcaption>模擬 · 年利率 5%，每年計息一次</figcaption></figure></section>${section("學習主題", '<div class="grid">' + courseCards(s) + "</div>")}${section("為什麼設計這間教室", "<p>直接讀答案容易略過判斷依據。教室會留下每次作答、提示與教材來源，讓你回頭看自己如何形成判斷。</p>")}${section("協作教學團隊", '<div class="grid">' + roleCards(s) + "</div>")}`;
}
export function courses(s, c, id) {
  if (!id)
    return (
      '<h1>學習中心</h1><p>選一個想理解的主題，從情境與診斷問題開始。</p><div class="grid">' +
      courseCards(s) +
      "</div>"
    );
  const quiz = s.quizzes[c.id],
    result = s.results.filter((x) => x.course === c.id).at(-1);
  const assessment = quiz
    ? `<form id="quizForm">${quiz.questions.map((q, i) => `<fieldset><legend>${i + 1}. ${e(q.prompt)}</legend>${q.options.map((v, j) => `<label><input required type="radio" name="q${i}" value="${j}"> ${e(v)}</label>`).join("")}</fieldset>`).join("")}<button class="primary">交卷</button></form>`
    : btn("quizStart", result ? "再練習一次" : "開始單元測驗");
  return `<a href="#courses">← 全部課程</a><h1>${e(c.title)}</h1><p>${e(c.goal)}</p><div class="two">${card("基本教材", "<p>" + e(c.lesson) + "</p>")}${card("情境與診斷", "<p>" + e(c.case) + "</p><strong>" + e(c.question) + "</strong>")}</div><p class="section">${link("room/" + c.id, "進入 AI 互動教室 →", true)}</p>${section("單元測驗", assessment)}${result ? section("最近一次結果", review(result)) : ""}`;
}
function review(r) {
  return card(
    r.score + " / " + r.total + " 題正確",
    r.review
      .map(
        (q) =>
          `<details><summary>${q.selected === q.correct ? "答對" : "待複習"} · ${e(q.prompt)}</summary><p>你的作答：${e(q.options[q.selected])}<br>正解：${e(q.options[q.correct])}<br>${e(q.why)}</p></details>`,
      )
      .join(""),
  );
}
export function room(s, c, ui) {
  const t = s.topics[c.id] || {},
    messages = s.messages.filter((m) => m.course === c.id),
    selected = ui.documentId ?? t.documentId ?? "";
  const opened = matchMedia("(min-width:951px)").matches ? "open" : "";
  const bubble = (m) =>
    `<article class="bubble ${m.role === "user" ? "user" : ""}"><small>${m.role === "user" ? "你" : "AI 教師 · " + e(m.category || "教學")}</small>${e(m.text)}${(m.sources || []).map((h) => `<details><summary>教材來源 · ${e(h.name)} · ${e(h.location)}</summary><p>${e(h.text)}</p><small>${e(h.chunkId)}</small></details>`).join("")}</article>`;
  return `<h1>AI 互動教室</h1><p>${s.mode === "Demo" ? "展示模式使用預寫教學流程與固定診斷規則。" : "Live AI 使用 Gemini，模型回答請配合來源查證。"}</p><div class="room"><details class="panel" ${opened}><summary>課程與角色</summary><label>學習主題<select id="course">${options(
    s.courses.map((v) => [v.id, v.title]),
    c.id,
  )}</select></label><label>學習模式<select id="learnMode">${options(
    [
      ["socratic", "蘇格拉底引導"],
      ["explain", "知識講解"],
      ["challenge", "情境挑戰"],
    ],
    ui.mode,
  )}</select></label><hr><p>${e(c.goal)}</p><p>已作答 ${t.attempts || 0} 次 · 已用提示 ${t.hints || 0} 次</p>${Object.values(
    s.roles,
  )
    .map(
      ([n, d]) =>
        `<details><summary>${e(n)}</summary><small>${e(d)}</small></details>`,
    )
    .join("")}</details>
 <section class="panel"><h2>${e(c.title)}</h2><div class="chat" aria-live="polite">${messages.length ? messages.map(bubble).join("") : "<p>" + e(c.case) + "</p><p><strong>" + e(c.question) + "</strong></p>" + btn("start", "開始教學回合")}</div>
 <form id="chatForm"><label>你的想法<textarea name="text" rows="3" maxlength="1400" required placeholder="寫下你的推論或想查證的問題…"></textarea></label><div class="row"><button class="primary">送出</button>${btn("mic", "語音輸入", 'type="button"')}${btn("read", "朗讀回覆", 'type="button"')}${btn("stop", "停止朗讀", 'type="button"')}</div></form><hr><div class="actions">${Object.entries(
   s.actions,
 )
   .filter(([k]) => !["reply", "start"].includes(k))
   .map(([k, v]) => btn("learn", v, `data-action="${k}"`))
   .join(
     "",
   )}</div><hr><label>選用教材<select id="materialChoice"><option value="">僅用課程教材</option>${options(
   s.documents.map((d) => [d.id, d.name]),
   selected,
 )}</select></label><label><input id="askMaterial" type="checkbox" ${selected ? "checked" : ""}> 送出時查詢選取教材</label>${upload()}</section>
 <details class="panel" ${opened || t.tool ? "open" : ""}><summary>教學輔助與學習狀態</summary><p>Level ${t.level || 0} · ${e(s.levels[t.level || 0])}</p><p>${e(t.goal || c.goal)}</p><p>遷移驗證：${t.passedTransfer ? "已留下作答證據" : "尚待作答"}</p>${t.tool ? widget(t.tool) : '<p class="muted">選擇「請使用圖表說明」可在這裡操作模擬器。</p>'}<hr><h3>本回合教材來源</h3>${(messages.at(-1)?.sources || []).map((h) => "<p>" + e(h.name) + " · " + e(h.location) + "</p>").join("") || "<p>本回合尚無上傳教材引用。</p>"}${link("courses/" + c.id, "前往單元測驗")}</details></div>`;
}
function upload() {
  return '<label>新增教材（最多 3 MiB）<input id="upload" type="file" accept=".pdf,.csv,.txt,.png,.jpg,.jpeg"></label><small>PDF 需有文字層。圖片理解需要 Live AI。</small>';
}
export function library(s) {
  return `<h1>教材知識庫</h1><p>上傳教材後可預覽段落、建立閱讀主題，並在教室核對實際引用。</p><section class="card">${upload()}</section>${section("我的教材", s.documents.length ? '<div class="grid">' + s.documents.map((d) => card(d.name, `<small>${e(d.status)} · ${d.count} 個片段</small><p class="preview">${e(d.preview)}</p><div class="actions" data-doc="${d.id}">${btn("preview", "檢視全部片段")}${btn("docTopic", d.topic ? "開啟教材主題" : "建立學習主題")}${btn("useDoc", "帶入教室")}${btn("deleteDoc", "刪除教材")}</div>`)).join("") + "</div>" : '<p class="card">尚未上傳教材。可先用一段 TXT 測試教材查證。</p>')}<div id="preview"></div>`;
}
function hallucinationChecks(s) {
  const checks = (s.results || [])
    .filter((r) => r.kind === "hallucination-check")
    .slice()
    .reverse();
  const formHtml = `<form id="hallucinationForm"><label>輸入想查核的理財敘述<textarea name="text" rows="3" required placeholder="例如：這檔高股息 ETF 穩賺不賠、年化 12%，趕快買進！"></textarea></label><button class="primary">查核敘述</button></form>`;
  if (!checks.length) {
    return formHtml + "<p>尚未執行理財敘述查核。</p>";
  }
  const itemsHtml = checks
    .map((item) => {
      const res = item.result || {};
      const flagsHtml = (res.flags || []).length
        ? "<ul>" +
          (res.flags || [])
            .map(
              (f) =>
                `<li><strong>${e(f.category)}</strong>（${e(f.excerpt)}）：${e(f.reason)}</li>`,
            )
            .join("") +
          "</ul>"
        : "<p>未偵測到高／中風險關鍵字。</p>";
      const checklistHtml =
        "<ul>" +
        (res.verificationChecklist || [])
          .map(
            (c) =>
              `<li><strong>${e(c.source)}</strong> — ${e(c.target)}</li>`,
          )
          .join("") +
        "</ul>";
      return `<article class="card"><h3>風險等級：${e(res.riskLevel || "")}</h3><p><strong>待查敘述：</strong>${e(item.claim || "")}</p><h4>可疑訊號</h4>${flagsHtml}<h4>查核清單</h4>${checklistHtml}<p><small>${e(res.disclaimer || "")}</small></p></article>`;
    })
    .join("");
  return formHtml + '<div class="grid">' + itemsHtml + "</div>";
}
export function lab(s, id) {
  return `<h1>互動實驗室</h1><p>調整假設，觀察結果與曲線。所有數字皆為教育模擬。</p><div class="row">${Object.entries(
    tools,
  )
    .map(([k, v]) => link("lab/" + k, v.name, id === k))
    .join("")}</div><div class="section panel">${widget(id)}</div>${section("理財敘述幻覺查核", hallucinationChecks(s))}`;
}
export function history(s) {
  const done = [
      ...new Set(
        s.results.filter((r) => r.review && r.score === r.total).map((r) => r.title),
      ),
    ],
    ts = Object.values(s.topics),
    ev = ts.flatMap((t) => t.evidence).filter((x) => x.independent),
    hints = ts.reduce((a, t) => a + t.hints, 0);
  return `<h1>學習歷程</h1><p>此匿名階段 · ${e(s.storage)} · 學習時間依可見學習頁面的活動心跳累計。</p><div class="grid">${[
    ["完成單元（測驗全對）", done.join("、") || "尚無"],
    [
      "學習時間",
      Math.floor(s.seconds / 60) + " 分 " + (s.seconds % 60) + " 秒",
    ],
    [
      "獨立作答符合規則證據",
      ev.filter((x) => x.verdict === "supported").length +
        " / " +
        ev.length +
        " 次",
    ],
    ["提示使用", hints + " 次"],
  ]
    .map(([n, v]) => card(n, '<div class="metric">' + e(v) + "</div>"))
    .join(
      "",
    )}</div>${section("學習回饋", "<p>" + e(s.feedback || "尚無回饋。完成作答後可產生個人回饋。") + "</p>" + btn("feedback", "依紀錄產生回饋"))}${section(
    "待釐清的概念",
    ts
      .flatMap((t) => t.misconceptions)
      .map((v) => "<p>" + e(v) + "</p>")
      .join("") || "尚無辨識到的迷思。",
  )}${section(
    "歷次測驗",
    s.results
      .filter((r) => r.review)
      .slice()
      .reverse()
      .map((r) => "<h3>" + e(r.title) + "</h3>" + review(r))
      .join("") || "尚無測驗結果。",
  )}${section("過往對話", s.messages.length ? "<details><summary>檢視 " + s.messages.length + " 則訊息</summary>" + s.messages.map((m) => "<p>" + e(m.role === "user" ? "你" : "教師") + " · " + e(m.text) + "</p>").join("") + "</details>" : "尚無對話。")}${section(
    "活動紀錄",
    s.events
      .slice()
      .reverse()
      .map(
        (v) =>
          "<p>" +
          e(new Date(v.at).toLocaleString("zh-TW")) +
          " · " +
          e(v.kind) +
          " · " +
          e(v.detail) +
          "</p>",
      )
      .join("") || "尚無學習活動。",
  )}`;
}
function logs(rows) {
  return rows.length
    ? rows
        .slice()
        .reverse()
        .map(
          (r) =>
            `<details><summary>${e(r.agentId)} · ${e(r.task)} · ${e(r.status)}</summary><p>${e(r.startedAt)} · ${r.durationMs} ms · ${e(r.skillId || "狀態機")}<br>${e(r.summary)}<br>Session ${e(r.sessionId)}</p></details>`,
        )
        .join("")
    : "尚無執行紀錄。";
}
function architectureMap() {
  const stages = [
    ["瀏覽器", "七頁教室、圖表與語音操作"],
    ["Flask API", "辨識匿名階段、檢查輸入"],
    ["教學協調員", "根據作答與需求選取角色"],
    ["Agent 與 Skill", "檢索、評量、視覺化或 Gemini 回覆"],
    ["持久化", "保存對話、評量與執行紀錄"],
  ];
  return (
    '<ol class="architecture" aria-label="系統架構圖">' +
    stages
      .map(
        ([name, detail]) =>
          "<li><strong>" + name + "</strong><small>" + detail + "</small></li>",
      )
      .join("") +
    "</ol>"
  );
}
export function about(s) {
  return `<h1>系統介紹</h1>${section("從學員的問題開始", '<p>初學者需要理解計息、風險與證據。設計由觀察需求、界定問題、提出解法、製作原型，循環到任務測試。組員可用「先答、再提示、換題驗證」觀察學員獨立解題的情形。問卷數據與成果截圖待補。</p><a href="/references/design-thinking.md">閱讀 Design Thinking 設計紀錄</a>')}${section("系統架構與多智能體流程", architectureMap() + '<div class="card"><p>教材檔案 → 解析文字或圖片 → 標記位置與切分 → 關鍵字索引 → 引用命中片段 → 教學對話</p><p>Demo 使用規則，Live AI 經過伺服器端 Gemini Adapter 產生 JSON，通過 Schema 驗證才回傳。</p><a href="/references/architecture.md">檢視 Mermaid 架構與流程原始圖</a></div><div class="grid section">' + roleCards(s) + "</div>")}${section("教育理論與資料來源", '<p>鷹架對應 Wood 等人的教學協助，多媒體學習對應圖文並列，PISA 對應金融情境判讀。Bastani 等人的研究提醒須觀察獨立作答；Lewis 等人的研究支持用檢索資料輔助生成。金融聊天機器人先導研究提供觀察設計的參照。</p><a href="/references/theory-and-references.md">六篇文獻、教材來源與設計對照</a>')}${section("Skills Center", '<div class="grid">' + s.skills.map((sk) => card(sk.id, "<p>" + e(sk.description) + "</p><small>執行角色：" + e(s.roles[sk.agentId][0]) + ' · 組員貢獻待補</small><details><summary>角色與工作流程</summary><p class="preview">' + e(sk.instructions) + "</p></details>")).join("") + "</div>")}${section("開發與維運 Skills", '<p>以下 skill 供開發與驗收使用，不會進入教學路由，也不會出現在 Agent 或 Skill 執行紀錄。</p><div class="grid">' + devSkillCards(s) + "</div>")}${section("無障礙與包容性", '<p>網站以 WCAG 2.2 AA 為目標，持續檢查鍵盤操作、對比、縮放與螢幕閱讀器流程；目前仍有人工與輔助技術驗證的限制。</p><a href="/references/accessibility.md">閱讀無障礙聲明與檢查方式</a>')}${section("Agent Run Log", logs(s.runs))}${section("Skill 執行紀錄", logs(s.skillRuns))}${section("組員與貢獻", '<p>莊維仁、郭雅芳、李科翰、許安杰。許安杰：已完成 finance-hallucination-check（理財敘述幻覺查核：含 coach/hallucination.py、/api/hallucination-check、output.schema.json 驗證與互動實驗室介面）；莊維仁、郭雅芳、李科翰：個別 Skill 貢獻待組員確認。</p><a href="/references/skill-contributions.md">貢獻登錄與修改指引</a>')}${section("系統限制與下一步", '<p>中文關鍵字檢索可能漏掉同義詞，規則式診斷也可能誤判。尚無即時股價、掃描 PDF OCR 或經實證的學習成效。下一版可加入教材審核、語意檢索和延宕測驗。</p><a href="/references/testing.md">驗收紀錄</a>')}`;
}
