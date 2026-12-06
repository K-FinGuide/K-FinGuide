import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from app import create_app
from modules.azure import Azure, ServiceError
from modules.demo import Demo, classify
from modules.masking import MASK_TOKEN, mask


class TracedDemo(Demo):
    def __init__(self):
        self.calls = []
        self.grounding_result = True

    def translate(self, texts, target, source=None):
        self.calls.append(("translate", texts))
        return super().translate(texts, target, source)

    def search(self, question, labels):
        self.calls.append(("search", labels))
        return super().search(question, labels)

    def generate(self, question, language, documents):
        self.calls.append(("generate", question))
        return super().generate(question, language, documents)

    def grounded(self, claims, documents, language):
        self.calls.append(("grounded", language))
        return self.grounding_result and super().grounded(claims, documents, language)


class BackendTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.services = TracedDemo()
        self.app = create_app({"TESTING": True, "MODE": "demo", "ADMIN_TOKEN": "test-token",
                               "DB_PATH": str(self.folder / "test.sqlite3")},
                              services=self.services, classifier=classify)
        self.client = self.app.test_client()
        self.admin = {"Authorization": "Bearer test-token"}

    def ask(self, text, **kwargs):
        return self.client.post("/api/chat", json={"question": text, **kwargs})

    def test_tc01_chinese_answer_has_source_metadata(self):
        data = self.ask("开户需要什么？").json
        self.assertEqual(data["language"], "zh-Hans")
        self.assertIn("开户", data["answer"])
        self.assertIn("collected_at", data["sources"][0])
        self.assertTrue(data["sources"][0]["url"].startswith("https://"))

    def test_tc02_local_language_consistency(self):
        questions = ("계좌 개설 준비물은?", "What do I need for account opening?", "开户需要什么？")
        answers = [self.ask(question).json for question in questions]
        self.assertEqual([answer["status"] for answer in answers], ["answered"] * 3)
        self.assertEqual([answer["claims"][0]["source_ids"] for answer in answers], [["account"]] * 3)
        self.assertTrue(all("A" in answer["answer"] for answer in answers))

    def test_tc03_masks_before_all_external_calls_and_storage(self):
        sample = "M12345678"
        data = self.ask(f"My passport number is {sample}. How do I open an account?").json
        self.assertEqual(data["status"], "answered")
        self.assertRegex(self.services.calls[0][1][0], MASK_TOKEN)
        self.assertNotIn(sample, repr(self.services.calls))
        self.assertNotIn(sample, repr(self.client.get("/api/history").json))
        for value in ("외국인등록번호 900101-5123456", "계좌번호 123-456-789012",
                      "전화번호 010-1234-5678", "password is testPass!"):
            with self.subTest(value=value):
                self.assertRegex(mask(value), MASK_TOKEN)
                self.assertNotEqual(mask(value), value)

    def test_tc04_version_b_blocks_before_search(self):
        self.assertEqual(self.ask("비자 연장 방법", version="B").json["status"], "out_of_scope")
        self.assertEqual([stage for stage, _ in self.services.calls], ["translate"])
        self.assertEqual(self.ask("안녕하세요", version="B").json["status"], "needs_clarification")

    def test_compound_and_comparison_modes(self):
        question = "계좌 개설과 해외 송금은 어떻게 하나요?"
        baseline = self.ask(question, version="A").json
        self.assertIn(("search", None), self.services.calls)
        self.assertEqual(baseline["classification"], [])
        self.services.calls.clear()
        enhanced = self.ask(question, version="B").json
        self.assertEqual(set(item["category"] for item in enhanced["sources"]), {"account", "remittance"})
        self.assertIn(("search", ["account"]), self.services.calls)
        self.assertIn(("search", ["remittance"]), self.services.calls)

    def test_no_evidence_and_grounding_rejection(self):
        self.assertEqual(self.ask("날씨는 어때요?").json["status"], "no_evidence")
        self.assertTrue(all(stage != "generate" for stage, _ in self.services.calls))
        self.services.grounding_result = False
        data = self.ask("계좌 개설은 어떻게 하나요?").json
        self.assertEqual((data["status"], data["sources"], data["claims"]), ("no_evidence", [], []))

    def test_upstream_error_does_not_save_failed_turn_or_raw_detail(self):
        with patch.object(self.services, "search", side_effect=ServiceError("search", 429)):
            response = self.ask("계좌 개설")
        self.assertEqual(response.status_code, 503)
        self.assertEqual(self.client.get("/api/history").json["turns"], [])
        logs = self.client.get("/api/admin/logs", headers=self.admin).json["logs"]
        self.assertEqual((logs[0]["stage"], logs[0]["upstream_status"]), ("search", 429))

    def test_admin_report_and_session_isolation(self):
        answer_id = self.ask("계좌 개설").json["id"]
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/api/history").json["turns"], [])
        payload = {"answer_id": answer_id, "detail": "오류가 있습니다. 전화번호 010-1234-5678"}
        self.assertEqual(anonymous.post("/api/reports", json=payload).status_code, 404)
        report = self.client.post("/api/reports", json=payload)
        self.assertEqual(report.status_code, 201)
        self.assertEqual(anonymous.get("/api/admin/reports").status_code, 401)
        updated = self.client.patch("/api/admin/reports/" + report.json["id"],
                                    headers=self.admin, json={"status": "resolved"})
        self.assertEqual(updated.json["status"], "resolved")
        rows = self.client.get("/api/admin/reports", headers=self.admin).json["reports"]
        self.assertNotIn("010-1234-5678", repr(rows))

    def test_bilingual_card_and_invalid_input(self):
        self.assertEqual(self.client.post("/api/summary-card").status_code, 409)
        self.assertEqual(self.ask(" ").status_code, 400)
        self.assertEqual(self.ask("x" * 1001).status_code, 400)
        self.ask("What do I need for account opening?")
        result = self.client.post("/api/summary-card").json
        self.assertIn("ko", result)
        self.assertIn("en", result)
        self.assertIn("계좌", result["ko"]["questions"][0])

    def test_index_manifest_dry_run_checks_metadata_and_chunks(self):
        (self.folder / "sample.txt").write_text("합성 시험 문서 " * 300, encoding="utf-8")
        manifest = self.folder / "manifest.json"
        manifest.write_text('[{"file":"sample.txt","document_id":"sample","title":"Fixture",'
                            '"url":"https://example.invalid/test","category":"account",'
                            '"collected_at":"2026-11-28"}]', encoding="utf-8")
        result = self.app.test_cli_runner().invoke(
            args=["publish-index", str(manifest), "--new-index", "test-index", "--dry-run"])
        self.assertEqual(result.exit_code, 0, result.output)
        self.assertIn("3 chunks", result.output)


class AzureContractTests(unittest.TestCase):
    def test_rest_payload_and_grounding_checks_cited_sources_only(self):
        config = dict.fromkeys(Azure.required, "test")
        config.update(AZURE_SEARCH_ENDPOINT="https://search.example.invalid",
                      AZURE_SEARCH_INDEX="test-index", AZURE_CONTENT_SAFETY_ENDPOINT="https://safety.example.invalid")
        with patch.dict(os.environ, config):
            azure = Azure()
        with patch("modules.azure.request_json", return_value={"value": []}) as send:
            azure.search("은행 계좌 OR *", ["account"])
            args = send.call_args.args
            self.assertEqual(args[3]["search"], "은행 계좌")
            self.assertEqual(args[3]["filter"], "search.in(category, 'account', ',')")
        with patch.object(azure, "translate", return_value=[("Evidence A", "ko"), ("Evidence B", "ko")]):
            with patch("modules.azure.request_json", return_value={"ungroundedDetected": False}) as send:
                passed = azure.grounded([{"text": "Claim", "source_ids": ["a"]}],
                                        [{"id": "a", "content": "가"}, {"id": "b", "content": "나"}], "en")
                self.assertTrue(passed)
                self.assertEqual(send.call_args.args[3]["groundingSources"], ["Evidence A"])


if __name__ == "__main__":
    unittest.main()
