"""Browser administrator sessions; the existing bearer API remains independent."""
import hashlib
import hmac
from secrets import token_urlsafe
from time import time

from flask import redirect, render_template, request, session, url_for
from werkzeug.security import check_password_hash

from modules.store import connect


class AdminAuth:
    WINDOW_SECONDS = 300
    MAX_FAILURES = 5

    def __init__(self, app):
        self.app = app
        try:
            self.ttl = int(app.config["ADMIN_SESSION_SECONDS"])
            if not 60 <= self.ttl <= 86400:
                raise ValueError
        except (ValueError, TypeError):
            raise RuntimeError("KFG_ADMIN_SESSION_SECONDS must be between 60 and 86400") from None
        password_hash = app.config["ADMIN_PASSWORD_HASH"]
        if password_hash:
            parts = password_hash.split("$")
            if (len(parts) != 3 or not all(parts) or not parts[0].startswith(("scrypt:", "pbkdf2:sha256:"))):
                raise RuntimeError("KFG_ADMIN_PASSWORD_HASH must be a Werkzeug password hash")
            try:
                check_password_hash(password_hash, "configuration-check")
            except (ValueError, TypeError):
                raise RuntimeError("KFG_ADMIN_PASSWORD_HASH is invalid") from None
        app.extensions["admin_auth"] = self

    def register(self):
        self.app.add_url_rule("/admin/login", "admin_login", self.login, methods=["GET", "POST"])
        self.app.add_url_rule("/admin/logout", "admin_logout", self.logout, methods=["POST"])

    def credential_version(self):
        value = self.app.config["ADMIN_USERNAME"] + "\0" + (self.app.config["ADMIN_PASSWORD_HASH"] or "")
        return self.fingerprint(value)

    def fingerprint(self, value):
        secret = self.app.secret_key
        if isinstance(secret, str):
            secret = secret.encode("utf-8")
        return hmac.new(secret, value.encode("utf-8"), hashlib.sha256).hexdigest()

    def csrf_token(self):
        if "admin_csrf" not in session:
            session["admin_csrf"] = token_urlsafe(32)
        return session["admin_csrf"]

    def valid_csrf(self, token):
        expected = session.get("admin_csrf")
        return (isinstance(expected, str) and isinstance(token, str)
                and hmac.compare_digest(expected.encode(), token.encode()))

    def authenticated(self):
        token = session.get("admin_session")
        if not self.app.config["ADMIN_PASSWORD_HASH"] or not isinstance(token, str):
            return False
        token_hash = hashlib.sha256(token.encode()).hexdigest()
        with connect(self.app.config["DB_PATH"]) as db:
            row = db.execute("SELECT credential_version,expires_at FROM admin_sessions WHERE token_hash=?",
                             (token_hash,)).fetchone()
            valid = row is not None and row["expires_at"] > time() and hmac.compare_digest(
                row["credential_version"], self.credential_version())
            if not valid:
                db.execute("DELETE FROM admin_sessions WHERE token_hash=?", (token_hash,))
                session.pop("admin_session", None)
        return valid

    def login(self):
        if self.authenticated():
            return redirect(url_for("admin_page"))
        enabled = bool(self.app.config["ADMIN_PASSWORD_HASH"])

        def page(message="", status=200):
            return render_template("admin_login.html", csrf_token=self.csrf_token(),
                                   enabled=enabled, message=message), status

        if not enabled:
            return page("관리자 로그인이 아직 설정되지 않았습니다.", 503)
        if request.method == "GET":
            return page()
        if not self.valid_csrf(request.form.get("csrf_token")):
            return page("페이지를 새로고침한 뒤 다시 로그인해 주세요.", 403)
        username = request.form.get("username", "")
        password = request.form.get("password", "")
        now = time()
        client_key = self.fingerprint("login:" + (request.remote_addr or "unknown"))
        with connect(self.app.config["DB_PATH"]) as db:
            # Serialize attempt counting across workers as well as sessions.
            db.execute("BEGIN IMMEDIATE")
            db.execute("DELETE FROM admin_login_attempts WHERE window_started <= ?", (now - self.WINDOW_SECONDS,))
            attempt = db.execute("SELECT * FROM admin_login_attempts WHERE client_key=?", (client_key,)).fetchone()
            if attempt and attempt["failed_count"] >= self.MAX_FAILURES:
                response, status = page("로그인 시도가 많습니다. 잠시 후 다시 시도해 주세요.", 429)
                return response, status, {"Retry-After": str(max(1, int(attempt["window_started"] + self.WINDOW_SECONDS - now)))}
            correct_password = bool(password) and len(password) <= 1024 and check_password_hash(
                self.app.config["ADMIN_PASSWORD_HASH"], password)
            correct_user = hmac.compare_digest(username.encode(), self.app.config["ADMIN_USERNAME"].encode())
            if not correct_user or not correct_password:
                db.execute("INSERT INTO admin_login_attempts VALUES (?,1,?) ON CONFLICT(client_key) "
                           "DO UPDATE SET failed_count=failed_count+1", (client_key, now))
                return page("아이디 또는 비밀번호를 확인해 주세요.", 401)
            old_token = session.get("admin_session")
            if isinstance(old_token, str):
                db.execute("DELETE FROM admin_sessions WHERE token_hash=?",
                           (hashlib.sha256(old_token.encode()).hexdigest(),))
            db.execute("DELETE FROM admin_sessions WHERE expires_at <= ?", (now,))
            db.execute("DELETE FROM admin_login_attempts WHERE client_key=?", (client_key,))
            token = token_urlsafe(32)
            db.execute("INSERT INTO admin_sessions VALUES (?,?,?)",
                       (hashlib.sha256(token.encode()).hexdigest(), self.credential_version(), now + self.ttl))
        session["admin_session"] = token
        session["admin_csrf"] = token_urlsafe(32)
        return redirect(url_for("admin_page"), code=303)

    def logout(self):
        if not self.valid_csrf(request.form.get("csrf_token")):
            return "요청을 처리할 수 없습니다.", 403
        token = session.pop("admin_session", None)
        if isinstance(token, str):
            with connect(self.app.config["DB_PATH"]) as db:
                db.execute("DELETE FROM admin_sessions WHERE token_hash=?", (hashlib.sha256(token.encode()).hexdigest(),))
        session.pop("admin_csrf", None)
        return redirect(url_for("admin_login"), code=303)
