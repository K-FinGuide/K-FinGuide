import os
import unittest
from unittest.mock import patch

from modules.azure import Azure


class TeamConfigTests(unittest.TestCase):
    @patch.dict(os.environ, {
        "SEARCH_ENDPOINT": "https://search.invalid", "SEARCH_KEY": "test",
        "SEARCH_INDEX": "kfinguide-docs", "TRANSLATOR_KEY": "test",
        "TRANSLATOR_REGION": "region", "TRANSLATOR_ENDPOINT": "https://translate.invalid/",
        "AZURE_OPENAI_ENDPOINT": "https://chat.invalid", "AZURE_OPENAI_KEY": "test",
        "AZURE_OPENAI_DEPLOYMENT": "chat", "AZURE_OPENAI_API_VERSION": "2024-10-21",
        "AZURE_CONTENT_SAFETY_KEY": "test", "AZURE_CONTENT_SAFETY_ENDPOINT": "https://safe.invalid",
    }, clear=True)
    def test_team_template_builds_service_requests(self):
        client = Azure()
        with patch("modules.azure.request_json") as send:
            send.return_value = {"value": []}
            client.search("계좌", None)
            self.assertIn("/indexes/kfinguide-docs/docs/search?", send.call_args.args[1])
            send.return_value = [{"translations": [{"text": "계좌"}], "detectedLanguage": {"language": "en"}}]
            client.translate(["account"], "ko")
            self.assertTrue(send.call_args.args[1].startswith("https://translate.invalid/translate?"))
            self.assertEqual(send.call_args.args[2]["Ocp-Apim-Subscription-Region"], "region")
            send.return_value = {"choices": [{"finish_reason": "stop", "message": {"content": "{}"}}]}
            client.complete("Return JSON.", {})
            self.assertEqual(send.call_args.args[1],
                             "https://chat.invalid/openai/deployments/chat/chat/completions?api-version=2024-10-21")
            del os.environ["AZURE_OPENAI_API_VERSION"]
            client.complete("Return JSON.", {})
            self.assertEqual(send.call_args.args[1], "https://chat.invalid/openai/v1/chat/completions")
