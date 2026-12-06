"""Real loopback HTTP checks against Waitress; no external services or .env."""
from http.client import IncompleteRead
from http.cookiejar import CookieJar
import json
import os
from pathlib import Path
import tempfile
from threading import Thread
import unittest
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener

from waitress import create_server, wasyncore

from app import create_app
from modules.azure import request_json
from modules.demo import Demo, classify
from modules.languages import SUPPORTED_LANGUAGES
from tests import system_environment


class LocalHttpTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        env = patch.dict(os.environ, system_environment(), clear=True)
        env.start()
        self.addCleanup(env.stop)
        content = self.folder / "content.json"
        content.write_text(json.dumps({"arrival-guide": {"en": [{"title": "Synthetic guide"}]}}), encoding="utf-8")
        self.services = Demo()
        app = create_app({"TESTING": True, "MODE": "demo", "SERVICE_VERSION": "A",
                          "SECRET_KEY": "s" * 32, "ADMIN_TOKEN": "a" * 32,
                          "DB_PATH": str(self.folder / "http.sqlite3"), "CONTENT_PATH": str(content)},
                         services=self.services, classifier=classify, load_env=False)
        self.socket_map = {}
        self.server = create_server(app, host="127.0.0.1", port=0, threads=2,
                                    asyncore_loop_timeout=0.05, map=self.socket_map)
        self.thread = Thread(target=self.server.run, name="kfg-http-test", daemon=True)
        self.addCleanup(self.stop_server)
        self.thread.start()
        self.base = "http://127.0.0.1:" + str(self.server.effective_port)
        self.opener = self.new_client()
        self.admin = {"Authorization": "Bearer " + "a" * 32}

    def stop_server(self):
        self.server.task_dispatcher.shutdown()
        self.server.close()
        wasyncore.close_all(self.socket_map, ignore_all=True)
        self.thread.join(timeout=3)
        self.assertFalse(self.thread.is_alive(), "Local test server did not stop")

    def new_client(self):
        return build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def call(self, path, body=None, method=None, headers=None, opener=None):
        encoded = None if body is None else json.dumps(body, ensure_ascii=False).encode("utf-8")
        request = Request(self.base + path, data=encoded, method=method,
                          headers={"Content-Type": "application/json", **(headers or {})})
        try:
            response = (opener or self.opener).open(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            return response.status, json.load(response), response.headers

    def test_all_ten_routes_in_real_http_session(self):
        self.assertEqual(self.call("/health")[1]["mode"], "demo")
        self.assertEqual(self.call("/api/languages")[1]["languages"], list(SUPPORTED_LANGUAGES))
        ids = []
        for version in ("A", "B"):
            for language in SUPPORTED_LANGUAGES:
                status, answer, headers = self.call("/api/chat", {"question": "계좌 개설", "language": language, "version": version})
                self.assertEqual((status, answer["status"], answer["language"]), (200, "answered", language))
                self.assertEqual(answer["claims"][0]["source_ids"], [answer["sources"][0]["id"]])
                self.assertEqual(headers["Cache-Control"], "no-store")
                ids.append(answer["id"])
        self.assertEqual([turn["id"] for turn in self.call("/api/history")[1]["turns"]], ids)
        anonymous = self.new_client()
        self.assertEqual(self.call("/api/history", opener=anonymous)[1], {"turns": []})
        status, card, _ = self.call("/api/summary-card", {})
        self.assertEqual((status, card["language"]), (200, "ru"))
        self.assertEqual(len(card["ru"]["questions"]), 5)
        report_body = {"answer_id": ids[-1], "detail": "Synthetic report M12345678"}
        self.assertEqual(self.call("/api/reports", report_body, opener=anonymous)[0], 404)
        status, report, _ = self.call("/api/reports", report_body)
        self.assertEqual((status, report["status"]), (201, "open"))
        self.assertEqual(self.call("/api/admin/reports")[0], 401)
        status, updated, _ = self.call("/api/admin/reports/" + report["id"], {"status": "resolved"},
                                       method="PATCH", headers=self.admin)
        self.assertEqual((status, updated["status"]), (200, "resolved"))
        reports = self.call("/api/admin/reports", headers=self.admin)[1]["reports"]
        self.assertEqual(reports[0]["response"]["id"], ids[-1])
        self.assertNotIn("M12345678", json.dumps(reports))
        logs = self.call("/api/admin/logs", headers=self.admin)[1]["logs"]
        self.assertEqual({log["id"] for log in logs}, set(ids))
        self.assertEqual(self.call("/api/content/arrival-guide?language=en")[1]["items"], [{"title": "Synthetic guide"}])

    def test_truncated_upstream_returns_503_and_records_error_log(self):
        def search(question, labels):
            return request_json("search", "https://search.invalid", {})

        with patch.object(self.services, "search", side_effect=search):
            with patch("modules.azure.build_opener") as upstream:
                upstream.return_value.open.side_effect = IncompleteRead(b"partial", 100)
                status, error, _ = self.call("/api/chat", {"question": "계좌 개설", "language": "en"})
        self.assertEqual((status, error["error"]["code"]), (503, "upstream_unavailable"))
        self.assertIn("request_id", error)
        self.assertEqual(self.call("/api/history")[1], {"turns": []})
        logs = self.call("/api/admin/logs", headers=self.admin)[1]["logs"]
        self.assertEqual((logs[0]["id"], logs[0]["stage"], logs[0]["status"]),
                         (error["request_id"], "search", "error"))


if __name__ == "__main__":
    unittest.main()
