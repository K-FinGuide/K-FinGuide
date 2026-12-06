"""Offline backend contracts. No Flask server, .env loading, or Azure requests."""
import ast
import os
from pathlib import Path
import re
import unittest
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from modules.azure import Azure, ServiceError
from modules.demo import Demo, classify
from modules.languages import SUPPORTED_LANGUAGES, localize_error
from modules.pipeline import MESSAGES, Pipeline, search_document
from modules.prompts import LANGUAGE_NAMES


ROOT = Path(__file__).resolve().parents[1]
LANGUAGES = ("ko", "en", "zh-Hans", "vi", "ru")
ACCOUNT_QUESTIONS = {
    "ko": "계좌 개설 준비물은?",
    "en": "What do I need for account opening?",
    "zh-Hans": "开户需要什么？",
    "vi": "Tôi cần giấy tờ gì để mở tài khoản?",
    "ru": "Какие документы нужны, чтобы открыть счёт?",
}


class SearchMappingTests(unittest.TestCase):
    def setUp(self):
        with patch.dict(os.environ, {"SEARCH_ENDPOINT": "https://search.invalid",
                                     "SEARCH_INDEX": "test-index", "SEARCH_KEY": "test"}, clear=True):
            self.azure = Azure(required=("AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_INDEX", "AZURE_SEARCH_KEY"))
        self.row = {"id": "chunk-1", "source_id": "source-document-1", "title": "Synthetic source",
                    "source_url": "https://example.invalid/source", "collected_at": "2026-11-28",
                    "category": "account", "bank": None, "content": "Synthetic account evidence."}

    def test_selects_real_fields_and_maps_without_changing_chunk_id(self):
        with patch("modules.azure.request_json", return_value={"value": [self.row]}) as send:
            documents = self.azure.search("account opening", None)
        selected = set(send.call_args.args[3]["select"].split(","))
        self.assertTrue({"source_id", "source_url"} <= selected)
        self.assertTrue({"document_id", "url"}.isdisjoint(selected))
        self.assertEqual(documents[0]["id"], "chunk-1")
        self.assertEqual(documents[0]["document_id"], "source-document-1")
        self.assertEqual(documents[0]["url"], self.row["source_url"])
        self.assertNotIn("document_id", self.row)
        self.assertIsNotNone(search_document(documents[0]))

    def test_pipeline_keeps_existing_source_response_and_citations(self):
        azure = self.azure

        class Services(Demo):
            def search(self, question, labels):
                return azure.search(question, labels)

            def generate(self, question, language, documents):
                return {"status": "answered", "claims": [
                    {"text": "Synthetic account evidence.", "source_ids": [documents[0]["id"]]}]}

            def grounded(self, claims, documents, language):
                return True

        with patch("modules.azure.request_json", return_value={"value": [self.row]}):
            answer = Pipeline(Services(), classify).answer("account opening", "en", "A")
        self.assertEqual(answer["status"], "answered")
        self.assertEqual(answer["claims"][0]["source_ids"], ["chunk-1"])
        source = answer["sources"][0]
        self.assertEqual(set(source), {"id", "document_id", "title", "url", "collected_at", "category", "bank"})
        self.assertEqual(source["document_id"], "source-document-1")
        self.assertEqual(source["url"], self.row["source_url"])

    def test_missing_or_invalid_metadata_is_still_rejected(self):
        for overrides in ({"source_url": None}, {"source_url": "http://example.invalid/source"},
                          {"collected_at": "invalid-date"}, {"source_id": ""}):
            with self.subTest(overrides=overrides):
                with patch("modules.azure.request_json", return_value={"value": [{**self.row, **overrides}]}):
                    document = self.azure.search("account opening", None)[0]
                self.assertIsNone(search_document(document))

    def test_malformed_search_envelope_raises_service_error(self):
        with patch("modules.azure.request_json", return_value={"value": {}}):
            with self.assertRaises(ServiceError):
                self.azure.search("account opening", None)

    def test_translator_receives_the_same_five_language_codes(self):
        with patch.dict(os.environ, {"AZURE_TRANSLATOR_KEY": "test"}, clear=True):
            client = Azure(required=("AZURE_TRANSLATOR_KEY",))
            for language in LANGUAGES:
                with self.subTest(language=language):
                    response = [{"translations": [{"text": "Synthetic translation"}]}]
                    with patch("modules.azure.request_json", return_value=response) as send:
                        client.translate(["합성 문장"], language, "ko")
                    query = parse_qs(urlsplit(send.call_args.args[1]).query)
                    self.assertEqual(query["to"], [language])
                    self.assertEqual(query["from"], ["ko"])


class LanguagePipelineTests(unittest.TestCase):
    def test_official_codes_match_prompt_and_all_fixed_notices(self):
        self.assertEqual(SUPPORTED_LANGUAGES, LANGUAGES)
        self.assertEqual(tuple(MESSAGES), LANGUAGES)
        self.assertEqual(tuple(LANGUAGE_NAMES), LANGUAGES)
        self.assertTrue(all(len(messages) == 4 and all(messages) for messages in MESSAGES.values()))

    def test_all_five_demo_languages_answer_and_create_cards_in_both_versions(self):
        for version in ("A", "B"):
            for language, question in ACCOUNT_QUESTIONS.items():
                with self.subTest(version=version, language=language):
                    services = Demo()
                    answer = Pipeline(services, classify).answer(question, None, version)
                    self.assertEqual((answer["status"], answer["language"]), ("answered", language))
                    self.assertEqual(answer["sources"][0]["id"], "account")
                    self.assertEqual(answer["claims"][0]["source_ids"], ["account"])
                    self.assertEqual(answer["disclaimer"], MESSAGES[language][3])
                    card = services.card([{**answer, "question": question}], language)
                    self.assertIn("ko", card)
                    self.assertIn(language, card)
                    if language != "ko":
                        self.assertNotEqual(card[language]["purpose"], card["ko"]["purpose"])

    def test_vietnamese_and_russian_other_banking_categories(self):
        cases = (("vi", "Tôi muốn gửi tiết kiệm", "savings"),
                 ("vi", "Tôi muốn chuyển tiền quốc tế", "remittance"),
                 ("ru", "Как открыть вклад?", "savings"),
                 ("ru", "Как сделать международный перевод?", "remittance"))
        for version in ("A", "B"):
            for language, question, category in cases:
                with self.subTest(version=version, language=language, category=category):
                    answer = Pipeline(Demo(), classify).answer(question, None, version)
                    self.assertEqual((answer["status"], answer["language"]), ("answered", language))
                    self.assertEqual({source["category"] for source in answer["sources"]}, {category})

    def test_all_five_languages_have_each_fallback_without_extra_translation(self):
        for language in LANGUAGES:
            for status, confidence, version, index in (("no_evidence", 0.95, "A", 0),
                                                       ("out_of_scope", 0.95, "B", 1),
                                                       ("needs_clarification", 0.35, "B", 2)):
                with self.subTest(language=language, status=status):
                    services = Demo()
                    classifier = lambda text: [{"label": "other", "confidence": confidence, "keywords": []}]
                    with patch.object(services, "search", return_value=[]):
                        with patch.object(services, "translate", wraps=services.translate) as translate:
                            answer = Pipeline(services, classifier).answer("hello", language, version)
                    self.assertEqual(answer["status"], status)
                    self.assertEqual(answer["answer"], MESSAGES[language][index])
                    self.assertEqual(answer["disclaimer"], MESSAGES[language][3])
                    self.assertEqual(translate.call_count, 1)

    def test_unsupported_auto_detection_keeps_existing_translation_fallback(self):
        services = Demo()

        def translate(texts, target, source=None):
            if target == "ko":
                return [("알 수 없는 질문", "fr")]
            self.assertEqual((target, source), ("fr", "en"))
            return [("Synthetic French notice", "en") for text in texts]

        with patch.object(services, "translate", side_effect=translate):
            with patch.object(services, "search", return_value=[]):
                answer = Pipeline(services, classify).answer("Synthetic French input", None, "A")
        self.assertEqual((answer["language"], answer["answer"]), ("fr", "Synthetic French notice"))


class BackendConfigurationTests(unittest.TestCase):
    def test_example_covers_runtime_backend_and_safety_settings(self):
        names = set()
        for path in [ROOT / "app.py", *(ROOT / "modules").glob("*.py")]:
            for node in ast.walk(ast.parse(path.read_text(encoding="utf-8-sig"))):
                if isinstance(node, ast.Constant) and isinstance(node.value, str):
                    if re.fullmatch(r"(?:KFG_|AZURE_CONTENT_SAFETY_)[A-Z0-9_]+", node.value):
                        names.add(node.value)
        example = (ROOT / ".env.example").read_text(encoding="utf-8-sig")
        configured = set(re.findall(r"^([A-Z][A-Z0-9_]*)=", example, re.M))
        self.assertTrue(names <= configured, names - configured)

    def test_requirements_cover_direct_imports_and_documented_server(self):
        lines = (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines()
        packages = {re.split(r"[<>=!~\[]", line.strip())[0].lower()
                    for line in lines if line.strip() and not line.lstrip().startswith("#")}
        self.assertTrue({"flask", "python-dotenv", "werkzeug", "click", "pypdf", "waitress"} <= packages)
        self.assertTrue({"os", "sqlite3", "json", "urllib", "modules", "unittest"}.isdisjoint(packages))

    def test_all_existing_api_error_texts_have_four_translations(self):
        tree = ast.parse((ROOT / "app.py").read_text(encoding="utf-8-sig"))
        messages = {node.args[1].value for node in ast.walk(tree)
                    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)
                    and node.func.id == "error" and len(node.args) > 1
                    and isinstance(node.args[1], ast.Constant)}
        self.assertGreater(len(messages), 10)
        for message in messages:
            for language in LANGUAGES:
                with self.subTest(message=message, language=language):
                    translated = localize_error(message, language)
                    self.assertTrue(translated)
                    if language == "ko":
                        self.assertEqual(translated, message)
                    else:
                        self.assertNotEqual(translated, message)

    def test_missing_or_invalid_error_language_preserves_korean_fallback(self):
        message = "질문은 1~1000자로 입력해 주세요."
        for language in (None, "", "fr", "ja", "zh-CN", [], {}):
            with self.subTest(language=language):
                self.assertEqual(localize_error(message, language), message)


if __name__ == "__main__":
    unittest.main()
