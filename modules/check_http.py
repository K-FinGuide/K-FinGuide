"""Run synthetic questions against the local HTTP server and keep its session cookie."""
import argparse
from datetime import date
from http.cookiejar import CookieJar
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from urllib.request import HTTPCookieProcessor, ProxyHandler, Request, build_opener


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode", choices=["demo", "azure"], required=True)
    parser.add_argument("--version", choices=["A", "B"], default="A")
    parser.add_argument("--port", type=int, default=8000)
    parser.add_argument("--in-process-demo", action="store_true", help="Use Flask's local test client")
    args = parser.parse_args()
    opener = build_opener(ProxyHandler({}), HTTPCookieProcessor(CookieJar()))

    def call(path, body=None):
        data = None if body is None else json.dumps(body).encode()
        req = Request(f"http://127.0.0.1:{args.port}" + path, data=data,
                      headers={"Content-Type": "application/json"})
        with opener.open(req, timeout=180) as response:
            return json.load(response)

    if args.in_process_demo:
        if args.mode != "demo":
            parser.error("--in-process-demo requires --mode demo")
        from app import create_app
        with TemporaryDirectory() as folder:
            client = create_app({"MODE": "demo", "SERVICE_VERSION": "A", "SECRET_KEY": "demo-check-only",
                                 "ADMIN_TOKEN": None, "CONTENT_PATH": None,
                                 "DB_PATH": str(Path(folder) / "test.db")}, load_env=False).test_client()
            def local_call(path, body=None):
                response = client.get(path) if body is None else client.post(path, json=body)
                if response.status_code != 200:
                    raise SystemExit(f"{path} returned {response.status_code}")
                return response.get_json()
            verify(args, local_call)
    else:
        verify(args, call)


def verify(args, call):
    health = call("/health")
    if health["mode"] != args.mode or (args.version == "B" and not health["version_b_available"]):
        raise SystemExit("Check server mode and classifier availability.")
    cases = [
        ("ko", "계좌 개설에 필요한 서류는 무엇인가요?", {"account"}),
        ("en", "Which documents do I need for account opening?", {"account"}),
        ("zh-Hans", "开户需要哪些材料？", {"account"}),
        ("vi", "Tôi cần giấy tờ gì để mở tài khoản?", {"account"}),
        ("ru", "Какие документы нужны, чтобы открыть счёт?", {"account"}),
        ("ko", "계좌 개설과 해외 송금에 필요한 서류는?", {"account", "remittance"}),
        ("ko", "비자 연장 방법은?", set()),
    ]
    ids = []
    for language, question, expected in cases:
        result = call("/api/chat", {"question": question, "version": args.version})
        if result["mode"] != args.mode or result["language"] != language or result["version"] != args.version:
            raise SystemExit("Unexpected mode, language or version.")
        sources = result["sources"]
        categories = {item["category"] for item in sources}
        print(args.version, language, result["status"], sorted(categories))
        if expected:
            if result["status"] != "answered" or not expected <= categories:
                raise SystemExit("Missing answer or expected evidence.")
            for item in sources:
                date.fromisoformat(item["collected_at"])
                if not item["url"].startswith("https://"):
                    raise SystemExit("Missing HTTPS source.")
                print(item["title"], item["url"].split("?")[0].split("#")[0], item["collected_at"])
            print(result["answer"])
        elif result["status"] not in {"out_of_scope", "no_evidence"} or sources:
            raise SystemExit("Unexpected result for an out-of-scope question.")
        ids.append(result["id"])
    turns = call("/api/history")["turns"]
    if [turn["id"] for turn in turns] != ids:
        raise SystemExit("Session history mismatch. Check cookie settings.")
    card = call("/api/summary-card", {})
    if not all(isinstance(card["ko"][key], list) for key in ("purpose", "documents", "questions")):
        raise SystemExit("Unexpected summary card.")
    print("PASS: session, history and summary card")


if __name__ == "__main__":
    main()
