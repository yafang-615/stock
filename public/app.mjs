import * as views from "./views.mjs";
import { draw, esc } from "./widgets.mjs";
import { tools } from "./finance.mjs";
const main = document.querySelector("main");
const notice = document.querySelector("#notice");
const nav = document.querySelector("nav");
nav.innerHTML = Object.entries(views.names)
  .map(([id, name]) => `<a href="#${id}">${name}</a>`)
  .join("");
let state,
  busy = false,
  recognizer,
  timeout,
  recording = null;
const ui = { mode: "socratic", documentId: null };
function note(message, sticky = false) {
  clearTimeout(timeout);
  notice.textContent = message;
  if (!sticky)
    timeout = setTimeout(() => {
      notice.textContent = "";
    }, 6500);
}
function route() {
  const [name, id] = location.hash.slice(1).split("/");
  return { name: Object.hasOwn(views.names, name) ? name : "home", id };
}
function course() {
  return (
    state.courses.find((c) => c.id === (route().id || state.current)) ||
    state.courses[0]
  );
}
function render() {
  if (!state) return;
  const { name, id } = route(),
    c = course();
  const html = {
    home: () => views.home(state),
    courses: () => views.courses(state, c, id),
    room: () => views.room(state, c, ui),
    library: () => views.library(state),
    lab: () => views.lab(state, Object.hasOwn(tools, id) ? id : "compound"),
    history: () => views.history(state),
    about: () => views.about(state),
  };
  main.innerHTML = html[name]();
  document.title = views.names[name] + " · FinCoach AI";
  document.querySelector("#mode").textContent =
    state.mode === "Demo" ? "展示模式" : "Live AI 模式";
  nav
    .querySelectorAll("a")
    .forEach((a) =>
      a.setAttribute("aria-current", a.hash === "#" + name ? "page" : "false"),
    );
  main.querySelectorAll("[data-widget]").forEach(draw);
  const chat = main.querySelector(".chat");
  if (chat) chat.scrollTop = chat.scrollHeight;
  if (name === "room") {
    if (!("speechSynthesis" in window))
      for (const key of ["read", "stop"])
        main.querySelector('[data-act="' + key + '"]').disabled = true;
    if (!(window.SpeechRecognition || window.webkitSpeechRecognition)) {
      const mic = main.querySelector('[data-act="mic"]');
      mic.disabled = true;
      mic.textContent = "此瀏覽器未支援語音輸入";
    }
  }
}
async function api(path, body) {
  const options =
    body === undefined
      ? {}
      : { method: "POST", headers: { "X-Request-Id": crypto.randomUUID() } };
  if (body instanceof FormData) options.body = body;
  else if (body !== undefined) {
    options.body = JSON.stringify(body);
    options.headers["Content-Type"] = "application/json";
  }
  const response = await fetch("/api/" + path, options);
  const value = await response.json();
  if (!response.ok) throw Error(value.error || "連線失敗，請重試。");
  return value;
}
async function operation(fn) {
  if (busy) return;
  busy = true;
  main.setAttribute("aria-busy", "true");
  main.inert = true;
  note("正在處理…", true);
  try {
    if (recording) await recording;
    await fn();
    render();
    note("已完成");
  } catch (err) {
    note(err.message, true);
  } finally {
    busy = false;
    main.removeAttribute("aria-busy");
    main.inert = false;
  }
}
async function update(path, body) {
  state = await api(path, body);
}
async function learn(action, text) {
  const doc = document.querySelector("#materialChoice")?.value || null;
  await update("learn", {
    course: course().id,
    mode: ui.mode,
    action,
    text,
    documentId: doc,
    askMaterial: !!doc && document.querySelector("#askMaterial").checked,
  });
}
function silence() {
  window.speechSynthesis?.cancel();
  recognizer?.abort();
  recognizer = null;
}
function speak() {
  const text =
    state.messages
      .filter((m) => m.role === "tutor" && m.course === course().id)
      .at(-1)?.text || course().question;
  window.speechSynthesis.cancel();
  const utterance = new SpeechSynthesisUtterance(text);
  utterance.lang = "zh-TW";
  window.speechSynthesis.speak(utterance);
}
function listen() {
  recognizer?.abort();
  const Recognition =
    window.SpeechRecognition || window.webkitSpeechRecognition;
  recognizer = new Recognition();
  recognizer.lang = "zh-TW";
  recognizer.onresult = (evt) => {
    const input = main.querySelector("textarea");
    if (input) input.value = evt.results[0][0].transcript;
    note("已填入語音內容，可編輯後送出。");
  };
  recognizer.onerror = () =>
    note("無法取得語音，請確認麥克風權限或使用文字輸入。");
  recognizer.start();
  note("正在聆聽…");
}
main.addEventListener("click", async (evt) => {
  const b = evt.target.closest("[data-act]");
  if (!b || busy) return;
  const id = b.closest("[data-doc]")?.dataset.doc;
  const key = b.dataset.act;
  if (key === "read") return speak();
  if (key === "stop") return silence();
  if (key === "mic") {
    try {
      listen();
    } catch {
      note("語音輸入無法啟動。");
    }
    return;
  }
  if (key === "useDoc") {
    ui.documentId = id;
    location.hash = "room/" + state.current;
    return;
  }
  if (key === "deleteDoc" && !confirm("刪除此教材、片段及索引？")) return;
  if (key === "preview") {
    try {
      const { chunks } = await api("material/" + id);
      const p = main.querySelector("#preview");
      if (p) {
        p.innerHTML =
          "<h2>教材片段</h2>" +
          chunks
            .map(
              (c) =>
                '<article class="card"><strong>' +
                esc(c.location) +
                '</strong><p class="preview">' +
                esc(c.text) +
                "</p></article>",
            )
            .join("");
        p.scrollIntoView();
      }
    } catch (err) {
      note(err.message);
    }
    return;
  }
  await operation(async () => {
    if (key === "quizStart")
      await update("quiz/start", { course: course().id });
    else if (key === "feedback") await update("feedback", {});
    else if (key === "docTopic") {
      await update("material/topic", { documentId: id });
      ui.documentId = id;
      location.hash = "room/" + state.current;
    } else if (key === "deleteDoc") {
      await update("material/delete", { documentId: id });
      if (ui.documentId === id) ui.documentId = null;
    } else await learn(key === "start" ? "start" : b.dataset.action);
  });
});
main.addEventListener("submit", (evt) => {
  evt.preventDefault();
  const form = evt.target,
    values = new FormData(form);
  if (form.id === "chatForm")
    operation(() => learn("reply", values.get("text")));
  if (form.id === "quizForm") {
    const quiz = state.quizzes[course().id];
    operation(() =>
      update("quiz/submit", {
        course: course().id,
        quizId: quiz.id,
        answers: quiz.questions.map((_, i) => Number(values.get("q" + i))),
      }),
    );
  }
  if (form.id === "hallucinationForm") {
    operation(() =>
      update("hallucination-check", { text: values.get("text") }),
    );
  }
});
main.addEventListener("input", (evt) => {
  const box = evt.target.closest("[data-widget]");
  if (box) draw(box);
});
main.addEventListener("change", (evt) => {
  const input = evt.target;
  if (input.id === "course") {
    ui.documentId = null;
    location.hash = "room/" + input.value;
  }
  if (input.id === "learnMode") {
    ui.mode = input.value;
    operation(() => learn("start"));
  }
  if (input.id === "materialChoice") {
    ui.documentId = input.value;
    document.querySelector("#askMaterial").checked = !!input.value;
  }
  if (input.id === "upload" && input.files[0]) {
    const f = input.files[0];
    if (f.size > 3 * 1024 * 1024) {
      note("檔案超過 3 MiB。");
      return;
    }
    operation(async () => {
      const body = new FormData();
      body.append("file", f);
      await update("material", body);
      ui.documentId = state.documents.at(-1).id;
    });
  }
});
async function activity(kind) {
  if (
    !state ||
    busy ||
    document.hidden ||
    !["courses", "room", "lab"].includes(route().name)
  )
    return;
  if (recording) return;
  recording = api("activity", { kind, tool: route().id || "compound" })
    .then(({ seconds }) => {
      state.seconds = seconds;
    })
    .catch((err) => {
      if (!document.hidden) note(err.message);
    })
    .finally(() => {
      recording = null;
    });
  await recording;
}
let lastInput = Date.now();
for (const name of ["pointerdown", "keydown", "scroll"])
  document.addEventListener(
    name,
    () => {
      lastInput = Date.now();
    },
    { passive: true, capture: true },
  );
setInterval(() => {
  if (Date.now() - lastInput < 90000) activity("pulse");
}, 20000);
document.addEventListener("visibilitychange", () => {
  if (!document.hidden) activity("enter");
  else silence();
});
window.addEventListener("hashchange", () => {
  silence();
  render();
  window.scrollTo(0, 0);
  lastInput = Date.now();
  activity(route().name === "lab" ? "lab" : "enter");
});
async function boot() {
  try {
    state = await api("state");
    render();
    activity("enter");
  } catch (err) {
    main.innerHTML =
      "<h1>學習空間暫時無法開啟</h1><p>" +
      esc(err.message) +
      '</p><button id="retry">重新連線</button>';
    main.querySelector("#retry").onclick = boot;
  }
}
boot();
