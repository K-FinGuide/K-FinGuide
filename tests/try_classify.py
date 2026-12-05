"""
질문 분류 연결 테스트 (①)
실행: 레포 맨 위 폴더에서  python -m tests.try_classify
"""
import os

from dotenv import load_dotenv

load_dotenv()

REQUIRED = ["CLASSIFIER_ENDPOINT_URL", "CLASSIFIER_ENDPOINT_KEY"]
missing = [k for k in REQUIRED if not os.getenv(k)]
if missing:
    raise SystemExit(f".env 에 값이 비어 있습니다: {', '.join(missing)}")

from modules.classifier import classify  # noqa: E402

QUESTIONS = [
    "외국인등록증 없이 통장 만들 수 있나요?",
    "외국인도 적금 들 수 있어요?",
    "베트남으로 돈 보낼 때 수수료 얼마예요?",
    "비자 연장 어떻게 해요?",
]

for q in QUESTIONS:
    print(q, "→", classify(q))