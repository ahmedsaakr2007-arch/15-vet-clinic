"""Smoke test of the PawsCare web app: the server starts, every API route answers and every page opens.

The API part needs only the standard library. The browser part skips itself when Playwright is missing:

    pip install playwright && playwright install chromium
    python tests/test_ui_smoke.py
"""

from __future__ import annotations

import json
import os
import socket
import subprocess
import sys
import tempfile
import time
import unittest
import urllib.error
import urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
PROJECT = os.path.dirname(HERE)
PAGES_P = ["p/home", "p/pets", "p/pet/1", "p/book", "p/appointments", "p/meds", "p/boarding", "p/adopt", "p/adopt/1", "p/applications", "p/invoices", "p/messages", "p/alerts"]
PAGES_V = ["v/today", "v/calendar", "v/patients", "v/pet/1", "v/pharmacy", "v/labs", "v/boarding", "v/billing", "v/messages", "v/alerts"]
PAGES_A = ["a/dashboard", "a/shelter", "a/applications", "a/fosters", "a/reports", "a/people", "a/services", "a/activity"]

try:
    from playwright.sync_api import sync_playwright  # type: ignore[import-not-found]
except ImportError:
    sync_playwright = None  # type: ignore[assignment]


def _free_port() -> int:
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        return sock.getsockname()[1]


class SmokeTest(unittest.TestCase):
    proc: subprocess.Popen
    port: int

    @classmethod
    def setUpClass(cls):
        cls.port = _free_port()
        env = dict(os.environ, PORT=str(cls.port), APP_DB=os.path.join(tempfile.mkdtemp(), "t.db"), NO_BROWSER="1")
        cls.proc = subprocess.Popen([sys.executable, "app.py"], cwd=PROJECT, env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(120):
            with socket.socket() as sock:
                if sock.connect_ex(("127.0.0.1", cls.port)) == 0:
                    return
            time.sleep(0.5)
        raise RuntimeError("server did not start")

    @classmethod
    def tearDownClass(cls):
        cls.proc.terminate()

    def get(self, path: str) -> bytes:
        with urllib.request.urlopen(f"http://127.0.0.1:{self.port}{path}", timeout=30) as resp:
            return resp.read()

    def test_index_and_assets(self):
        self.assertIn(b"<div", self.get("/"))
        for asset in ("/theme.css", "/app-core.js", "/app-owner.js", "/app-clinic.js", "/app-shelter.js", "/app-boot.js", "/kit.js", "/i18n-data.js"):
            self.assertTrue(self.get(asset))

    def test_demo_data_is_seeded_on_first_run(self):
        self.assertGreaterEqual(len(json.loads(self.get("/api/patients?u=4"))), 40)
        self.assertGreaterEqual(len(json.loads(self.get("/api/people?u=4"))), 15)
        self.assertGreaterEqual(len(json.loads(self.get("/api/adopt?u=6"))), 8)

    def test_api_routes_answer_json(self):
        for route in ("/api/who", "/api/lookups", "/api/owner/home?u=6", "/api/pets?u=6", "/api/pet?u=6&id=1", "/api/appointments?u=6", "/api/meds?u=6", "/api/invoices?u=6", "/api/boarding?u=6", "/api/adopt?u=6", "/api/adopt/pet?u=6&id=37",
                      "/api/applications?u=6", "/api/notifications?u=6", "/api/search?u=6&q=bis", "/api/thread?u=6", "/api/today?u=4", "/api/calendar?day=2030-01-07", "/api/patients?u=4", "/api/pharmacy?u=1", "/api/labs?u=1", "/api/inbox?u=4",
                      "/api/shelter?u=5", "/api/reports?u=5", "/api/people?u=5", "/api/activity?u=5", "/api/services"):
            self.assertIsNotNone(json.loads(self.get(route)), route)

    def test_pet_parents_cannot_open_clinic_or_admin_routes(self):
        for route in ("/api/today?u=6", "/api/patients?u=6", "/api/reports?u=6", "/api/reports?u=4", "/api/pharmacy?u=6", "/api/pet?u=6&id=2"):
            with self.assertRaises(urllib.error.HTTPError, msg=route) as ctx:
                self.get(route)
            self.assertIn(ctx.exception.code, (400, 403))

    def test_unknown_api_route_is_404(self):
        with self.assertRaises(urllib.error.HTTPError) as ctx:
            self.get("/api/nope")
        self.assertEqual(ctx.exception.code, 404)

    @unittest.skipIf(sync_playwright is None, "Playwright is not installed")
    def test_every_page_opens_without_errors(self):
        assert sync_playwright is not None
        with sync_playwright() as pw:
            exe = next((c for c in (os.environ.get("CHROME_PATH"), "/usr/bin/google-chrome") if c and os.path.exists(c)), None)
            try:
                browser = pw.chromium.launch(executable_path=exe, args=["--no-sandbox"])
            except Exception as exc:                       # no browser installed: skip, do not fail
                self.skipTest(f"no browser available: {exc}".splitlines()[0])
            errors: list[str] = []
            for uid, mode, pages in (("6", "p", PAGES_P), ("1", "v", PAGES_V), ("5", "a", PAGES_A)):
                ctx = browser.new_context()
                ctx.add_init_script(f"localStorage.setItem('pc_u','{uid}');localStorage.setItem('pc_mode','{mode}')")
                page = ctx.new_page()
                page.on("pageerror", lambda e: errors.append(str(e)))
                page.goto(f"http://127.0.0.1:{self.port}/#/{pages[0]}")
                for name in pages:
                    page.evaluate("h => { location.hash = h }", "#/" + name)
                    page.wait_for_timeout(600)
                    self.assertTrue(page.inner_text("body").strip(), name)
                ctx.close()
            self.assertEqual(errors, [])
            browser.close()


if __name__ == "__main__":
    unittest.main(verbosity=2)
