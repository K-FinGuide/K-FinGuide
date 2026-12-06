"""Browser login, session revocation, CSRF, and existing bearer compatibility."""
import os
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from werkzeug.security import generate_password_hash

from app import create_app
from modules.store import connect


class AdminSessionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.password = "Synthetic-admin-password-123"
        cls.password_hash = generate_password_hash(cls.password)

    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.folder = Path(folder.name)
        env = patch.dict(os.environ, {}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        self.config = {"TESTING": True, "MODE": "demo", "SERVICE_VERSION": "A", "SECRET_KEY": "s" * 32,
                       "ADMIN_TOKEN": "t" * 32, "ADMIN_USERNAME": "operator",
                       "ADMIN_PASSWORD_HASH": self.password_hash, "ADMIN_SESSION_SECONDS": 1800,
                       "DB_PATH": str(self.folder / "test.sqlite3"), "CONTENT_PATH": None}
        self.app = create_app(self.config, load_env=False)
        self.client = self.app.test_client()

    def csrf(self, client=None):
        client = client or self.client
        with client.session_transaction() as state:
            return state["admin_csrf"]

    def login(self, client=None, **overrides):
        client = client or self.client
        client.get("/admin/login")
        return client.post("/admin/login", data={"username": "operator", "password": self.password,
                                                "csrf_token": self.csrf(client), **overrides})

    def test_user_page_and_assets_render_while_admin_redirects_to_login(self):
        response = self.client.get("/")
        self.assertEqual((response.status_code, response.mimetype), (200, "text/html"))
        html = response.get_data(as_text=True)
        self.assertIn('id="chat-form"', html)
        self.assertNotIn("{{", html)
        for asset in re.findall(r'(?:src|href)="(/static/[^"]+)"', html):
            self.assertEqual(self.client.get(asset).status_code, 200)
        response = self.client.get("/admin")
        self.assertEqual((response.status_code, response.location), (302, "/admin/login"))
        page = self.client.get(response.location)
        self.assertIn('autocomplete="current-password"', page.get_data(as_text=True))
        self.assertNotIn(self.config["ADMIN_TOKEN"], page.get_data(as_text=True))
        self.assertNotIn(self.password_hash, page.get_data(as_text=True))

    def test_login_requires_csrf_and_correct_credentials(self):
        self.assertEqual(self.client.post("/admin/login", data={"username": "operator", "password": self.password}).status_code, 403)
        self.assertEqual(self.login(password="wrong").status_code, 401)
        self.assertEqual(self.login(username="wrong").status_code, 401)
        self.assertEqual(self.client.get("/api/admin/logs").status_code, 401)
        with connect(self.config["DB_PATH"]) as db:
            self.assertEqual(db.execute("SELECT COUNT(*) FROM admin_sessions").fetchone()[0], 0)

    def test_login_grants_cookie_access_without_leaking_credentials(self):
        result = self.login()
        self.assertEqual((result.status_code, result.location), (303, "/admin"))
        self.assertIn("HttpOnly", result.headers["Set-Cookie"])
        self.assertIn("SameSite=Lax", result.headers["Set-Cookie"])
        page = self.client.get("/admin").get_data(as_text=True)
        self.assertIn('id="report-list"', page)
        self.assertIn('name="csrf-token"', page)
        self.assertNotIn(self.password_hash, page)
        self.assertNotIn(self.config["ADMIN_TOKEN"], page)
        self.assertEqual(self.client.get("/api/admin/logs").json, {"logs": []})
        self.assertEqual(self.client.get("/api/admin/reports").json, {"reports": []})
        with self.client.session_transaction() as state:
            self.assertNotIn(self.password, repr(dict(state)))
            self.assertNotIn(self.password_hash, repr(dict(state)))
            token = state["admin_session"]
        with connect(self.config["DB_PATH"]) as db:
            self.assertNotIn(token, repr([dict(row) for row in db.execute("SELECT * FROM admin_sessions")]))

    def test_session_mutation_requires_csrf_but_bearer_api_still_works(self):
        answer = self.client.post("/api/chat", json={"question": "계좌 개설"}).json
        report = self.client.post("/api/reports", json={"answer_id": answer["id"], "detail": "Synthetic report"}).json
        path = "/api/admin/reports/" + report["id"]
        self.login()
        for headers in ({}, {"X-CSRF-Token": "wrong"}):
            self.assertEqual(self.client.patch(path, json={"status": "resolved"}, headers=headers).status_code, 403)
        response = self.client.patch(path, json={"status": "reviewing"}, headers={"X-CSRF-Token": self.csrf()})
        self.assertEqual((response.status_code, response.json["status"]), (200, "reviewing"))
        anonymous = self.app.test_client()
        self.assertEqual(anonymous.get("/api/admin/reports").status_code, 401)
        response = anonymous.patch(path, json={"status": "resolved"}, headers={"Authorization": "Bearer " + "t" * 32})
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.client.get("/api/admin/logs", headers={"Authorization": "Bearer wrong"}).status_code, 401)

    def test_logout_revokes_replayed_cookie_and_preserves_chat_history(self):
        answer = self.client.post("/api/chat", json={"question": "계좌 개설"}).json
        self.login()
        saved_cookie = self.client.get_cookie("session").value
        self.assertEqual(self.client.post("/admin/logout").status_code, 403)
        self.assertEqual(self.client.post("/admin/logout", data={"csrf_token": self.csrf()}).status_code, 303)
        self.assertEqual(self.client.get("/api/admin/logs").status_code, 401)
        self.assertEqual(self.client.get("/api/history").json["turns"][0]["id"], answer["id"])
        attacker = self.app.test_client()
        attacker.set_cookie("session", saved_cookie)
        self.assertEqual(attacker.get("/api/admin/logs").status_code, 401)

    def test_expired_and_rotated_credentials_revoke_sessions(self):
        with patch("modules.admin_auth.time", return_value=1000):
            self.login()
            self.assertEqual(self.client.get("/api/admin/logs").status_code, 200)
        with patch("modules.admin_auth.time", return_value=2800):
            self.assertEqual(self.client.get("/api/admin/logs").status_code, 401)
        self.login()
        self.app.config["ADMIN_USERNAME"] = "new-operator"
        self.assertEqual(self.client.get("/api/admin/logs").status_code, 401)

    def test_login_throttling_survives_new_cookies_and_app_restart(self):
        with patch("modules.admin_auth.time", return_value=1000):
            for _ in range(5):
                self.assertEqual(self.login(password="wrong").status_code, 401)
            restored = create_app(self.config, load_env=False).test_client()
            response = self.login(client=restored)
            self.assertEqual(response.status_code, 429)
            self.assertEqual(response.headers["Retry-After"], "300")
        with patch("modules.admin_auth.time", return_value=1301):
            self.assertEqual(self.login().status_code, 303)

    def test_login_is_disabled_until_password_hash_is_configured(self):
        app = create_app({**self.config, "ADMIN_PASSWORD_HASH": None}, load_env=False)
        client = app.test_client()
        self.assertEqual(client.get("/admin/login").status_code, 503)
        self.assertEqual(client.post("/admin/login", data={"username": "operator", "password": self.password}).status_code, 503)
        self.assertEqual(client.get("/api/admin/logs").status_code, 401)
        self.assertEqual(client.get("/api/admin/logs", headers={"Authorization": "Bearer " + "t" * 32}).status_code, 200)

    def test_invalid_auth_configuration_is_rejected_before_database_creation(self):
        path = self.folder / "never-created.sqlite3"
        for override in ({"ADMIN_PASSWORD_HASH": "plaintext"}, {"ADMIN_SESSION_SECONDS": "bad"}, {"ADMIN_SESSION_SECONDS": "0"}):
            with self.subTest(override=override):
                with self.assertRaises(RuntimeError):
                    create_app({**self.config, "DB_PATH": str(path), **override}, load_env=False)
                self.assertFalse(path.exists())

    def test_session_survives_restart_with_same_settings(self):
        self.login()
        restored = create_app(self.config, load_env=False).test_client()
        restored.set_cookie("session", self.client.get_cookie("session").value)
        self.assertEqual(restored.get("/api/admin/logs").status_code, 200)

