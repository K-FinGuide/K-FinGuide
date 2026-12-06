"""Behavior at the public API boundary, including durable session/report data."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from app import create_app
from modules.azure import Azure, ServiceError
from modules.demo import Demo, classify
from modules.languages import SUPPORTED_LANGUAGES, localize_error
from modules.pipeline import MESSAGES


class ApiContractTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        dotenv = patch("app.load_dotenv", return_value=False)
        dotenv.start()
        self.addCleanup(dotenv.stop)
        self.config = {"TESTING": True, "MODE": "demo", "SERVICE_VERSION": "A",
                       "SECRET_KEY": "s" * 32, "ADMIN_TOKEN": "a" * 32,
                       "DB_PATH": str(self.folder / "api.sqlite3"), "CONTENT_PATH": None}
        self.services = Demo()
        self.app = create_app(self.config, services=self.services, classifier=classify)
        self.client = self.app.test_client()
        self.admin = {"Authorization": "Bearer " + "a" * 32}

    def ask(self, **overrides):
        return self.client.post("/api/chat", json={"question": "계좌 개설", **overrides})

    def test_server_version_default_and_request_override(self):
        self.app.config["SERVICE_VERSION"] = "B"
        self.assertEqual(self.ask().json["version"], "B")
        self.assertTrue(self.ask().json["classification"])
        self.assertEqual(self.ask(version="A").json["classification"], [])
        for value in (None, "", "C", [], {}, 1, True):
            with self.subTest(value=value):
                response = self.ask(version=value)
                self.assertEqual(response.status_code, 400)
                self.assertEqual(response.json["error"]["code"], "invalid_version")

    def test_azure_without_classifier_supports_a_and_rejects_b(self):
        app = create_app({**self.config, "MODE": "azure"}, services=self.services)
        client = app.test_client()
        self.assertFalse(client.get("/health").json["version_b_available"])
        self.assertEqual(client.post("/api/chat", json={"question": "계좌 개설", "version": "A"}).status_code, 200)
        rejected = client.post("/api/chat", json={"question": "계좌 개설", "version": "B"})
        self.assertEqual((rejected.status_code, rejected.json["error"]["code"]), (503, "classifier_unavailable"))

    def test_azure_pipeline_with_simulated_rest_responses(self):
        config = dict.fromkeys(Azure.required, "test")
        config.update(AZURE_SEARCH_ENDPOINT="https://search.invalid", AZURE_SEARCH_INDEX="test-index",
                      AZURE_OPENAI_ENDPOINT="https://openai.invalid", AZURE_CONTENT_SAFETY_ENDPOINT="https://safety.invalid")

        def cloud(service, url, headers, data=None, method=None):
            if service == "translator":
                return [{"translations": [{"text": "계좌 개설"}], "detectedLanguage": {"language": "en"}}
                        for item in data]
            if service == "search":
                self.assertIn("source_id", data["select"])
                return {"value": [{"id": "chunk-1", "source_id": "doc-1", "title": "Synthetic source",
                                    "source_url": "https://example.invalid/source", "collected_at": "2026-11-28",
                                    "category": "account", "content": "Synthetic account evidence", "bank": None}]}
            if service == "openai":
                answer = {"status": "answered", "claims": [{"text": "Synthetic answer", "source_ids": ["chunk-1"]}]}
                return {"choices": [{"finish_reason": "stop", "message": {"content": json.dumps(answer)}}]}
            if service == "content_safety":
                return {"ungroundedDetected": False}
            raise AssertionError("Unexpected upstream service")

        with patch.dict(os.environ, config, clear=True):
            app = create_app({**self.config, "MODE": "azure"}, classifier=classify)
            client = app.test_client()
            with patch("modules.azure.request_json", side_effect=cloud) as request:
                for version in ("A", "B"):
                    for language in SUPPORTED_LANGUAGES:
                        response = client.post("/api/chat", base_url="https://localhost", json={
                            "question": "account opening", "language": language, "version": version})
                        self.assertEqual((response.status_code, response.json["status"]), (200, "answered"))
                        self.assertEqual(response.json["language"], language)
                        source = response.json["sources"][0]
                        self.assertEqual((source["id"], source["document_id"]), ("chunk-1", "doc-1"))
                        self.assertEqual(source["url"], "https://example.invalid/source")
                        self.assertTrue({"source_id", "source_url", "content"}.isdisjoint(source))
            self.assertEqual({call.args[0] for call in request.call_args_list}, {"translator", "search", "openai", "content_safety"})
            self.assertEqual(len(client.get("/api/history", base_url="https://localhost").json["turns"]), 10)

    def test_chat_invalid_json_question_and_private_only_input(self):
        for raw in ("{", "[]", "null", "42", '"text"'):
            with self.subTest(raw=raw):
                response = self.client.post("/api/chat", data=raw, content_type="application/json")
                self.assertEqual((response.status_code, response.json["error"]["code"]), (400, "invalid_json"))
        for value in (None, 123, [], {}, "", " " * 5, "x" * 1001, "M12345678"):
            with self.subTest(value=value):
                with patch.object(self.services, "translate") as translate:
                    response = self.ask(question=value)
                self.assertEqual((response.status_code, response.json["error"]["code"]), (400, "invalid_question"))
                translate.assert_not_called()

    def test_all_language_status_notices_reach_the_http_response(self):
        cases = (("unknown", "A", "no_evidence", 0), ("비자 연장", "B", "out_of_scope", 1),
                 ("안녕하세요", "B", "needs_clarification", 2))
        for language in SUPPORTED_LANGUAGES:
            for question, version, status, index in cases:
                with self.subTest(language=language, status=status):
                    response = self.ask(question=question, version=version, language=language)
                    self.assertEqual(response.status_code, 200)
                    self.assertEqual(response.json["status"], status)
                    self.assertEqual(response.json["answer"], MESSAGES[language][index])
                    self.assertEqual(response.json["disclaimer"], MESSAGES[language][3])
                    self.assertEqual((response.json["claims"], response.json["sources"]), ([], []))

    def test_history_is_limited_ordered_and_persists_after_app_restart(self):
        ids = [self.ask().json["id"] for _ in range(53)]
        history = self.client.get("/api/history").json["turns"]
        self.assertEqual([turn["id"] for turn in history], ids[-50:])
        self.assertTrue(all("created_at" in turn and "question" in turn for turn in history))
        self.assertEqual(self.app.test_client().get("/api/history").json, {"turns": []})
        cookie = self.client.get_cookie("session")
        restored_app = create_app(self.config, services=Demo(), classifier=classify)
        restored = restored_app.test_client()
        restored.set_cookie("session", cookie.value)
        self.assertEqual(restored.get("/api/history").json, {"turns": history})

    def test_card_uses_answered_turns_only_within_the_last_five(self):
        self.ask(language="ru")
        for _ in range(4):
            self.ask(question="unknown", language="en")
        with patch.object(self.services, "card", wraps=self.services.card) as card:
            response = self.client.post("/api/summary-card")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json["language"], "ru")
        self.assertEqual(len(card.call_args.args[0]), 1)
        self.ask(question="unknown")
        self.assertEqual(self.client.post("/api/summary-card").status_code, 409)

    def test_demo_card_questions_follow_selected_language(self):
        self.ask(question="계좌 개설", language="ru")
        card = self.client.post("/api/summary-card").json
        self.assertEqual(card["ko"]["questions"], ["계좌 개설"])
        self.assertEqual(card["ru"]["questions"], ["открытие счёта"])

    def test_card_upstream_failure_is_localized_without_a_fake_request_id(self):
        self.ask()
        with patch.object(self.services, "card", side_effect=ServiceError("openai", 429)):
            response = self.client.post("/api/summary-card", json={"language": "en"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(response.json["error"]["code"], "upstream_unavailable")
        self.assertNotIn("request_id", response.json)
        self.assertNotIn("openai", response.json["error"]["message"])

    def test_classifier_runtime_failure_returns_error_and_does_not_save_turn(self):
        failing = lambda text: (_ for _ in ()).throw(ValueError("private exception details"))
        app = create_app(self.config, services=self.services, classifier=failing)
        client = app.test_client()
        response = client.post("/api/chat", json={"question": "계좌 개설", "version": "B"})
        self.assertEqual(response.status_code, 503)
        self.assertEqual(client.get("/api/history").json["turns"], [])
        logs = client.get("/api/admin/logs", headers=self.admin).json["logs"]
        self.assertEqual(logs[0]["stage"], "classifier")
        self.assertNotIn("private exception", json.dumps(logs))

    def test_report_lifecycle_and_admin_authentication(self):
        answer_id = self.ask().json["id"]
        response = self.client.post("/api/reports", json={"answer_id": answer_id,
                                                        "detail": "시험 신고 M12345678"})
        self.assertEqual(response.status_code, 201)
        report_id = response.json["id"]
        for headers in ({}, {"Authorization": "Bearer wrong"}):
            self.assertEqual(self.client.get("/api/admin/reports", headers=headers).status_code, 401)
            self.assertEqual(self.client.get("/api/admin/logs", headers=headers).status_code, 401)
            self.assertEqual(self.client.patch("/api/admin/reports/" + report_id, json={"status": "resolved"}, headers=headers).status_code, 401)
        for status in ("reviewing", "resolved", "open"):
            result = self.client.patch("/api/admin/reports/" + report_id, json={"status": status}, headers=self.admin)
            self.assertEqual(result.json, {"id": report_id, "status": status})
        invalid = self.client.patch("/api/admin/reports/" + report_id, json={"status": "closed"}, headers=self.admin)
        self.assertEqual(invalid.status_code, 400)
        missing = self.client.patch("/api/admin/reports/missing", json={"status": "resolved"}, headers=self.admin)
        self.assertEqual(missing.status_code, 404)
        rows = self.client.get("/api/admin/reports", headers=self.admin).json["reports"]
        self.assertNotIn("M12345678", json.dumps(rows))
        self.assertEqual(rows[0]["response"]["id"], answer_id)
        self.assertIsNotNone(rows[0]["updated_at"])

    def test_report_invalid_body_and_empty_detail(self):
        for body in ({}, {"answer_id": "missing", "detail": " "},
                     {"answer_id": [], "detail": "text"}, {"answer_id": "missing", "detail": "x" * 1001}):
            self.assertEqual(self.client.post("/api/reports", json=body).status_code, 400)
        self.assertEqual(self.client.post("/api/reports", json={"answer_id": "missing", "detail": "text"}).status_code, 404)

    def test_content_success_missing_and_malformed_file(self):
        path = self.folder / "content.json"
        self.app.config["CONTENT_PATH"] = str(path)
        data = {kind: {language: [{"title": "Synthetic guide", "url": "https://example.invalid/source"}]
                      for language in SUPPORTED_LANGUAGES}
                for kind in ("arrival-guide", "account-use", "remittance-comparison")}
        path.write_text(json.dumps(data), encoding="utf-8")
        for kind, by_language in data.items():
            for language, items in by_language.items():
                response = self.client.get(f"/api/content/{kind}?language={language}")
                self.assertEqual(response.json, {"kind": kind, "language": language, "items": items})
        self.assertEqual(self.client.get("/api/content/unknown").status_code, 404)
        self.assertEqual(self.client.get("/api/content/arrival-guide?language=../../").status_code, 400)
        self.assertEqual(self.client.get("/api/content/arrival-guide?language=fr").status_code, 404)
        for malformed in ("broken JSON", "[]", '{"arrival-guide":null}'):
            path.write_text(malformed, encoding="utf-8")
            response = self.client.get("/api/content/arrival-guide?language=en")
            self.assertEqual((response.status_code, response.json["error"]["code"]), (503, "content_unavailable"))

    def test_http_error_contract_and_response_headers(self):
        for path, method, expected in (("/missing", "GET", 404), ("/api/chat", "GET", 405)):
            response = self.client.open(path, method=method)
            self.assertEqual((response.status_code, response.json["error"]["code"]), (expected, "http_error"))
            self.assertEqual(response.headers["Cache-Control"], "no-store")
            self.assertEqual(response.headers["X-Content-Type-Options"], "nosniff")


if __name__ == "__main__":
    unittest.main()
