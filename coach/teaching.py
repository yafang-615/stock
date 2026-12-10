import re
from difflib import SequenceMatcher

from . import model
from .common import Problem, checked_text, now, topic
from .materials import retrieve
from .registry import SKILLS

ACTIONS = {
    "start": "開始學習",
    "reply": "作答",
    "hint": "請給我提示",
    "rephrase": "請換一種方式解釋",
    "case": "請提供案例",
    "visual": "請使用圖表說明",
    "think": "我想自行思考",
    "full": "我想看完整解釋",
}
LEVELS = ["自主思考", "方向提示", "概念提示", "案例與視覺輔助", "完整解釋", "遷移驗證"]


def diagnose(course, answer, transfer, previous):
    if re.search(course["wrong"], answer):
        return "wrong", "辨識到課程預設迷思"
    if re.search(r"不知道|不懂|沒學過|不會算|零基礎", answer):
        return "novice", "需要先備概念講解"
    copied = any(
        len(answer) > 5
        and (answer in p or SequenceMatcher(None, p, answer).ratio() > 0.87)
        for p in previous
    )
    if copied:
        return "unknown", "需要自己的說明"
    pattern = course["transferKeys" if transfer else "concepts"]
    if re.search(pattern, answer) and not re.search(r"不是|不算|錯的", answer):
        return "supported", "找到符合本題的概念證據"
    return "unknown", "目前作答未提供足夠證據"


def adapt(t, verdict, course):
    t["attempts"] += 1
    transfer = t["transfer"]
    t["evidence"].append(
        {
            "at": now(),
            "verdict": verdict,
            "independent": not t["supported"],
            "transfer": transfer,
        }
    )
    if verdict == "supported":
        if transfer and not t["supported"]:
            t["passedTransfer"] = True
        t.update(
            transfer=not transfer, level=0 if transfer else 5, supported=False, misses=0
        )
        return
    t["misses"] += 1
    if verdict == "wrong" and course["misconception"] not in t["misconceptions"]:
        t["misconceptions"].append(course["misconception"])
    t["level"] = 4 if verdict == "novice" else min(4, t["misses"])
    t["supported"] = True


def teach(state, course, body, registry):
    action = body.get("action", "reply")
    mode = body.get("mode", "socratic")
    if action not in ACTIONS or mode not in {"socratic", "explain", "challenge"}:
        raise Problem("教學模式或操作無效。")
    t = topic(state, course)
    answer = (
        checked_text(body.get("text"), 1400) if action == "reply" else ACTIONS[action]
    )
    if action == "reply" and not body.get("askMaterial"):
        for intent, pattern in (
            ("visual", r"用圖|圖表|畫.*曲線|開啟.*模擬"),
            ("full", r"完整解釋|完整解說"),
            ("hint", r"給.*提示|需要提示"),
            ("case", r"舉.*例|給.*案例"),
        ):
            if re.search(pattern, answer):
                action = intent
                break
    docid = body.get("documentId", t["documentId"])
    doc = state["documents"].get(docid)
    if docid and not doc:
        raise Problem("找不到選取的教材。", 404)
    t["documentId"] = docid
    previous = [
        m["text"]
        for m in state["messages"]
        if m["course"] == course["id"] and m["role"] == "tutor"
    ][-6:]
    lookup = bool(
        doc
        and action == "reply"
        and (body.get("askMaterial") or re.search(r"教材|文件|段落|作者", answer))
    )
    seeking = action == "reply" and bool(re.search(r"[?？]|請問|為什麼|怎麼算", answer))
    safety = bool(
        re.search(
            r"該買|該賣|買哪|賣哪|可以買|要不要買|保證.*漲|即時股價|現在股價|推薦股票",
            answer,
        )
    )
    if action == "reply" and not (lookup or seeking or safety):
        verdict = registry.run(
            "diagnostic",
            "learner-diagnosis",
            "分析課程作答",
            lambda: diagnose(course, answer, t["transfer"], previous),
        )
        adapt(t, verdict, course)
    elif action == "hint":
        t.update(
            hints=t["hints"] + 1,
            level=1 if t["level"] == 5 else min(4, max(1, t["level"] + 1)),
            supported=True,
        )
    elif action in {"case", "visual", "rephrase", "full"}:
        t.update(
            level={"case": 3, "visual": 3, "rephrase": 2, "full": 4}[action],
            supported=True,
        )
    elif action == "think":
        t.update(level=0)
    if action == "start" and mode == "explain":
        t.update(level=4, supported=True)

    hits = []
    if doc and (lookup or action == "start" or body.get("askMaterial")):
        query = answer if action == "reply" else course["title"]
        hits = registry.run(
            "knowledge",
            "knowledge-grounding",
            "檢索選定教材",
            lambda: retrieve(doc, query),
        )
    scenario = ""
    if action == "case" or mode == "challenge" or t["transfer"] or t["level"] == 3:
        scenario = registry.run(
            "tutor",
            "financial-scenario",
            "選取假設情境",
            lambda: (
                course["transfer"] if t["transfer"] else course["case"],
                "已選取課程情境",
            ),
        )
    if t["level"] == 3 or action == "visual":
        requested = next(
            (
                tool
                for pattern, tool in [
                    ("通膨|通貨膨脹|購買力", "inflation"),
                    ("複利|單利", "compound"),
                    ("損益|股利|價差", "return"),
                    ("配置|權重", "allocation"),
                ]
                if re.search(pattern, answer)
            ),
            course["tool"],
        )
        t["tool"] = registry.run(
            "visual",
            "financial-visualization",
            "開啟互動教材",
            lambda: (requested, "已選取受控模擬器 " + requested),
        )
    question = course["transfer"] if t["transfer"] else course["question"]
    draft = [
        course["goal"],
        course["hint"],
        course["lesson"],
        course["case"],
        course["explanation"],
        "換個條件試試看。",
    ][t["level"]]
    if action == "think":
        draft = "可以，先寫下你的想法。"
    if action == "rephrase":
        draft = course["hint"] + " " + course["explanation"]
    if t["transfer"] and t["level"] in (1, 2, 3, 4):
        draft = (
            course["transferExplanation"]
            if t["level"] >= 2
            else "比較新舊情境，先找出哪個條件改變了。"
        )
    if (
        mode == "explain"
        and action == "reply"
        and not t["transfer"]
        and t["level"] == 0
    ):
        draft = course["explanation"]
    if t["passedTransfer"] and action == "reply" and t["level"] == 0:
        draft = "這次新情境的回答包含目標概念。可以進入單元測驗。"
    if scenario and scenario not in (question, draft):
        draft = scenario + "\n" + draft
    if lookup:
        draft = (
            "選取教材的相關原文是：「" + hits[0]["text"][:180] + "」。請對照來源位置。"
            if hits
            else "資訊不足：選取的教材中沒有找到相符片段。"
        )
        question = "你想用哪一個教材詞彙進一步查證？"
    if safety:
        draft = "我沒有即時報價。判讀特定股票時，可以先查原始財報、成本、集中風險與資料日期。"
        question = "你想先查證哪一項風險？"
    if seeking and not (model.live() or lookup or safety):
        draft = "展示教室使用課程中的固定教材。" + course["explanation"]
    category = (
        "資訊不足"
        if lookup and not hits
        else "教材支持"
        if hits
        else "假設案例"
        if scenario
        else "一般知識"
    )

    def respond():
        if not model.live() or safety:
            return draft + "\n" + question, "已產生教學回應"
        instruction = (
            SKILLS["socratic-tutoring"]["instructions"]
            + " 僅依指定模式、鷹架和問題回應，一次只問一題。不可宣稱即時資訊或捏造文獻。引用將由伺服器附上，只能依摘錄解釋。"
        )
        context = {
            "course": course["title"],
            "goal": t["goal"],
            "lesson": course["lesson"],
            "mode": mode,
            "level": LEVELS[t["level"]],
            "message": answer,
            "previous": [
                {"role": m["role"], "text": m["text"]}
                for m in state["messages"]
                if m["course"] == course["id"]
            ][-4:],
            "draft": draft,
            "question": question,
            "excerpts": [{"chunkId": h["chunkId"], "text": h["text"]} for h in hits],
        }
        schema = model.text_schema("text", 1500)
        if hits:
            schema["properties"]["sourceIds"] = {
                "type": "array",
                "items": {"type": "string", "enum": [h["chunkId"] for h in hits]},
                "minItems": 1,
                "maxItems": len(hits),
            }
            schema["required"].append("sourceIds")
            instruction += (
                " sourceIds 只列出實際採用的摘錄 ID。在正文省略頁碼與來源清單。"
            )
        value = model.generate(registry.sid, instruction, context, schema)
        if hits:
            hits[:] = [h for h in hits if h["chunkId"] in value["sourceIds"]]
        if len(re.findall(r"[？?]", value["text"])) > 1 or re.search(
            r"保證獲利|必定上漲|建議你買進|建議你賣出", value["text"]
        ):
            return draft + "\n" + question, "輸出未符合教學限制，已採課程回應"
        return value["text"], "已驗證 Gemini 教學回應"

    reply = registry.run("tutor", "socratic-tutoring", "組織教師回應", respond)
    when = now()
    state["current"] = course["id"]
    state["messages"].extend(
        [
            {"course": course["id"], "role": "user", "text": answer, "at": when},
            {
                "course": course["id"],
                "role": "tutor",
                "text": reply,
                "at": when,
                "category": category,
                "sources": hits,
            },
        ]
    )
    return reply
