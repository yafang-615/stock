import io
import os
import tempfile
import unittest
import uuid
from pathlib import Path
from unittest.mock import Mock, patch

import requests
from PIL import Image
from reportlab.pdfgen import canvas

from app import app
from coach import store
from coach.common import COURSES, Problem
from coach.registry import OWNERS, load_skills


class Classroom(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        env = patch.dict(
            os.environ,
            {
                "GEMINI_API_KEY": "",
                "GEMINI_MODEL": "",
                "DATABASE_URL": "",
                "VERCEL": "",
                "FINCOACH_SQLITE": str(Path(self.tmp.name) / "db.sqlite"),
            },
        )
        env.start()
        self.addCleanup(env.stop)
        self.client = app.test_client()
        self.initial = self.client.get("/api/state").get_json()

    def post(self, path, body=None, client=None, ident=None, file=None):
        response = (client or self.client).post(
            "/api/" + path,
            headers={"X-Request-Id": ident or uuid.uuid4().hex},
            **({"data": {"file": file}} if file else {"json": body or {}}),
        )
        if file:
            response.request.environ["wsgi.input"].close()
        return response

    def turn(self, action="reply", text="", course="compound", **extra):
        r = self.post(
            "learn", {"course": course, "action": action, "text": text, **extra}
        )
        self.assertEqual(r.status_code, 200, r.get_json())
        return r.get_json()

    def test_boot_and_schema(self):
        self.assertEqual(self.initial["mode"], "Demo")
        self.assertFalse(self.initial["messages"])
        self.assertEqual(len(self.initial["courses"]), 6)
        self.assertEqual(set(load_skills()), set(OWNERS))
        self.assertEqual(
            {skill["id"] for skill in self.initial["devSkills"]},
            {"frontend-ui-engineering", "accessibility-engineering", "unslop"},
        )
        self.assertTrue(
            all(skill["kind"] == "development" for skill in self.initial["devSkills"])
        )
        reference = self.client.get("/references/accessibility.md")
        self.assertEqual(reference.status_code, 200)
        reference.close()
        for c in self.initial["courses"]:
            self.assertTrue(c["question"])
            self.assertNotIn("quiz", c)
        token = self.client.get_cookie("fincoach_session")
        self.assertTrue(token.http_only)
        rev, data = store.read(store.identify(token.value))
        self.assertNotIn(token.value, str(data))
        store.save(store.identify(token.value), rev, data)
        with self.assertRaises(Problem):
            store.save(store.identify(token.value), rev, data)

    def test_adapt_transfer_and_independence(self):
        state = self.turn("start")
        self.assertEqual(
            {r["agentId"] for r in state["runs"]}, {"orchestrator", "tutor"}
        )
        for level in (1, 2, 3):
            state = self.turn(text="每年都一樣")
            self.assertEqual(state["topics"]["compound"]["level"], level)
        self.assertEqual(state["topics"]["compound"]["tool"], "compound")
        state = self.turn(text="因為利息再投入，所以次年的本金增加")
        self.assertEqual(state["topics"]["compound"]["level"], 5)
        copied = state["messages"][-1]["text"]
        state = self.turn(text=copied)
        self.assertFalse(state["topics"]["compound"]["passedTransfer"])
        self.assertEqual(self.turn("full")["topics"]["compound"]["level"], 4)
        first = self.turn(text="沒學過", course="stock")
        self.assertEqual(first["topics"]["stock"]["level"], 4)
        self.turn(text="先計算價差再加上股利", course="stock")
        final = self.turn(text="收益是來自價差，賣出時多收到五元", course="stock")
        self.assertTrue(final["topics"]["stock"]["passedTransfer"])
        self.assertTrue(final["topics"]["stock"]["evidence"][-1]["independent"])
        self.assertEqual(self.turn("hint")["topics"]["compound"]["hints"], 1)

    def test_skill_runs_and_assessment(self):
        for action in ("case", "visual", "rephrase", "think"):
            self.turn(action)
        self.turn(text="配息一定賺", course="stock")
        doc = self.post(
            "material", file=(io.BytesIO("複利的利息再投入".encode()), "利息.txt")
        ).get_json()["documents"][0]
        state = self.turn(text="請查教材的再投入", documentId=doc["id"])
        for cid in ("compound", "stock", "budget", "risk", "etf", "sources"):
            quiz = self.post("quiz/start", {"course": cid}).get_json()["quizzes"][cid]
            answers = [
                q["options"].index(src[1][src[2]])
                for q, src in zip(quiz["questions"], COURSES[cid]["quiz"])
            ]
            body = {"course": cid, "quizId": quiz["id"], "answers": answers}
            self.assertEqual(
                self.post("quiz/submit", {**body, "answers": []}).status_code, 400
            )
            state = self.post("quiz/submit", body).get_json()
            self.assertEqual(state["results"][-1]["score"], len(answers))
            self.assertEqual(self.post("quiz/submit", body).status_code, 409)
        state = self.post("feedback").get_json()
        self.assertTrue(state["feedback"])
        state = self.post(
            "hallucination-check",
            {"text": "年化配息率 8% 且穩賺不賠"},
        ).get_json()
        self.assertEqual({r["skillId"] for r in state["skillRuns"]}, set(OWNERS))
        for run in state["skillRuns"]:
            self.assertEqual(OWNERS[run["skillId"]], run["agentId"])
            self.assertTrue(run["summary"])
            self.assertIn("durationMs", run)
        self.assertEqual(
            self.client.get("/api/state").get_json()["results"], state["results"]
        )

    def test_material_isolation_and_citations(self):
        other = app.test_client()
        other.get("/api/state")
        csv = '項目,內容\n利息,"滾入本金,按年計息"'
        doc = self.post(
            "material", file=(io.BytesIO(csv.encode()), "教學.csv")
        ).get_json()["documents"][0]
        did = doc["id"]
        chunks = self.client.get("/api/material/" + did).get_json()["chunks"]
        state = self.turn(text="教材中的按年計息", documentId=did)
        self.assertEqual(state["messages"][-1]["sources"][0], chunks[1])
        empty = self.turn(text="zzzzzz", documentId=did, askMaterial=True)
        self.assertEqual(empty["messages"][-1]["category"], "資訊不足")
        self.assertEqual(other.get("/api/material/" + did).status_code, 404)
        self.assertFalse(other.get("/api/state").get_json()["messages"])
        self.assertEqual(
            self.post("material/delete", {"documentId": did}, client=other).status_code,
            404,
        )
        state = self.post("material/topic", {"documentId": did}).get_json()
        self.assertIn("doc-" + did, [c["id"] for c in state["courses"]])
        state = self.post("material/delete", {"documentId": did}).get_json()
        self.assertFalse(state["documents"])
        self.assertFalse(state["messages"][1]["sources"])

    def test_visual_request_and_quota(self):
        state = self.turn(text="請用圖表說明通膨對購買力的影響")
        self.assertEqual(state["topics"]["compound"]["tool"], "inflation")
        self.assertEqual(state["topics"]["compound"]["attempts"], 0)
        sid = store.identify(self.client.get_cookie("fincoach_session").value)
        with patch("coach.store.time.time", return_value=3601):
            for _ in range(40):
                store.reserve_call(sid)
            with self.assertRaises(Problem) as limited:
                store.reserve_call(sid)
            self.assertEqual(limited.exception.status, 429)

    def test_live_retrieval_verifies_source_ids(self):
        doc = self.post(
            "material", file=(io.BytesIO("複利：利息再投入。".encode()), "learning.txt")
        ).get_json()["documents"][0]
        did = doc["id"]
        hits = self.client.get("/api/material/" + did).get_json()["chunks"]
        with (
            patch.dict(
                os.environ, {"GEMINI_API_KEY": "test-secret", "GEMINI_MODEL": "fake"}
            ),
            patch("coach.model.requests.post") as mock,
        ):
            import json

            def answer(chunk_id):
                return self.model_response(
                    json.dumps(
                        {
                            "text": "原文提到利息再投入。下一期的本金會是多少？",
                            "sourceIds": [chunk_id],
                        }
                    )
                )

            mock.return_value = answer(hits[0]["chunkId"])
            reply = self.turn(text="教材複利", documentId=did)["messages"][-1]
            self.assertEqual(reply["sources"], hits)
            mock.return_value = answer("unretrieved")
            bad = self.post(
                "learn", {"course": "compound", "text": "教材複利", "documentId": did}
            )
            self.assertEqual(bad.status_code, 502)

    def test_pdf_and_images(self):
        for scanned in [False, True]:
            buf = io.BytesIO()
            pdf = canvas.Canvas(buf)
            if scanned:
                pdf.rect(10, 10, 25, 25)
            else:
                pdf.drawString(50, 600, "Principal and interest.")
                pdf.showPage()
                pdf.drawString(50, 600, "Reinvestment.")
            pdf.save()
            buf.seek(0)
            response = self.post("material", file=(buf, "book.pdf"))
            if scanned:
                self.assertEqual(response.status_code, 422)
                self.assertIn("OCR", response.get_json()["error"])
            else:
                did = response.get_json()["documents"][0]["id"]
                chunk = self.client.get("/api/material/" + did).get_json()["chunks"][1]
                self.assertEqual(chunk["location"], "第 2 頁")
                self.assertIn("Reinvestment", chunk["text"])
        for fmt, ext in [("JPEG", "jpg"), ("PNG", "png")]:
            buf = io.BytesIO()
            Image.new("RGB", (12, 12)).save(buf, format=fmt)
            blob = buf.getvalue()
            self.assertEqual(
                self.post("material", file=(io.BytesIO(blob), "x." + ext)).status_code,
                422,
            )
            with (
                patch.dict(
                    os.environ, {"GEMINI_API_KEY": "synthetic", "GEMINI_MODEL": "test"}
                ),
                patch("coach.model.requests.post") as mock,
            ):
                mock.return_value = self.model_response(
                    '{"description":"圖中有兩條模擬曲線。"}'
                )
                doc = self.post(
                    "material", file=(io.BytesIO(blob), "x." + ext)
                ).get_json()["documents"][-1]
                self.assertIn("模擬曲線", doc["preview"])
                parts = mock.call_args.kwargs["json"]["contents"][0]["parts"]
                self.assertTrue(parts[1]["inlineData"]["data"])
        self.assertEqual(
            self.post("material", file=(io.BytesIO(b"bad image"), "x.png")).status_code,
            422,
        )
        self.assertEqual(
            self.post(
                "material", file=(io.BytesIO(b"a" * (3 * 1024 * 1024 + 1)), "x.txt")
            ).status_code,
            413,
        )

    @staticmethod
    def model_response(text, status=200):
        reply = Mock(status_code=status)
        reply.json.return_value = {
            "candidates": [{"content": {"parts": [{"text": text}]}}]
        }
        return reply

    def test_live_contract_errors_and_failed_logs(self):
        with (
            patch.dict(
                os.environ,
                {"GEMINI_API_KEY": "test-secret-only", "GEMINI_MODEL": "fake-model"},
            ),
            patch("coach.model.requests.post") as mock,
        ):
            mock.return_value = self.model_response(
                '{"text":"先算第二年的本金，好嗎？"}'
            )
            state = self.turn("start")
            self.assertEqual(state["mode"], "Live AI")
            self.assertNotIn("test-secret-only", str(state))
            self.assertEqual(mock.call_count, 1)
            for status, body, want in [
                (429, "", 429),
                (403, "", 502),
                (200, '{"wrong":0}', 502),
            ]:
                mock.return_value = self.model_response(body, status)
                self.assertEqual(
                    self.post(
                        "learn", {"course": "compound", "action": "full"}
                    ).status_code,
                    want,
                )
            mock.side_effect = requests.Timeout
            self.assertEqual(
                self.post(
                    "learn", {"course": "compound", "action": "full"}
                ).status_code,
                504,
            )
            final = self.client.get("/api/state").get_json()
            self.assertEqual(len(final["messages"]), 2)
            self.assertEqual(final["skillRuns"][-1]["status"], "失敗")
            self.assertEqual(final["topics"]["compound"]["level"], 0)

    def test_retries_financial_guard_and_time(self):
        ident = uuid.uuid4().hex
        for _ in range(2):
            reply = self.post(
                "learn",
                {"course": "stock", "text": "現在該買哪一檔股票？"},
                ident=ident,
            )
        state = reply.get_json()
        self.assertEqual(len(state["messages"]), 2)
        self.assertIn("即時報價", state["messages"][-1]["text"])
        with patch("app.time.time", side_effect=[1000, 1020, 1400]):
            self.post("activity", {"kind": "enter"})
            self.post("activity", {"kind": "pulse"})
            state = self.post("activity", {"kind": "pulse"}).get_json()
        self.assertEqual(state["seconds"], 20)
        self.assertEqual(
            self.client.post(
                "/api/learn", headers={"Origin": "https://other.invalid"}
            ).status_code,
            403,
        )


    def test_finance_hallucination_check(self):
        res = self.post(
            "hallucination-check",
            {"text": "這檔高股息 ETF 穩賺不賠、年化 12%，趕快買進！"},
        )
        self.assertEqual(res.status_code, 200, res.get_json())
        data = res.get_json()
        latest = data["results"][-1]
        self.assertEqual(latest["result"]["riskLevel"], "high")
        self.assertGreater(len(latest["result"]["flags"]), 0)
        run = data["skillRuns"][-1]
        self.assertEqual(run["skillId"], "finance-hallucination-check")
        self.assertEqual(run["agentId"], "knowledge")
        self.assertEqual(run["status"], "完成")

        bad = self.post("hallucination-check", {"text": "   "})
        self.assertEqual(bad.status_code, 400)

        with patch(
            "app.hallucination.analyze_claim",
            return_value=({"riskLevel": "high"}, "invalid"),
        ):
            invalid_out = self.post(
                "hallucination-check", {"text": "保證獲利 10%"}
            )
            self.assertEqual(invalid_out.status_code, 502)
            after = self.client.get("/api/state").get_json()
            self.assertEqual(after["skillRuns"][-1]["status"], "失敗")


if __name__ == "__main__":
    unittest.main()
