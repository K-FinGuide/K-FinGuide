import hmac
import importlib
import json
import os
import re
from functools import wraps
from pathlib import Path
from secrets import token_hex
from time import monotonic
from uuid import uuid4

from dotenv import load_dotenv
from flask import Flask, jsonify, redirect, render_template, request, session, url_for
from werkzeug.exceptions import HTTPException

from modules import demo
from modules.admin_auth import AdminAuth
from modules.azure import Azure, ServiceError
from modules.languages import SUPPORTED_LANGUAGES, localize_error
from modules.masking import mask, strip_masks
from modules.pipeline import Pipeline
from modules.store import connect, initialize


def create_app(config=None, services=None, classifier=None, *, load_env=True):
    if load_env:
        load_dotenv(Path(__file__).resolve().with_name(".env"))
    app = Flask(__name__)
    app.config.update(
        MODE=os.getenv("KFG_MODE", "demo"),
        SERVICE_VERSION=os.getenv("SERVICE_VERSION") or "A",
        SECRET_KEY=os.getenv("KFG_SECRET_KEY") or None,
        ADMIN_TOKEN=os.getenv("KFG_ADMIN_TOKEN") or None,
        ADMIN_USERNAME=os.getenv("KFG_ADMIN_USERNAME") or "admin",
        ADMIN_PASSWORD_HASH=os.getenv("KFG_ADMIN_PASSWORD_HASH") or None,
        ADMIN_SESSION_SECONDS=os.getenv("KFG_ADMIN_SESSION_SECONDS") or "1800",
        DB_PATH=os.getenv("KFG_DB_PATH") or str(Path(app.instance_path) / "kfg.sqlite3"),
        CONTENT_PATH=os.getenv("KFG_CONTENT_PATH") or None,
        MAX_CONTENT_LENGTH=16 * 1024,
        SESSION_COOKIE_HTTPONLY=True,
        SESSION_COOKIE_SAMESITE="Lax",
    )
    app.config.update(config or {})
    mode = app.config["MODE"]
    if app.config["SERVICE_VERSION"] not in ("A", "B"):
        raise RuntimeError("SERVICE_VERSION must be A or B")
    if mode not in ("demo", "azure"):
        raise RuntimeError("KFG_MODE must be demo or azure")
    app.config["SESSION_COOKIE_SECURE"] = mode == "azure" and os.getenv("KFG_COOKIE_SECURE") != "0"
    if mode == "azure" and len(app.secret_key or "") < 32:
        raise RuntimeError("KFG_SECRET_KEY must have at least 32 characters in Azure mode")
    if mode == "azure" and app.config["ADMIN_TOKEN"] and len(app.config["ADMIN_TOKEN"]) < 32:
        raise RuntimeError("KFG_ADMIN_TOKEN must have at least 32 characters in Azure mode")
    app.secret_key = app.secret_key or token_hex(32)
    admin_auth = AdminAuth(app)
    if services is None:
        services = demo.Demo() if mode == "demo" else Azure()
    if classifier is None:
        module = os.getenv("KFG_CLASSIFIER_MODULE")
        if mode == "demo":
            classifier = demo.classify
        elif module:
            try:
                classifier = getattr(importlib.import_module(module), "classify")
            except (ImportError, AttributeError):
                raise RuntimeError("KFG_CLASSIFIER_MODULE must import successfully and expose classify(question_ko)") from None
            if not callable(classifier):
                raise RuntimeError("KFG_CLASSIFIER_MODULE must expose a callable classify(question_ko)")
    if classifier is not None and not callable(classifier):
        raise RuntimeError("classifier must be a callable classify(question_ko)")
    pipeline = Pipeline(services, classifier)

    from modules.indexing import register_index_command
    register_index_command(app)
    initialize(app.config["DB_PATH"])
    admin_auth.register()

    @app.after_request
    def prevent_caching(response):
        response.headers["Cache-Control"] = "no-store"
        response.headers["X-Content-Type-Options"] = "nosniff"
        return response

    @app.errorhandler(HTTPException)
    def http_error(exc):
        return error("http_error", "요청을 처리할 수 없습니다.", exc.code)

    @app.errorhandler(ServiceError)
    def service_error(exc):
        return error("upstream_unavailable", "서비스 연결이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.", 503)

    @app.get("/health")
    def health():
        return jsonify(status="ok", mode=mode, version_b_available=classifier is not None)

    @app.get("/")
    def index():
        return render_template("index.html")

    @app.get("/admin")
    def admin_page():
        if not admin_auth.authenticated():
            return redirect(url_for("admin_login"))
        return render_template("admin.html", admin_csrf=admin_auth.csrf_token())

    @app.get("/api/languages")
    def languages():
        return jsonify(languages=list(SUPPORTED_LANGUAGES), auto_detect=True)

    @app.post("/api/chat")
    def chat():
        body = json_object()
        if body is None:
            return error("invalid_json", "JSON 객체를 입력해 주세요.", 400)
        raw = body.get("question")
        if not isinstance(raw, str) or not 1 <= len(raw.strip()) <= 1000:
            return error("invalid_question", "질문은 1~1000자로 입력해 주세요.", 400)
        language = body.get("language")
        if language is not None and (not isinstance(language, str) or language not in SUPPORTED_LANGUAGES):
            return error("invalid_language", "지원하는 언어 코드를 입력해 주세요.", 400)
        version = body.get("version", app.config["SERVICE_VERSION"])
        if version not in ("A", "B"):
            return error("invalid_version", "버전은 A 또는 B를 입력해 주세요.", 400)
        if version == "B" and classifier is None:
            return error("classifier_unavailable", "버전 B 분류기가 연결되지 않았습니다.", 503)
        question = mask(raw)
        if not any(char.isalnum() for char in strip_masks(question)):
            return error("invalid_question", "개인정보를 제외한 질문을 입력해 주세요.", 400)

        request_id = uuid4().hex
        started = monotonic()
        try:
            result = pipeline.answer(question, language, version)
        except ServiceError as exc:
            with connect(app.config["DB_PATH"]) as db:
                db.execute("INSERT INTO logs (id,version,status,stage,upstream_status,latency_ms) VALUES (?,?,?,?,?,?)",
                           (request_id, version, "error", exc.service, exc.status,
                            round((monotonic() - started) * 1000)))
            return error("upstream_unavailable", "서비스 연결이 지연되고 있습니다. 잠시 후 다시 시도해 주세요.",
                         503, request_id)

        result.update(id=request_id, mode=mode)
        session_id = session.get("id") or token_hex(24)
        with connect(app.config["DB_PATH"]) as db:
            db.execute("INSERT INTO turns (id,session_id,question,response) VALUES (?,?,?,?)",
                       (request_id, session_id, question, json.dumps(result, ensure_ascii=False)))
            db.execute("INSERT INTO logs (id,version,status,latency_ms) VALUES (?,?,?,?)",
                       (request_id, version, result["status"], result["latency_ms"]))
        session["id"] = session_id
        return jsonify(result)

    def load_turns(limit):
        with connect(app.config["DB_PATH"]) as db:
            rows = db.execute("SELECT question,response,created_at FROM turns WHERE session_id=? "
                              "ORDER BY rowid DESC LIMIT ?", (session.get("id"), limit)).fetchall()
        return [{**json.loads(row["response"]), "question": row["question"], "created_at": row["created_at"]}
                for row in reversed(rows)]

    @app.get("/api/history")
    def history():
        return jsonify(turns=load_turns(50))

    @app.post("/api/summary-card")
    def summary_card():
        turns = [turn for turn in load_turns(5) if turn["status"] == "answered"]
        if not turns:
            return error("no_answered_turns", "근거가 확인된 답변을 받은 뒤 요약 카드를 만들 수 있습니다.", 409)
        language = turns[-1]["language"]
        card = services.card(turns, language)
        return jsonify(language=language, mode=mode, **card)

    @app.post("/api/reports")
    def report():
        body = json_object() or {}
        turn_id, detail = body.get("answer_id"), body.get("detail")
        if not isinstance(turn_id, str) or not isinstance(detail, str) or not 1 <= len(detail.strip()) <= 1000:
            return error("invalid_report", "답변 ID와 신고 내용을 입력해 주세요.", 400)
        report_id = uuid4().hex
        with connect(app.config["DB_PATH"]) as db:
            row = db.execute("SELECT id FROM turns WHERE id=? AND session_id=?",
                             (turn_id, session.get("id"))).fetchone()
            if row is None:
                return error("answer_not_found", "현재 대화에서 답변을 찾지 못했습니다.", 404)
            db.execute("INSERT INTO reports (id,turn_id,detail) VALUES (?,?,?)",
                       (report_id, turn_id, mask(detail)))
        return jsonify(id=report_id, status="open"), 201

    def admin_only(view):
        @wraps(view)
        def authorized(*args, **kwargs):
            token = app.config["ADMIN_TOKEN"]
            auth = request.headers.get("Authorization", "").encode("utf-8")
            if auth:
                if token and hmac.compare_digest(auth, ("Bearer " + token).encode("utf-8")):
                    return view(*args, **kwargs)
            elif admin_auth.authenticated():
                if request.method not in ("GET", "HEAD", "OPTIONS") and not admin_auth.valid_csrf(
                        request.headers.get("X-CSRF-Token")):
                    return error("csrf_failed", "요청을 처리할 수 없습니다.", 403)
                return view(*args, **kwargs)
            return error("admin_required", "관리자 인증이 필요합니다.", 401)
        return authorized

    @app.get("/api/admin/logs")
    @admin_only
    def logs():
        with connect(app.config["DB_PATH"]) as db:
            rows = db.execute("SELECT * FROM logs ORDER BY rowid DESC LIMIT 100").fetchall()
        return jsonify(logs=[dict(row) for row in rows])

    @app.get("/api/admin/reports")
    @admin_only
    def admin_reports():
        with connect(app.config["DB_PATH"]) as db:
            rows = db.execute("SELECT reports.*, turns.question, turns.response FROM reports "
                              "JOIN turns ON turns.id=reports.turn_id ORDER BY reports.rowid DESC LIMIT 100").fetchall()
        return jsonify(reports=[{**dict(row), "response": json.loads(row["response"])} for row in rows])

    @app.patch("/api/admin/reports/<report_id>")
    @admin_only
    def resolve_report(report_id):
        requested = (json_object() or {}).get("status")
        if requested not in ("open", "reviewing", "resolved"):
            return error("invalid_status", "신고 처리 상태를 확인해 주세요.", 400)
        with connect(app.config["DB_PATH"]) as db:
            updated = db.execute("UPDATE reports SET status=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
                                 (requested, report_id)).rowcount
        if not updated:
            return error("report_not_found", "신고를 찾지 못했습니다.", 404)
        return jsonify(id=report_id, status=requested)

    @app.get("/api/content/<kind>")
    def content(kind):
        if kind not in ("arrival-guide", "account-use", "remittance-comparison"):
            return error("content_not_found", "안내 자료를 찾지 못했습니다.", 404)
        language = request.args.get("language", "ko")
        if not re.fullmatch(r"[a-z]{2,3}(?:-[A-Za-z]{2,8})?", language):
            return error("invalid_language", "언어 코드를 확인해 주세요.", 400)
        try:
            path = app.config["CONTENT_PATH"]
            data = json.loads(Path(path).read_text(encoding="utf-8")) if path else {}
            items = data.get(kind, {}).get(language)
            if not isinstance(items, list) or not items:
                return error("content_unavailable", "등록된 안내 자료가 없습니다.", 404)
        except (OSError, ValueError, AttributeError):
            return error("content_unavailable", "안내 자료를 불러오지 못했습니다.", 503)
        return jsonify(kind=kind, language=language, items=items)

    return app


def json_object():
    body = request.get_json(silent=True)
    return body if isinstance(body, dict) else None


def error(code, message, status, request_id=None):
    # Localize an explicitly selected supported language. Preserve the existing
    # Korean fallback when no valid selection is available (including HTTP errors).
    try:
        body = json_object()
    except HTTPException:
        body = None
    language = body.get("language") if body else None
    if language is None and request.endpoint == "content":
        language = request.args.get("language")
    message = localize_error(message, language)
    payload = {"error": {"code": code, "message": message}}
    if request_id:
        payload["request_id"] = request_id
    return jsonify(payload), status
