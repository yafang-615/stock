import json
try:
    from datetime import UTC, datetime
except ImportError:
    from datetime import datetime, timezone

    UTC = timezone.utc
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
COURSES = {
    item["id"]: item
    for item in json.loads((ROOT / "content/courses.json").read_text("utf8"))
}


class Problem(Exception):
    def __init__(self, message, status=400):
        super().__init__(message)
        self.status = status


def now():
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def fresh():
    return {
        "current": "compound",
        "topics": {},
        "documents": {},
        "messages": [],
        "results": [],
        "runs": [],
        "skillRuns": [],
        "events": [],
        "quizzes": {},
        "feedback": "",
        "requests": [],
        "lastSeen": 0,
        "seconds": 0,
    }


def topic(state, course):
    return state["topics"].setdefault(
        course["id"],
        {
            "goal": course["goal"],
            "level": 0,
            "attempts": 0,
            "hints": 0,
            "misses": 0,
            "misconceptions": [],
            "evidence": [],
            "transfer": False,
            "passedTransfer": False,
            "supported": False,
            "tool": None,
            "documentId": None,
        },
    )


def checked_text(value, maximum):
    if not isinstance(value, str) or not value.strip() or len(value) > maximum:
        raise Problem("文字空白或超出長度限制。")
    return value.strip()
