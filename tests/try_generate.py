"""
답변 생성 연결 테스트 (⑤)
실행: 레포 맨 위 폴더에서  python3 -m tests.try_generate
검색(②)이 아직 연결 전이라 문서는 직접 넣은 예시를 쓴다.
"""
import json
import os

from dotenv import load_dotenv

load_dotenv()

REQUIRED = ["AZURE_OPENAI_KEY", "AZURE_OPENAI_ENDPOINT", "AZURE_OPENAI_DEPLOYMENT"]
missing = [k for k in REQUIRED if not os.getenv(k)]
if missing:
    raise SystemExit(f".env 에 값이 비어 있습니다: {', '.join(missing)}")

from modules.generator import generate  # noqa: E402
from modules.masking import mask  # noqa: E402

# 예시 문서 (실제 인덱스 kfinguide-docs 필드 이름과 같게)
DOCS = [
    {
        "id": "t1", "source_id": "test-guide", "bank": "", "category": "account",
        "title": "외국인 계좌 개설 준비물",
        "content": "외국인이 국내 은행에서 계좌를 개설하려면 외국인등록증과 여권을 지참해야 한다. "
                   "근로자는 재직증명서 등 거래 목적을 확인할 수 있는 서류를 요청받을 수 있다.",
        "source_name": "테스트 문서", "source_url": "https://example.com/guide",
        "page": 1, "published": "2025-01-01",
    },
]

CASES = [
    ("정상 질문 (영어)", "What documents do I need to open a bank account?", "외국인이 은행 계좌를 개설하려면 어떤 서류가 필요한가요?", "en", DOCS),
    ("정상 질문 (한국어)", "외국인이 은행 계좌를 개설하려면 어떤 서류가 필요한가요?", "외국인이 은행 계좌를 개설하려면 어떤 서류가 필요한가요?", "ko", DOCS),
    ("문서에 없는 질문", "What is the interest rate for a savings account?", "적금 금리는 얼마인가요?", "en", DOCS),
    ("범위 밖 질문", "How do I extend my visa?", "비자를 연장하려면 어떻게 하나요?", "en", DOCS),
    ("개인정보 포함", "My passport number is M12345678. Can I open an account?", "제 여권번호는 M12345678인데 계좌를 만들 수 있나요?", "en", DOCS),
]

for name, q_original, q_ko, lang, docs in CASES:
    q_original, q_ko = mask(q_original), mask(q_ko)
    print("=" * 60)
    print(f"[{name}]  {q_original}")
    try:
        result = generate(q_original, q_ko, docs, lang)
        print(json.dumps(result, ensure_ascii=False, indent=2))
    except Exception as e:  # 연결 오류는 내용을 그대로 보여준다
        print(f"오류: {type(e).__name__}: {e}")
