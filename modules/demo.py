import re

from modules.languages import SUPPORTED_LANGUAGES


# Fixture text for integration checks. It carries no real banking terms or fees.
FIXTURES = {
    "account": ("계좌 개설", "account opening", "开户",
                ("이 시연 문서는 계좌 개설 준비 항목 A를 표시합니다.",
                 "This demo document lists account opening checklist item A.",
                 "此演示文件列出了开户清单项目 A。")),
    "savings": ("예 적금", "savings deposit", "存款",
                ("이 시연 문서는 저축 확인 항목 B를 표시합니다.",
                 "This demo document lists savings checklist item B.",
                 "此演示文件列出了存款清单项目 B。")),
    "remittance": ("해외 송금", "remittance transfer", "汇款",
                   ("이 시연 문서는 해외송금 확인 항목 C를 표시합니다.",
                    "This demo document lists remittance checklist item C.",
                    "此演示文件列出了汇款清单项目 C。")),
}

# Additional synthetic fixtures; these do not translate real banking information.
DEMO_TERMS = {
    "vi": {"account": ("tài khoản",), "savings": ("tiết kiệm", "tiền gửi"),
           "remittance": ("chuyển tiền",)},
    "ru": {"account": ("счёт", "счет"), "savings": ("вклад", "сбережен"),
           "remittance": ("перевод",)},
}
DEMO_PURPOSES = {
    "vi": {"account": "mở tài khoản", "savings": "tiết kiệm", "remittance": "chuyển tiền quốc tế"},
    "ru": {"account": "открытие счёта", "savings": "вклады", "remittance": "международный перевод"},
}
DEMO_ANSWERS = {
    "vi": {
        "account": "Tài liệu minh họa này liệt kê mục A trong danh sách mở tài khoản.",
        "savings": "Tài liệu minh họa này liệt kê mục B trong danh sách tiết kiệm.",
        "remittance": "Tài liệu minh họa này liệt kê mục C trong danh sách chuyển tiền quốc tế.",
    },
    "ru": {
        "account": "В этом демонстрационном документе указан пункт A списка для открытия счёта.",
        "savings": "В этом демонстрационном документе указан пункт B списка для вкладов.",
        "remittance": "В этом демонстрационном документе указан пункт C списка для международного перевода.",
    },
}


def answer_text(document_id, language):
    if language in DEMO_ANSWERS:
        return DEMO_ANSWERS[language][document_id]
    index = {"ko": 0, "en": 1, "zh-Hans": 2}.get(language, 1)
    return FIXTURES[document_id][3][index]


def purpose_text(document_id, language):
    if language in DEMO_PURPOSES:
        return DEMO_PURPOSES[language][document_id]
    index = {"ko": 0, "en": 1, "zh-Hans": 2}.get(language, 1)
    return FIXTURES[document_id][index]


def match(text, words):
    return any(word in text.lower() for word in words.split() if len(word) > 1)


def classify(question):
    hits = [{"label": label, "confidence": 0.95, "keywords": korean.split()}
            for label, (korean, _, _, _) in FIXTURES.items() if match(question, korean)]
    if hits:
        return hits
    confidence = 0.95 if "비자" in question else 0.35
    return [{"label": "other", "confidence": confidence, "keywords": []}]


class Demo:
    def translate(self, texts, target, source=None):
        rows = []
        for text in texts:
            language = source or ("ko" if re.search("[가-힣]", text) else
                                  "zh-Hans" if re.search("[一-龥]", text) else
                                  "ru" if re.search("[А-Яа-яЁё]", text) else
                                  "vi" if re.search("[ăâđêôơưẠ-ỹ]", text, re.I) else "en")
            if language != target and target in SUPPORTED_LANGUAGES:
                labels = []
                for label, (ko, en, zh, _) in FIXTURES.items():
                    terms = DEMO_TERMS.get(language, {}).get(label, ())
                    if match(text, ko + " " + en + " " + zh) or any(term in text.lower() for term in terms):
                        labels.append(label)
                translated = [purpose_text(label, target) for label in labels]
                if target == "ko" and (match(text, "visa 签证") or "thị thực" in text.lower() or "виз" in text.lower()):
                    translated.append("비자")
                text = " ".join(translated) or (f"미확인 {text}" if target == "ko" else text)
            rows.append((text, language))
        return rows

    def search(self, question, labels):
        return [{"id": label, "document_id": label, "title": "샘플 · " + data[0],
                 "url": "https://example.invalid/" + label, "collected_at": "2026-11-28",
                 "content": data[3][0], "category": label, "bank": None}
                for label, data in FIXTURES.items()
                if (not labels or label in labels) and match(question, data[0])]

    def generate(self, question, language, documents):
        if "비자" in question and classify(question)[0]["label"] not in FIXTURES:
            return {"status": "out_of_scope", "claims": []}
        return {"status": "answered", "claims": [
            {"text": answer_text(item["id"], language), "source_ids": [item["id"]]} for item in documents
        ]}

    def grounded(self, claims, documents, language):
        return all(any(item["text"] == answer_text(item["source_ids"][0], language)
                       for language in SUPPORTED_LANGUAGES) for item in claims)

    def card(self, turns, language):
        labels = list(dict.fromkeys(source["category"] for turn in turns for source in turn["sources"]))
        questions = [turn["question"] for turn in turns]
        korean = [item for item, _ in self.translate(questions, "ko")]
        card = {"ko": {"purpose": [FIXTURES[label][0] for label in labels],
                       "documents": [], "questions": korean}}
        if language != "ko":
            card[language] = {"purpose": [purpose_text(label, language) for label in labels],
                              "documents": [], "questions": [item for item, _ in self.translate(questions, language)]}
        return card
