"""Flask API regressions; all Azure calls are replaced by local demo services."""
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from modules.azure import ServiceError
from modules.demo import Demo, classify
from modules.languages import SUPPORTED_LANGUAGES, localize_error


class ApiLanguageTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.dotenv = patch("app.load_dotenv")
        self.dotenv.start()
        self.addCleanup(self.dotenv.stop)

    def client(self, mode="demo"):
        services = Demo()
        app = create_app({"TESTING": True, "MODE": mode, "SECRET_KEY": "s" * 32,
                          "ADMIN_TOKEN": "a" * 32, "DB_PATH": str(self.folder / (mode + ".sqlite3"))},
                         services=services, classifier=classify)
        return app, app.test_client(), services

    def test_language_list_and_explicit_selection_match_in_both_modes(self):
        for mode in ("demo", "azure"):
            app, client, services = self.client(mode)
            self.assertEqual(client.get("/api/languages").json,
                             {"languages": list(SUPPORTED_LANGUAGES), "auto_detect": True})
            for language in SUPPORTED_LANGUAGES:
                with self.subTest(mode=mode, language=language):
                    response = client.post("/api/chat", json={"question": "계좌 개설", "language": language})
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json["language"], language)
                    self.assertEqual(response.json["status"], "answered")

    def test_invalid_selected_language_still_returns_400_before_services(self):
        app, client, services = self.client()
        for language in ("", "ja", "fr", "zh-CN", [], {}):
            with self.subTest(language=language):
                with patch.object(services, "translate") as translate:
                    response = client.post("/api/chat", json={"question": "계좌 개설", "language": language})
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json["error"]["code"], "invalid_language")
                translate.assert_not_called()

    def test_omitted_and_null_language_still_auto_detect(self):
        app, client, services = self.client()
        for body in ({"question": "开户需要什么？"}, {"question": "开户需要什么？", "language": None}):
            self.assertEqual(client.post("/api/chat", json=body).json["language"], "zh-Hans")

    def test_localized_validation_and_upstream_errors_keep_response_contract(self):
        app, client, services = self.client()
        for language in SUPPORTED_LANGUAGES:
            with self.subTest(language=language):
                invalid = client.post("/api/chat", json={"question": "", "language": language})
                self.assertEqual(invalid.status_code, 400)
                self.assertEqual(invalid.json, {"error": {"code": "invalid_question",
                                 "message": localize_error("질문은 1~1000자로 입력해 주세요.", language)}})
                with patch.object(services, "search", side_effect=ServiceError("search", 429)):
                    unavailable = client.post("/api/chat", json={"question": "계좌 개설", "language": language})
                self.assertEqual(unavailable.status_code, 503)
                self.assertEqual(unavailable.json["error"]["code"], "upstream_unavailable")
                self.assertIn("request_id", unavailable.json)

    def test_oversized_json_error_does_not_reparse_body_recursively(self):
        app, client, services = self.client()
        response = client.post("/api/chat", data=json.dumps({"question": "x" * 20000}),
                               content_type="application/json")
        self.assertEqual(response.status_code, 413)
        self.assertEqual(response.json["error"]["code"], "http_error")

    def test_content_language_policy_is_preserved(self):
        app, client, services = self.client()
        path = self.folder / "content.json"
        path.write_text(json.dumps({"arrival-guide": {"ko": [{"text": "한국어 시험"}],
                                                     "fr": [{"text": "Synthetic French"}]}}), encoding="utf-8")
        app.config["CONTENT_PATH"] = str(path)
        self.assertEqual(client.get("/api/content/arrival-guide").json["language"], "ko")
        self.assertEqual(client.get("/api/content/arrival-guide?language=fr").status_code, 200)
        self.assertEqual(client.get("/api/content/arrival-guide?language=ru").status_code, 404)


if __name__ == "__main__":
    unittest.main()
