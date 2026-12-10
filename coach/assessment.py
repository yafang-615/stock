import secrets
import uuid

from . import model
from .common import Problem, now, topic
from .registry import SKILLS


def make_quiz(state, course):
    questions = []
    keys = []
    for prompt, options, correct, why in course["quiz"]:
        order = list(range(len(options)))
        secrets.SystemRandom().shuffle(order)
        questions.append({"prompt": prompt, "options": [options[i] for i in order]})
        keys.append((order.index(correct), why))
    quiz = {
        "id": uuid.uuid4().hex,
        "course": course["id"],
        "questions": questions,
        "keys": keys,
        "hintStart": topic(state, course)["hints"],
    }
    state["quizzes"][course["id"]] = quiz
    return quiz, "已依課程題庫組卷"


def grade(state, course, body):
    quiz = state["quizzes"].get(course["id"])
    answers = body.get("answers")
    if not quiz or body.get("quizId") != quiz["id"]:
        raise Problem("測驗已提交或更新，請重新開始。", 409)
    if (
        not isinstance(answers, list)
        or len(answers) != len(quiz["keys"])
        or any(
            type(a) is not int or not 0 <= a < len(q["options"])
            for a, q in zip(answers, quiz["questions"])
        )
    ):
        raise Problem("請完成每一題再交卷。")
    review = [
        {**q, "selected": a, "correct": k, "why": why}
        for q, a, (k, why) in zip(quiz["questions"], answers, quiz["keys"])
    ]
    score = sum(item["selected"] == item["correct"] for item in review)
    result = {
        "course": course["id"],
        "title": course["title"],
        "at": now(),
        "score": score,
        "total": len(review),
        "review": review,
        "independent": topic(state, course)["hints"] == quiz["hintStart"],
    }
    state["results"].append(result)
    state["feedback"] = ""
    del state["quizzes"][course["id"]]
    return result, f"答對 {score}/{len(review)} 題"


def feedback(state, sid):
    results = state["results"]
    evidence = [(key, t) for key, t in state["topics"].items() if t["attempts"]]
    if not evidence and not results:
        raise Problem("完成一次作答後即可取得個人回饋。")
    parts = []
    if results:
        last = results[-1]
        parts.append(
            f"最近一次「{last['title']}」答對 {last['score']}/{last['total']} 題。"
        )
        wrong = next((r for r in last["review"] if r["correct"] != r["selected"]), None)
        parts.append(
            "請重做這題並說明理由：" + wrong["prompt"]
            if wrong
            else "下一步可嘗試不同情境，口頭說明解法。"
        )
    if evidence:
        _, t = evidence[-1]
        parts.append(
            f"在「{t['goal']}」的練習中已有 {t['attempts']} 次作答，使用提示按鈕 {t['hints']} 次。"
        )
        parts.append(
            "試著在新情境獨立解釋一次。"
            if not t["passedTransfer"]
            else "已留下遷移作答證據，可隔天再次練習。"
        )
    value = " ".join(parts)
    if model.live():
        value = model.generate(
            sid,
            SKILLS["adaptive-assessment"]["instructions"] + " 依據資料整理具體回饋。",
            {"evidence": value},
            model.text_schema("feedback", 700),
        )["feedback"]
    state["feedback"] = value
    return value, "已依實際評量與作答整理回饋"
