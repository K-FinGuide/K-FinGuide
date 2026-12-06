"""Contracts against the actual dev RAG metadata and imported team interfaces."""
import ast
import json
from pathlib import Path
import re
import unittest
from unittest.mock import patch

from modules.azure import Azure, FIELDS
from modules.pipeline import search_document
from modules import legacy_prompts, prompts


ROOT = Path(__file__).resolve().parents[1]


class DevIntegrationTests(unittest.TestCase):
    def test_search_select_matches_retrievable_dev_index_fields(self):
        schema = json.loads((ROOT / "rag/index.json").read_text(encoding="utf-8-sig"))
        available = {field["name"] for field in schema["fields"] if field.get("retrievable", True)}
        self.assertTrue(set(FIELDS.split(",")) <= available)

    def test_all_dev_documents_pass_backend_mapping_without_index_changes(self):
        rows = json.loads((ROOT / "rag/docs.json").read_text(encoding="utf-8-sig"))
        azure = Azure(required=())
        azure.config.update(AZURE_SEARCH_ENDPOINT="https://search.invalid", AZURE_SEARCH_KEY="test")
        azure.index_path = "/indexes/kfinguide-docs"
        with patch("modules.azure.request_json", return_value={"value": rows}):
            mapped = azure.search("계좌 개설", None)
        self.assertEqual(len(rows), 55)
        self.assertEqual(len(mapped), len(rows))
        for before, after in zip(rows, mapped):
            with self.subTest(id=before["id"]):
                self.assertIsNotNone(search_document(after))
                self.assertEqual(after["id"], before["id"])
                self.assertEqual(after["document_id"], before["source_id"])
                self.assertEqual(after["url"], before["source_url"])

    def test_legacy_generator_imports_keep_the_original_contract(self):
        from modules import generator
        self.assertIs(generator.build_messages, legacy_prompts.build_messages)
        self.assertIs(generator.build_sources, legacy_prompts.build_sources)
        self.assertIn('"claims"', prompts.GENERATE_SYSTEM_PROMPT)
        messages = generator.build_messages("account opening", "계좌 개설", [], "en")
        self.assertIn("used_sources", messages[0]["content"])
        self.assertIn("documents", prompts.CARD_DOCUMENTS_PROMPT)

    def test_frontend_api_paths_and_language_codes_match_the_backend_contract(self):
        source = (ROOT / "static/js/chat.js").read_text(encoding="utf-8")
        self.assertEqual(re.findall(r'code: "([^"]+)"', source), ["ko", "en", "zh-Hans", "vi", "ru"])
        for path in ("/api/chat", "/api/languages", "/api/history", "/api/summary-card", "/api/reports", "/api/content/"):
            self.assertIn(path, source)
        admin = (ROOT / "static/js/admin.js").read_text(encoding="utf-8")
        self.assertIn('credentials: "same-origin"', admin)
        self.assertIn('"X-CSRF-Token"', admin)
        self.assertNotIn("KFG_ADMIN_TOKEN", admin)

    def test_dependencies_cover_dev_sdk_imports(self):
        requirements = (ROOT / "requirements.txt").read_text(encoding="utf-8")
        for name in ("openai", "azure-search-documents", "azure-core"):
            self.assertRegex(requirements, rf"(?m)^{re.escape(name)}[><=]")
        # Parse the upload/evaluation modules, never execute import-time Azure clients.
        for rel in ("rag/upload_index.py", "rag/search_test.py"):
            ast.parse((ROOT / rel).read_text(encoding="utf-8-sig"))
