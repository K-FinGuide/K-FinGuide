"""
답변 생성 프롬프트 실제 모델 테스트 (⑤)
실행: 레포 맨 위 폴더에서  python3 -m tests.try_prompt

검색·번역 없이 예시 문서를 직접 넣어서 modules/prompts.py의 프롬프트를 시험한다.
.env에 AZURE_OPENAI_ENDPOINT, AZURE_OPENAI_KEY, AZURE_OPENAI_DEPLOYMENT만 있으면 된다.
"""
from dotenv import load_dotenv

load_dotenv()

from modules.azure import Azure, ServiceError  # noqa: E402
from modules.masking import mask  # noqa: E402
from modules.pipeline import validate_claims  # noqa: E402

client = Azure(required=("AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_KEY", "AZURE_OPENAI_DEPLOYMENT"))

# 예시 문서 (테스트용, 실제 은행 정보 아님)
DOCS = {
    "acc-1": {"id": "acc-1", "title": "외국인 계좌 개설 준비물", "bank": "", "category": "account",
              "content": "외국인이 국내 은행에서 계좌를 개설하려면 외국인등록증과 여권을 지참해야 한다. "
                         "근로자는 재직증명서 등 거래 목적을 확인할 수 있는 서류를 요청받을 수 있다."},
    "rem-1": {"id": "rem-1", "title": "해외송금 신청 방법", "bank": "테스트은행", "category": "remittance",
              "content": "테스트은행의 해외송금은 영업점 또는 모바일 앱에서 신청할 수 있다. "
                         "처음 송금할 때는 영업점에서 해외송금 지정 거래 등록이 필요하다."},
}

# 같은 질문, 5개 언어 (언어 간 일관성 확인)
SAME_QUESTION = {
    "ko": "외국인이 은행 계좌를 개설하려면 어떤 서류가 필요한가요?",
    "en": "What documents does a foreigner need to open a bank account?",
    "zh-Hans": "外国人开设银行账户需要哪些材料？",
    "vi": "Người nước ngoài cần giấy tờ gì để mở tài khoản ngân hàng?",
    "ru": "Какие документы нужны иностранцу, чтобы открыть банковский счёт?",
}

OTHER_CASES = [
    ("문서에 없는 질문", "en", "What is the interest rate for a savings account?", ["acc-1"]),
    ("범위 밖 질문", "en", "How do I extend my visa?", ["acc-1"]),
    ("개인정보 포함", "en", "My passport number is M12345678. Can I open an account?", ["acc-1"]),
    ("은행 정보가 있는 문서", "vi", "Tôi muốn chuyển tiền về Việt Nam. Làm thế nào?", ["rem-1"]),
    ("여러 문서", "ko", "계좌를 만들고 해외송금도 하고 싶어요. 어떻게 하나요?", ["acc-1", "rem-1"]),
]


def run(name, language, question, doc_ids):
    docs = {key: DOCS[key] for key in doc_ids}
    masked = mask(question)
    print("=" * 70)
    print(f"[{name}] ({language}) {masked}")
    try:
        output = client.generate(masked, language, list(docs.values()))
    except ServiceError as e:
        print(f"  오류: {e.service} {e.status or ''}")
        return None
    status = output.get("status")
    claims = validate_claims(output, docs) if status == "answered" else []
    print(f"  status: {status}")
    if status == "answered" and not claims:
        print("  ※ 백엔드 형식 검사 실패: 답변이 '근거 없음'으로 처리됩니다")
        print(f"  원본 출력: {output}")
    for claim in claims:
        print(f"  - {claim['text']}  {claim['source_ids']}")
    return {"status": status, "count": len(claims),
            "sources": sorted({key for claim in claims for key in claim["source_ids"]})}


print("\n### 1. 언어 간 일관성 (같은 질문, 5개 언어)")
summary = {language: run("같은 질문", language, question, ["acc-1"])
           for language, question in SAME_QUESTION.items()}

print("\n### 2. 기타 경우")
for case in OTHER_CASES:
    run(*case)

print("\n### 언어별 비교")
print(f"{'언어':<8}{'status':<14}{'문장 수':<8}출처")
for language, row in summary.items():
    if row:
        print(f"{language:<8}{row['status']:<14}{row['count']:<8}{row['sources']}")
counts = {row["count"] for row in summary.values() if row}
print("→ 문장 수가 모두 같음" if len(counts) == 1 else "→ 언어마다 문장 수가 다름: 답변 내용을 직접 비교해 보세요")
