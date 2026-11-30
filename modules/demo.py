import re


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
                                  "zh-Hans" if re.search("[一-龥]", text) else "en")
            if target == "ko" and language != "ko":
                lexicon = [(ko, en, zh) for ko, en, zh, _ in FIXTURES.values()]
                labels = [ko for ko, en, zh in lexicon if match(text, en + " " + zh)]
                if match(text, "visa 签证"):
                    labels.append("비자")
                text = " ".join(labels) or f"미확인 {text}"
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
        index = {"ko": 0, "en": 1, "zh-Hans": 2}.get(language, 1)
        return {"status": "answered", "claims": [
            {"text": FIXTURES[item["id"]][3][index], "source_ids": [item["id"]]} for item in documents
        ]}

    def grounded(self, claims, documents, language):
        return all(item["text"] in FIXTURES[item["source_ids"][0]][3] for item in claims)

    def card(self, turns, language):
        index = {"ko": 0, "en": 1, "zh-Hans": 2}.get(language, 1)
        labels = list(dict.fromkeys(source["category"] for turn in turns for source in turn["sources"]))
        questions = [turn["question"] for turn in turns]
        korean = [item for item, _ in self.translate(questions, "ko")]
        card = {"ko": {"purpose": [FIXTURES[label][0] for label in labels],
                       "documents": [], "questions": korean}}
        if language != "ko":
            card[language] = {"purpose": [FIXTURES[label][index] for label in labels],
                              "documents": [], "questions": questions}
        return card
