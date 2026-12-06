import json
import os
import re
from http.client import HTTPException as HTTPTransportError
from urllib.error import HTTPError, URLError
from urllib.parse import quote, urlencode, urlsplit
from urllib.request import HTTPRedirectHandler, Request, build_opener

from modules.masking import strip_masks
from modules.prompts import CARD_DOCUMENTS_PROMPT, GENERATE_SYSTEM_PROMPT


SEARCH_API = "2024-07-01"
FIELDS = "id,source_id,title,source_url,collected_at,category,bank,content"


ALIASES = {
    "AZURE_SEARCH_ENDPOINT": "SEARCH_ENDPOINT", "AZURE_SEARCH_INDEX": "SEARCH_INDEX",
    "AZURE_SEARCH_KEY": "SEARCH_KEY", "AZURE_TRANSLATOR_KEY": "TRANSLATOR_KEY",
    "AZURE_TRANSLATOR_REGION": "TRANSLATOR_REGION",
}


def setting(name):
    primary = os.getenv(name, "").strip()
    return primary or (os.getenv(ALIASES[name], "").strip() if name in ALIASES else "")


class ServiceError(Exception):
    def __init__(self, service, status=None):
        super().__init__(service)
        self.service = service
        self.status = status


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args, **kwargs):
        return None


def request_json(service, url, headers, data=None, method=None):
    try:
        address = urlsplit(url)
        if address.scheme != "https" or not address.hostname:
            raise ServiceError(service)
        # Accessing port also validates malformed/non-numeric port settings.
        address.port
        request = Request(
            url,
            data=None if data is None else json.dumps(data, ensure_ascii=False).encode("utf-8"),
            headers={"Content-Type": "application/json", **headers},
            method=method,
        )
        with build_opener(NoRedirect()).open(request, timeout=15) as response:
            return json.load(response)
    except HTTPError as exc:
        exc.close()
        raise ServiceError(service, exc.code) from None
    except (URLError, TimeoutError, OSError, ValueError, HTTPTransportError):
        raise ServiceError(service) from None


def search_index_path(name):
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]{1,127}", name):
        raise ValueError("Invalid AZURE_SEARCH_INDEX")
    return f"/indexes/{name}"


class Azure:
    required = (
        "AZURE_TRANSLATOR_KEY", "AZURE_SEARCH_ENDPOINT", "AZURE_SEARCH_INDEX", "AZURE_SEARCH_KEY",
        "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_KEY", "AZURE_OPENAI_DEPLOYMENT",
        "AZURE_CONTENT_SAFETY_ENDPOINT", "AZURE_CONTENT_SAFETY_KEY",
    )

    def __init__(self, *, required=None):
        names = self.required if required is None else required
        self.config = {name: setting(name) for name in names}
        missing = [name for name, value in self.config.items() if not value]
        if missing:
            raise RuntimeError("Missing Azure configuration: " + ", ".join(missing))
        if "AZURE_SEARCH_INDEX" in self.config:
            self.index_path = search_index_path(self.config["AZURE_SEARCH_INDEX"])

    def translate(self, texts, target, source=None):
        params = {"api-version": "3.0", "to": target}
        if source:
            params["from"] = source
        base = os.getenv("TRANSLATOR_ENDPOINT") or "https://api.cognitive.microsofttranslator.com"
        url = os.getenv("AZURE_TRANSLATOR_URL") or base.rstrip("/") + "/translate"
        headers = {"Ocp-Apim-Subscription-Key": self.config["AZURE_TRANSLATOR_KEY"]}
        region = setting("AZURE_TRANSLATOR_REGION")
        if region:
            headers["Ocp-Apim-Subscription-Region"] = region
        rows = request_json("translator", url + "?" + urlencode(params), headers,
                            [{"Text": text} for text in texts])
        try:
            if not isinstance(rows, list) or len(rows) != len(texts):
                raise ValueError
            translated = []
            for row in rows:
                body = row["translations"][0]["text"]
                language = source or row["detectedLanguage"]["language"]
                if not isinstance(body, str) or not body.strip() or not isinstance(language, str):
                    raise ValueError
                translated.append((body, language))
            return translated
        except (IndexError, KeyError, TypeError, ValueError):
            raise ServiceError("translator") from None

    def search(self, question, labels):
        url = self.config["AZURE_SEARCH_ENDPOINT"].rstrip("/")
        # Strip simple-query operators so user text stays a plain lexical query.
        query = re.sub(r'[^\w\s]', ' ', strip_masks(question)).replace("_", " ").strip()
        if not query:
            return []
        query = " ".join(term for term in query.split() if term.upper() not in {"AND", "OR", "NOT"})
        if not query:
            return []
        body = {"search": query, "searchFields": "title,content", "select": FIELDS,
                "queryType": "simple", "top": 6}
        if labels:
            body["filter"] = "search.in(category, '" + ",".join(labels) + "', ',')"
        data = request_json("search", url + self.index_path + f"/docs/search?api-version={SEARCH_API}",
                            {"api-key": self.config["AZURE_SEARCH_KEY"]}, body)
        if not isinstance(data, dict) or not isinstance(data.get("value"), list):
            raise ServiceError("search")
        # Keep the backend/API document format while querying the team's existing index.
        # Citation ids still refer to the chunk's id, not the source document's source_id.
        return [{**row, "document_id": row.get("source_id"), "url": row.get("source_url")}
                for row in data["value"] if isinstance(row, dict)]

    def generate(self, question, language, documents):
        system = GENERATE_SYSTEM_PROMPT
        payload = {
            "question": question, "language": language,
            "documents": [{"id": item["id"], "title": item["title"], "bank": item.get("bank") or "",
                           "content": item["content"]}
                          for item in documents],
        }
        return self.complete(system, payload)

    def complete(self, system, payload):
        endpoint = self.config["AZURE_OPENAI_ENDPOINT"].rstrip("/")
        version = os.getenv("AZURE_OPENAI_API_VERSION", "").strip()
        deployment = self.config["AZURE_OPENAI_DEPLOYMENT"]
        url = endpoint + "/openai/v1/chat/completions"
        if version and version != "v1":
            url = (endpoint + "/openai/deployments/" + quote(deployment, safe="") +
                   "/chat/completions?" + urlencode({"api-version": version}))
        data = request_json("openai", url, {"api-key": self.config["AZURE_OPENAI_KEY"]}, {
            "model": self.config["AZURE_OPENAI_DEPLOYMENT"],
            "response_format": {"type": "json_object"},
            "max_completion_tokens": 1600,
            "messages": [{"role": "system", "content": system},
                         {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}],
        })
        try:
            choice = data["choices"][0]
            if choice["finish_reason"] != "stop":
                raise ValueError
            value = json.loads(choice["message"]["content"])
            if not isinstance(value, dict):
                raise ValueError
            return value
        except (IndexError, KeyError, TypeError, ValueError):
            raise ServiceError("openai") from None

    def grounded(self, claims, documents, language):
        all_sources = {item["id"]: item["content"] for item in documents}
        translated_sources = dict(zip(all_sources, (
            text for text, _ in self.translate(list(all_sources.values()), "en", "ko")
        ), strict=True))
        texts = [item["text"] for item in claims]
        if language != "en":
            texts = [text for text, _ in self.translate(texts, "en", language)]
        for claim, text in zip(claims, texts, strict=True):
            sources = [translated_sources[key] for key in claim["source_ids"]]
            if not self.check_groundedness(text, sources):
                return False
        return True

    def check_groundedness(self, text, sources):
        url = self.config["AZURE_CONTENT_SAFETY_ENDPOINT"].rstrip("/")
        data = request_json("content_safety", url + "/contentsafety/text:detectGroundedness"
                            "?api-version=2024-09-15-preview", {
                                "Ocp-Apim-Subscription-Key": self.config["AZURE_CONTENT_SAFETY_KEY"],
                            }, {"domain": "GENERIC", "task": "Summarization", "text": text,
                                "groundingSources": sources, "reasoning": False})
        if not isinstance(data, dict) or type(data.get("ungroundedDetected")) is not bool:
            raise ServiceError("content_safety")
        return not data["ungroundedDetected"]

    def card(self, turns, language):
        from modules.masking import mask

        names = {"account": "계좌 개설", "savings": "예·적금", "remittance": "해외송금"}
        categories = dict.fromkeys(item["category"] for turn in turns for item in turn["sources"])
        purpose = [names[key] for key in categories]
        questions = [turn["question"] for turn in turns]
        answers = [turn["answer"] for turn in turns]
        output = self.complete(CARD_DOCUMENTS_PROMPT, {"reference_answers": answers})
        required = output.get("documents")
        if (not isinstance(required, list) or len(required) > 8
                or any(not isinstance(item, str) or not 1 <= len(item.strip()) <= 240 for item in required)):
            raise ServiceError("openai")
        required = [mask(item) for item in required]
        if required:
            references = [answer for answer, _ in self.translate(answers, "en")]
            candidate, _ = self.translate(["\n".join(required)], "en", "ko")[0]
            if not self.check_groundedness(candidate, references):
                required = []
        translated_questions = [mask(item) for item, _ in self.translate(questions, "ko")]
        card = {"ko": {"purpose": purpose, "documents": required, "questions": translated_questions}}
        if language != "ko":
            translated = [mask(item) for item, _ in self.translate(purpose + required, language, "ko")]
            card[language] = {"purpose": translated[:len(purpose)], "documents": translated[len(purpose):],
                              "questions": [mask(item) for item, _ in self.translate(questions, language)]}
        return card
