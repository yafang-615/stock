import json
from time import perf_counter

from jsonschema import Draft202012Validator, ValidationError

from .common import ROOT, Problem, now

ROLES = {
    "orchestrator": (
        "教學協調員",
        "依工作階段與操作路由，保存狀態。",
        "操作與狀態",
        "教學步驟與狀態",
    ),
    "tutor": (
        "AI 教師",
        "提出單一問題、解釋概念並提供新情境。",
        "學習目標與鷹架",
        "教師訊息",
    ),
    "diagnostic": (
        "診斷助教",
        "辨識理解與錯誤概念的可觀察證據。",
        "學員作答",
        "診斷標記",
    ),
    "knowledge": (
        "資料查核員",
        "依教材範圍檢索，記錄來源位置。",
        "文件與問題",
        "來源片段",
    ),
    "visual": ("視覺助教", "選擇教學模擬器。", "課程與視覺需求", "元件種類"),
    "assessment": (
        "評量助教",
        "組卷、評分並整理學習回饋。",
        "題目、作答與證據",
        "評量或回饋",
    ),
}
OWNERS = {
    "socratic-tutoring": "tutor",
    "learner-diagnosis": "diagnostic",
    "knowledge-grounding": "knowledge",
    "financial-visualization": "visual",
    "adaptive-assessment": "assessment",
    "financial-scenario": "tutor",
    "finance-hallucination-check": "knowledge",
}


def load_skills():
    skills = {}
    for key, agent in OWNERS.items():
        raw = (ROOT / "skills" / key / "SKILL.md").read_text("utf8")
        _, meta, body = raw.split("---", 2)
        header = dict(line.split(": ", 1) for line in meta.strip().splitlines())
        if header["name"] != key or not header["description"] or "## 流程" not in body:
            raise ValueError("Invalid skill: " + key)
        schema = json.loads(
            (ROOT / "skills" / key / "output.schema.json").read_text("utf8")
        )
        Draft202012Validator.check_schema(schema)
        skills[key] = {
            "outputSchema": schema,
            "id": key,
            "agentId": agent,
            "description": header["description"],
            "instructions": body.strip(),
        }
    return skills


SKILLS = load_skills()


class Registry:
    def __init__(self, state, sid):
        self.state = state
        self.sid = sid

    def run(self, agent, skill, task, fn):
        if skill and OWNERS.get(skill) != agent:
            raise ValueError("Role cannot execute skill")
        start = perf_counter()
        record = {
            "agentId": agent,
            "skillId": skill,
            "sessionId": self.sid[:16],
            "task": task,
            "startedAt": now(),
        }
        try:
            output, summary = fn()
            if skill:
                try:
                    Draft202012Validator(SKILLS[skill]["outputSchema"]).validate(output)
                except ValidationError:
                    raise Problem("技能輸出未符合規格，請檢查課程設定。", 502) from None
            record.update(status="完成", summary=summary)
            return output
        except Exception:
            record.update(status="失敗", summary="此次任務未完成")
            raise
        finally:
            record["durationMs"] = round((perf_counter() - start) * 1000, 2)
            self.state["runs"].append(record)
            if skill:
                self.state["skillRuns"].append(dict(record))
