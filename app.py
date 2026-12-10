import copy
import json
import os
import re
import time
from functools import wraps
from typing import cast
from urllib.parse import urlsplit

from dotenv import load_dotenv
from flask import Flask, jsonify, make_response, request, send_from_directory
from flask.json.provider import DefaultJSONProvider
from werkzeug.exceptions import HTTPException

from coach import assessment, hallucination, materials, model, store
from coach.common import ROOT, Problem, checked_text, now, topic
from coach.registry import ROLES, SKILLS, Registry
from coach.teaching import ACTIONS, LEVELS, teach

load_dotenv(ROOT / ".env")
app = Flask(__name__, static_folder=None)
cast(DefaultJSONProvider, app.json).ensure_ascii = False
app.config["MAX_CONTENT_LENGTH"] = materials.MAX_BYTES + 16384
COOKIE = "fincoach_session"
DEV_SKILLS = json.loads((ROOT / "content/dev-skills.json").read_text("utf8"))


@app.after_request
def headers(response):
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "same-origin"
    response.headers["Content-Security-Policy"] = (
        "default-src 'self'; script-src 'self'; style-src 'self'; img-src 'self' data:; connect-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'none'; form-action 'self'"
    )
    if request.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.errorhandler(Problem)
def problem(error):
    return jsonify(error=str(error)), error.status


@app.errorhandler(HTTPException)
def http_error(error):
    return jsonify(
        error="上傳超過 3 MiB 限制。" if error.code == 413 else "要求格式或路徑無效。"
    ), error.code


@app.errorhandler(Exception)
def unexpected(error):
    app.logger.error("Service error: %s", type(error).__name__)
    return jsonify(error="服務暫時無法完成操作，請檢查資料庫與伺服器設定。"), 503


@app.before_request
def same_origin():
    origin = request.headers.get("Origin")
    if (
        request.path.startswith("/api/")
        and request.method != "GET"
        and (
            request.headers.get("Sec-Fetch-Site") == "cross-site"
            or (origin and urlsplit(origin).netloc != request.host)
        )
    ):
        raise Problem("請從本網站提交操作。", 403)


@app.get("/")
def home():
    return send_from_directory(ROOT / "public", "index.html")


@app.get("/favicon.ico")
def favicon():
    return "", 204


@app.get("/<name>")
def static_asset(name):
    return send_from_directory(ROOT / "public", name)


@app.get("/references/<name>")
def reference(name):
    if name not in {
        "theory-and-references.md",
        "architecture.md",
        "skill-contributions.md",
        "design-thinking.md",
        "testing.md",
        "accessibility.md",
    }:
        raise Problem("找不到文件。", 404)
    return send_from_directory(
        ROOT / "docs", name, mimetype="text/plain; charset=utf-8"
    )


def session_id():
    token = request.cookies.get(COOKIE, "")
    if not re.fullmatch(r"[A-Za-z0-9_-]{43}", token):
        raise Problem("請先開啟學習空間。", 401)
    return store.identify(token)


def view(state):
    catalog = materials.courses(state)
    return {
        **{
            k: state[k]
            for k in (
                "current",
                "topics",
                "messages",
                "results",
                "events",
                "feedback",
                "seconds",
                "runs",
                "skillRuns",
            )
        },
        "documents": [
            {k: d[k] for k in ("id", "name", "at", "status", "topic")}
            | {"count": len(d["chunks"]), "preview": d["chunks"][0]["text"]}
            for d in state["documents"].values()
        ],
        "courses": [
            {
                k: c[k]
                for k in ("id", "title", "goal", "lesson", "case", "question", "tool")
            }
            for c in catalog.values()
        ],
        "quizzes": {
            k: {a: q[a] for a in ("id", "course", "questions")}
            for k, q in state["quizzes"].items()
        },
        "mode": "Live AI" if model.live() else "Demo",
        "storage": "PostgreSQL" if os.getenv("DATABASE_URL") else "本機 SQLite",
        "roles": ROLES,
        "skills": list(SKILLS.values()),
        "devSkills": DEV_SKILLS,
        "actions": ACTIONS,
        "levels": LEVELS,
    }


@app.get("/api/state")
def get_state():
    token = None
    try:
        _, state = store.read(session_id())
    except Problem as error:
        if error.status != 401:
            raise
        token = store.create()
        _, state = store.read(store.identify(token))
    response = make_response(jsonify(view(state)))
    if token:
        response.set_cookie(
            COOKIE,
            token,
            httponly=True,
            samesite="Strict",
            secure=bool(os.getenv("VERCEL")) or request.is_secure,
            max_age=60 * 60 * 24 * 180,
            path="/",
        )
    return response


def mutation(fn):
    @wraps(fn)
    def handle(**route):
        sid = session_id()
        rev, state = store.read(sid)
        request_id = request.headers.get("X-Request-Id", "")
        if not re.fullmatch(r"[a-zA-Z0-9-]{12,80}", request_id):
            raise Problem("缺少有效操作識別碼。")
        if request_id in state["requests"]:
            return jsonify(view(state))
        initial = copy.deepcopy(state)
        registry = Registry(state, sid)
        try:
            fn(state, registry, **route)
        except Problem:
            # Preserve failed run summaries without committing partial learning progress.
            if len(state["runs"]) > len(initial["runs"]):
                initial.update(runs=state["runs"], skillRuns=state["skillRuns"])
                store.save(sid, rev, initial)
            raise
        state["requests"] = (state["requests"] + [request_id])[-300:]
        store.save(sid, rev, state)
        return jsonify(view(state))

    return handle


def event(state, kind, detail):
    state["events"].append({"at": now(), "kind": kind, "detail": detail})


def payload():
    data = request.get_json()
    if not isinstance(data, dict):
        raise Problem("請提供有效的 JSON 物件。")
    for key in ("course", "action", "mode", "documentId", "quizId"):
        if data.get(key) is not None and not isinstance(data[key], str):
            raise Problem("欄位格式不正確。")
    return data


@app.post("/api/learn")
@mutation
def learn(state, registry):
    body = payload()
    course = materials.courses(state).get(body.get("course"))
    if not course:
        raise Problem("找不到此課程。", 404)

    def run():
        teach(state, course, body, registry)
        return None, "已更新課程狀態與對話"

    registry.run("orchestrator", None, "協調教學回合", run)
    event(state, "教室", course["title"] + " · " + ACTIONS[body.get("action", "reply")])


@app.post("/api/quiz/<action>")
@mutation
def quiz(state, registry, action=None):
    body = payload()
    action = request.path.rsplit("/", 1)[-1]
    course = materials.courses(state).get(body.get("course"))
    if action not in {"start", "submit"} or not course:
        raise Problem("找不到該測驗。", 404)
    state["current"] = course["id"]
    fn = (
        (lambda: assessment.make_quiz(state, course))
        if action == "start"
        else (lambda: assessment.grade(state, course, body))
    )
    registry.run(
        "assessment",
        "adaptive-assessment",
        "建立測驗" if action == "start" else "批改測驗",
        fn,
    )
    event(
        state,
        "測驗",
        course["title"] + (" · 開始" if action == "start" else " · 已交卷"),
    )


@app.post("/api/feedback")
@mutation
def feedback(state, registry):
    registry.run(
        "assessment",
        "adaptive-assessment",
        "整理學習回饋",
        lambda: assessment.feedback(state, registry.sid),
    )
    event(state, "回饋", "取得學習回饋")


@app.post("/api/material")
@mutation
def material(state, registry):
    file = request.files.get("file")
    if not file:
        raise Problem("請選擇檔案。")
    if len(state["documents"]) >= 12:
        raise Problem("每個學習階段最多保留 12 份教材。")
    doc = materials.parse(file, registry.sid)
    state["documents"][doc["id"]] = doc
    event(state, "教材", "完成解析 " + doc["name"])


@app.post("/api/material/<action>")
@mutation
def manage_material(state, registry, action=None):
    body = payload()
    doc = state["documents"].get(body.get("documentId"))
    if not doc:
        raise Problem("找不到此教材。", 404)
    action = request.path.rsplit("/", 1)[-1]
    key = "doc-" + doc["id"]
    if action == "topic":
        doc["topic"] = True
        state["current"] = key
        topic(state, materials.courses(state)[key])["documentId"] = doc["id"]
    elif action == "delete":
        del state["documents"][doc["id"]]
        if state["current"] == key:
            state["current"] = "compound"
        state["quizzes"].pop(key, None)
        for t in state["topics"].values():
            if t["documentId"] == doc["id"]:
                t["documentId"] = None
        for msg in state["messages"]:
            if "sources" in msg:
                msg["sources"] = [
                    s for s in msg["sources"] if s["documentId"] != doc["id"]
                ]
    else:
        raise Problem("未知教材操作。", 404)
    event(state, "教材", ("建立主題 " if action == "topic" else "刪除 ") + doc["name"])


@app.get("/api/material/<docid>")
def preview(docid):
    _, state = store.read(session_id())
    doc = state["documents"].get(docid)
    if not doc:
        raise Problem("找不到此教材。", 404)
    return jsonify(chunks=doc["chunks"])


@app.post("/api/activity")
@mutation
def activity(state, registry):
    body = payload()
    clock = time.time()
    if body.get("kind") == "pulse":
        elapsed = clock - state["lastSeen"]
        if 0 < elapsed <= 40:
            state["seconds"] += int(elapsed)
    elif body.get("kind") == "lab" and body.get("tool") in {
        "compound",
        "inflation",
        "return",
        "allocation",
    }:
        event(state, "實驗室", body["tool"])
    elif body.get("kind") != "enter":
        raise Problem("活動類型無效。")
    state["lastSeen"] = clock


@app.post("/api/hallucination-check")
@mutation
def hallucination_check(state, registry):
    body = payload()
    claim_text = checked_text(body.get("text"), 4000)
    result = registry.run(
        "knowledge",
        "finance-hallucination-check",
        "查核理財敘述幻覺",
        lambda: hallucination.analyze_claim(claim_text, state.get("documents")),
    )
    state["results"].append(
        {
            "kind": "hallucination-check",
            "claim": claim_text,
            "result": result,
            "at": now(),
        }
    )
    event(
        state,
        "查核",
        f"風險等級 {result['riskLevel']}，偵測 {len(result['flags'])} 項可疑訊號",
    )



if __name__ == "__main__":
    app.run(host="127.0.0.1", port=int(os.getenv("PORT", "5000")))
