"""Check configuration locally, or call each configured Azure data service with --live."""
import argparse
from pathlib import Path

from dotenv import load_dotenv

from modules.azure import ALIASES, Azure, ServiceError, setting
from modules.pipeline import search_document


def probe(name, client):
    if name == "translator":
        translated, language = client.translate(["Open a bank account"], "ko")[0]
        return language == "en" and any("가" <= c <= "힣" for c in translated)
    if name == "search":
        return any(search_document(row) for row in client.search("계좌 개설", None))
    if name == "openai":
        return client.complete('Return JSON {"ok":true}.', {"test": True}).get("ok") is True
    return client.check_groundedness("The sample item is blue.", ["The sample item is blue."])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", action="store_true")
    args = parser.parse_args()
    load_dotenv(Path.cwd() / ".env")
    passed = True
    for name, prefix in (("translator", "TRANSLATOR"), ("search", "SEARCH"),
                         ("openai", "OPENAI"), ("content_safety", "CONTENT_SAFETY")):
        names = [key for key in Azure.required if key.startswith(f"AZURE_{prefix}_")]
        missing = [ALIASES.get(key, key) for key in names if not setting(key)]
        if missing:
            print(name, "MISSING", ", ".join(missing))
            passed = False
            continue
        try:
            client = Azure(required=names)
            if not args.live:
                print(name, "CONFIGURED (no request)")
            elif probe(name, client):
                print(name, "PASS")
            else:
                print(name, "FAIL (response or search metadata did not match)")
                passed = False
        except (ServiceError, ValueError) as exc:
            print(name, "FAIL", getattr(exc, "status", None) or "(configuration or response)")
            passed = False
    return 0 if passed else 1


if __name__ == "__main__":
    raise SystemExit(main())
