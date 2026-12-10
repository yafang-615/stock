"""Run with the dev requirements and Chrome, Edge or Playwright Chromium."""

import os
import shutil
import tempfile
import threading
import unittest
from pathlib import Path
from unittest.mock import patch

from playwright.sync_api import expect, sync_playwright
from werkzeug.serving import make_server

from app import app


class BrowserFlow(unittest.TestCase):
    def test_desktop_and_mobile(self):
        with (
            tempfile.TemporaryDirectory() as tmp,
            patch.dict(
                os.environ,
                {
                    "DATABASE_URL": "",
                    "GEMINI_API_KEY": "",
                    "VERCEL": "",
                    "FINCOACH_SQLITE": str(Path(tmp) / "ui.sqlite"),
                },
            ),
            sync_playwright() as pw,
        ):
            server = make_server("127.0.0.1", 0, app, threaded=True)
            thread = threading.Thread(target=server.serve_forever, daemon=True)
            thread.start()
            self.addCleanup(server.server_close)
            self.addCleanup(server.shutdown)
            local = next(
                (
                    str(p)
                    for p in (
                        Path("C:/Program Files/Google/Chrome/Application/chrome.exe"),
                        Path(
                            "C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe"
                        ),
                    )
                    if p.exists()
                ),
                None,
            )
            browser = pw.chromium.launch(
                executable_path=os.getenv("BROWSER_BIN")
                or local
                or shutil.which("chromium")
            )
            for width in (1440, 390):
                context = browser.new_context(viewport={"width": width, "height": 850})
                page = context.new_page()
                errors = []
                page.on("pageerror", lambda err, sink=errors: sink.append(str(err)))
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                expect(page.locator("#mode")).to_have_text("展示模式")
                page.get_by_role("link", name="開始學習 →").click()
                page.locator('a[href="#courses/compound"]').click()
                page.get_by_text("進入 AI 互動教室 →").click()
                page.get_by_label("你的想法").fill("每年都一樣")
                page.get_by_role("button", name="送出", exact=True).click()
                expect(page.locator(".bubble").last).to_contain_text("第二年開始")
                page.get_by_role("button", name="請使用圖表說明").click()
                expect(page.locator(".room [data-widget]")).to_be_visible()
                page.locator('nav a[href="#library"]').click()
                expect(
                    page.get_by_role("heading", name="教材知識庫", exact=True)
                ).to_be_visible()
                page.locator("#upload").set_input_files(
                    {
                        "name": "note.txt",
                        "mimeType": "text/plain",
                        "buffer": "實際教材：利息再投入。".encode(),
                    }
                )
                expect(page.locator("main")).to_contain_text("已解析")
                page.get_by_role("button", name="帶入教室").click()
                page.get_by_label("你的想法").fill("教材中的利息再投入")
                page.get_by_role("button", name="送出", exact=True).click()
                expect(page.locator(".bubble").last).to_contain_text("第 1 段")
                page.locator('nav a[href="#lab"]').click()
                expect(
                    page.get_by_role("heading", name="互動實驗室", exact=True)
                ).to_be_visible()
                page.get_by_label("本金（元）").fill("20000")
                expect(page.locator(".metric")).to_contain_text("32,577.89")
                page.locator('nav a[href="#courses"]').click()
                page.locator('a[href="#courses/stock"]').click()
                page.get_by_text("開始單元測驗").click()
                for answer in (
                    "虧 100 元",
                    "取得公司部分所有權",
                    "以投入成本為分母的報酬率",
                ):
                    page.get_by_label(answer, exact=True).check()
                page.get_by_role("button", name="交卷").click()
                expect(page.locator("main")).to_contain_text("3 / 3 題正確")
                page.locator('nav a[href="#history"]').click()
                page.reload()
                expect(page.locator("main")).to_contain_text("3 / 3 題正確")
                page.get_by_text("依紀錄產生回饋").click()
                expect(page.locator("main")).to_contain_text("答對 3/3")
                for key in (
                    "home",
                    "courses",
                    "room",
                    "library",
                    "lab",
                    "history",
                    "about",
                ):
                    page.locator(f'nav a[href="#{key}"]').click()
                    self.assertTrue(
                        page.evaluate(
                            "document.documentElement.scrollWidth <= window.innerWidth"
                        ),
                        key,
                    )
                expect(page.locator("main")).to_contain_text("Skill 執行紀錄")
                expect(
                    page.get_by_role("heading", name="開發與維運 Skills")
                ).to_be_visible()
                expect(page.get_by_text("Accessibility Engineering")).to_be_visible()
                expect(
                    page.get_by_role("heading", name="unslop", exact=True)
                ).to_be_visible()
                expect(
                    page.get_by_role("link", name="閱讀無障礙聲明與檢查方式")
                ).to_be_visible()
                self.assertFalse(errors, errors)
                context.close()
            browser.close()
