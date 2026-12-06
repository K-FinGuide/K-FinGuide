"""Application startup and HTTP transport contracts, without Azure calls."""
from http.client import IncompleteRead, RemoteDisconnected
import io
import os
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch
from urllib.error import HTTPError, URLError

from app import create_app
from modules.azure import request_json, ServiceError


class StartupTests(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        self.config = {"TESTING": True, "MODE": "azure", "SERVICE_VERSION": "A",
                       "SECRET_KEY": "s" * 32, "ADMIN_TOKEN": None,
                       "DB_PATH": str(self.folder / "startup.sqlite3")}
        self.env = patch.dict(os.environ, {}, clear=True)
        self.env.start()
        self.addCleanup(self.env.stop)
        self.dotenv = patch("app.load_dotenv", return_value=False)
        self.dotenv.start()
        self.addCleanup(self.dotenv.stop)

    def test_invalid_classifier_is_rejected_before_creating_database(self):
        for module in (SimpleNamespace(), SimpleNamespace(classify="not callable")):
            with self.subTest(module=module):
                with patch.dict(os.environ, {"KFG_CLASSIFIER_MODULE": "team_classifier"}):
                    with patch("app.importlib.import_module", return_value=module):
                        with self.assertRaisesRegex(RuntimeError, "KFG_CLASSIFIER_MODULE"):
                            create_app(self.config, services=object())
                self.assertFalse(Path(self.config["DB_PATH"]).exists())

    def test_missing_classifier_module_has_a_clear_startup_error(self):
        with patch.dict(os.environ, {"KFG_CLASSIFIER_MODULE": "missing_team_classifier"}):
            with self.assertRaisesRegex(RuntimeError, "KFG_CLASSIFIER_MODULE"):
                create_app(self.config, services=object())
        self.assertFalse(Path(self.config["DB_PATH"]).exists())

    def test_injected_classifier_must_also_be_callable(self):
        with self.assertRaisesRegex(RuntimeError, "classify"):
            create_app(self.config, services=object(), classifier=object())
        self.assertFalse(Path(self.config["DB_PATH"]).exists())

    def test_missing_azure_configuration_does_not_create_database(self):
        with self.assertRaisesRegex(RuntimeError, "Missing Azure configuration"):
            create_app(self.config)
        self.assertFalse(Path(self.config["DB_PATH"]).exists())

    def test_app_reads_only_its_own_dotenv_and_supports_explicit_opt_out(self):
        import app as app_module

        config = {**self.config, "MODE": "demo"}
        create_app(config)
        self.dotenv_mock_check(app_module)
        with patch("app.load_dotenv") as dotenv:
            create_app(config, load_env=False)
        dotenv.assert_not_called()

    def dotenv_mock_check(self, app_module):
        app_module.load_dotenv.assert_called_once_with(Path(app_module.__file__).resolve().with_name(".env"))


class TransportTests(unittest.TestCase):
    def test_truncated_and_disconnected_upstream_become_service_errors(self):
        for fault in (IncompleteRead(b"partial", 100), RemoteDisconnected("closed"),
                      URLError("unavailable"), TimeoutError("timeout")):
            with self.subTest(fault=type(fault).__name__):
                with patch("modules.azure.build_opener") as opener:
                    opener.return_value.open.side_effect = fault
                    with self.assertRaises(ServiceError) as caught:
                        request_json("search", "https://search.invalid", {})
                self.assertEqual(caught.exception.service, "search")
                self.assertIsNone(caught.exception.status)

    def test_invalid_endpoints_never_attempt_a_network_connection(self):
        for url in ("http://search.invalid", "https:///missing-host", "https://[broken", "https://host:bad"):
            with self.subTest(url=url):
                with patch("modules.azure.build_opener") as opener:
                    with self.assertRaises(ServiceError):
                        request_json("search", url, {})
                opener.assert_not_called()

    def test_http_status_is_preserved_without_raw_error_body(self):
        fault = HTTPError("https://search.invalid", 429, "failure", {}, io.BytesIO(b"private upstream detail"))
        with patch("modules.azure.build_opener") as opener:
            opener.return_value.open.side_effect = fault
            with self.assertRaises(ServiceError) as caught:
                request_json("search", "https://search.invalid", {})
        self.assertEqual((caught.exception.service, caught.exception.status), ("search", 429))
        self.assertEqual(str(caught.exception), "search")

    def test_invalid_json_becomes_service_error(self):
        with patch("modules.azure.build_opener") as opener:
            opener.return_value.open.return_value.__enter__.return_value = io.BytesIO(b"not JSON")
            with self.assertRaises(ServiceError):
                request_json("translator", "https://translate.invalid", {})


if __name__ == "__main__":
    unittest.main()
