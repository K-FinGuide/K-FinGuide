from datetime import date
from time import monotonic
from urllib.parse import urlsplit

from modules.azure import ServiceError
from modules.classifier import LABELS, THRESHOLD, normalize_predictions
from modules.masking import mask


MESSAGES = {
    "ko": ("공식 자료에서 충분한 근거를 찾지 못했습니다. 해당 은행에 확인해 주세요.",
           "계좌 개설, 예·적금, 해외송금 질문을 지원합니다.",
           "질문의 금융 업무와 궁금한 점을 조금 더 구체적으로 입력해 주세요.",
           "AI 안내는 참고용입니다. 실제 거래 조건과 가입 가능 여부는 해당 금융기관에 확인하세요."),
    "en": ("There is insufficient evidence in the official sources. Please check with your bank.",
           "This service covers bank account opening, savings and deposits, and overseas remittances.",
           "Please specify the banking service and what you want to know.",
           "AI guidance is for reference. Confirm transaction terms and eligibility with the financial institution."),
    "zh-Hans": ("官方资料中的依据不足，请向银行确认。",
                "本服务支持开户、储蓄与存款及海外汇款问题。",
                "请具体说明您想了解的银行业务和问题。",
                "AI信息仅供参考。交易条件和办理资格请向金融机构确认。"),
    "vi": ("Tài liệu chính thức chưa cung cấp đủ căn cứ. Vui lòng xác nhận với ngân hàng.",
           "Dịch vụ hỗ trợ mở tài khoản, tiết kiệm và chuyển tiền quốc tế.",
           "Vui lòng nêu cụ thể dịch vụ ngân hàng và điều bạn muốn biết.",
           "Thông tin AI chỉ để tham khảo. Hãy xác nhận điều kiện giao dịch và đăng ký với ngân hàng."),
    "ru": ("В официальных источниках недостаточно информации. Уточните в банке.",
           "Сервис отвечает на вопросы об открытии счёта, вкладах и международных переводах.",
           "Уточните, какая банковская услуга вас интересует и что вы хотите узнать.",
           "Информация ИИ носит справочный характер. Условия операций и возможность получения услуги уточняйте в финансовой организации."),
}
STATUSES = {"no_evidence": 0, "out_of_scope": 1, "needs_clarification": 2}


class Pipeline:
    def __init__(self, services, classify):
        self.services = services
        self.classify = classify

    def answer(self, question, selected_language, version):
        started = monotonic()
        korean, detected = self.services.translate([question], "ko")[0]
        korean = mask(korean)
        language = selected_language or detected
        predictions = []
        labels = []

        def result(status, claims=None, sources=None):
            messages = MESSAGES.get(language)
            if messages is None:
                messages = [text for text, _ in self.services.translate(
                    list(MESSAGES["en"]), language, "en")]
            claims = claims or []
            return {
                "status": status, "language": language, "detected_language": detected,
                "version": version,
                "answer": "\n".join(item["text"] for item in claims) if claims else messages[STATUSES[status]],
                "claims": claims, "sources": sources or [], "classification": predictions,
                "disclaimer": messages[3], "latency_ms": round((monotonic() - started) * 1000),
            }

        if version == "B":
            try:
                predictions = normalize_predictions(self.classify(korean))
            except Exception:
                raise ServiceError("classifier") from None
            labels = [item["label"] for item in predictions
                      if item["label"] in LABELS and item["confidence"] >= THRESHOLD]
            if not labels:
                outside = any(item["label"] == "other" and item["confidence"] >= THRESHOLD
                              for item in predictions)
                return result("out_of_scope" if outside else "needs_clarification")

        docs = {}
        # Run one query per accepted type so one side of a compound question cannot fill all slots.
        for group in ([label] for label in labels) if labels else [None]:
            found = []
            for row in self.services.search(korean, group):
                document = search_document(row)
                if document:
                    found.append(document)
            if group and not found:
                return result("no_evidence")
            for document in found[:2 if labels else 6]:
                docs[document["id"]] = document
        if not docs:
            return result("no_evidence")

        output = self.services.generate(question, language, list(docs.values()))
        status = output.get("status")
        if status in ("no_evidence", "out_of_scope"):
            return result(status)
        claims = validate_claims(output, docs)
        cited = dict.fromkeys(key for claim in claims for key in claim["source_ids"])
        if labels and set(labels) - {docs[key]["category"] for key in cited}:
            return result("no_evidence")
        if not claims or not self.services.grounded(claims, [docs[key] for key in cited], language):
            return result("no_evidence")
        sources = [{key: value for key, value in docs[doc_id].items() if key != "content"} for doc_id in cited]
        return result("answered", claims, sources)


def search_document(row):
    fields = ("id", "document_id", "title", "url", "collected_at", "category", "content")
    if not isinstance(row, dict) or any(not isinstance(row.get(key), str) or not row[key].strip() for key in fields):
        return None
    try:
        url = urlsplit(row["url"])
        date.fromisoformat(row["collected_at"])
        if url.scheme != "https" or not url.hostname or url.username or row["category"] not in LABELS:
            return None
    except ValueError:
        return None
    return {**{key: row[key] for key in fields}, "bank": row.get("bank"), "content": row["content"][:1800]}


def validate_claims(output, docs):
    claims = output.get("claims")
    if output.get("status") != "answered" or not isinstance(claims, list) or not 1 <= len(claims) <= 6:
        return []
    validated = []
    for claim in claims:
        if not isinstance(claim, dict):
            return []
        text = claim.get("text")
        ids = claim.get("source_ids")
        if (not isinstance(text, str) or not 1 <= len(text.strip()) <= 400
                or not isinstance(ids, list) or not ids
                or any(not isinstance(key, str) or key not in docs for key in ids)):
            return []
        validated.append({"text": mask(text), "source_ids": list(dict.fromkeys(ids))})
    return validated
