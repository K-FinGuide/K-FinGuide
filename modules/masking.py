"""
민감정보 마스킹 (WEB-003)
담당: 유지원

번역, OpenAI 등 외부 서비스로 보내기 전에 실행하고, 로그에도 마스킹된 문장만 저장한다.
가린 자리에는 [PASSPORT_NUMBER]처럼 항목 이름을 남겨서, AI가 개인정보 없이도 질문 의도를 이해하게 한다.
표시는 영어 대문자로 쓴다. 한글 표시가 외국어 문장에 섞이면 번역기가 언어를 한국어로 잘못 감지할 수 있기 때문이다.
"""
import re
import unicodedata

# 항목 → 마스킹 표시
TOKENS = {
    "비밀번호": "[PASSWORD]",
    "이메일": "[EMAIL]",
    "여권번호": "[PASSPORT_NUMBER]",
    "계좌번호": "[ACCOUNT_NUMBER]",
    "외국인등록번호": "[ALIEN_REGISTRATION_NUMBER]",
    "주민등록번호": "[RESIDENT_REGISTRATION_NUMBER]",
    "전화번호": "[PHONE_NUMBER]",
}
_LABEL_OF = {token: label for label, token in TOKENS.items()}

# 마스킹 표시를 찾는 패턴. 검색어 정리, 빈 질문 검사, 테스트에서 쓴다.
MASK_TOKEN = re.compile("|".join(re.escape(token) for token in TOKENS.values()))

# 조사·구분자: "비밀번호는", "password is", "密码是", "mật khẩu là"
_SEP = r"\s*(?:은|는|이|가|：|:|=|\bis\b|为|是|là)\s*"

_PASSWORD_WORDS = (r"(?:비밀번호|비번|암호|(?<![a-z])(?:password|passcode|pin(?:\s*code)?)(?![a-z])"
                   r"|密码|密碼|mật\s*khẩu)")
_PASSPORT_WORDS = (r"(?:여권\s*번호|(?<![a-z])passport(?:\s*(?:number|no\.?|#))?(?![a-z])"
                   r"|护照号码|護照號碼|số\s*hộ\s*chiếu)")
_ACCOUNT_WORDS = (r"(?:계좌\s*번호|(?<![a-z])account\s*(?:number|no\.?|#)"
                  r"|账号|帳號|số\s*tài\s*khoản)")

# 순서가 중요하다. 구체적인 패턴을 먼저 바꿔야 넓은 패턴(계좌번호)이 다른 번호를 잘못 잡지 않는다.
_RULES = [
    # 비밀번호: 구분자 뒤 값(영문·숫자 포함) 또는 숫자가 든 값. "비밀번호가 기억이 안 나요"는 가리지 않는다.
    ("비밀번호", re.compile(_PASSWORD_WORDS + r"(?:" + _SEP + r"(?=[^\s,;]*[a-z0-9])[^\s,;]{3,}"
                             r"|\s*(?=[^\s,;]*\d)[^\s,;]{3,})", re.I)),
    ("이메일", re.compile(r"[\w.+-]+@[\w-]+(?:\.[\w-]+)+", re.I)),
    # "여권번호 M1234...", "passport number is ..."처럼 단어 뒤에 오는 번호 (숫자가 있어야 함)
    ("여권번호", re.compile(_PASSPORT_WORDS + r"(?:" + _SEP + r"|\s*)(?=[a-z0-9-]*\d)[a-z0-9][a-z0-9-]{4,}", re.I)),
    ("계좌번호", re.compile(_ACCOUNT_WORDS + r"(?:" + _SEP + r"|\s*)\d[\d -]{4,}\d", re.I)),
    # 외국인등록번호: 뒷자리 첫 숫자 5~8 (예: 990101-5123456)
    ("외국인등록번호", re.compile(r"(?<!\d)\d{6}[\s-]?[5-8]\d{6}(?!\d)")),
    # 주민등록번호: 뒷자리 첫 숫자 1~4
    ("주민등록번호", re.compile(r"(?<!\d)\d{6}[\s-]?[1-4]\d{6}(?!\d)")),
    # 전화번호: 010-1234-5678, +82 10 1234 5678, 02-123-4567
    ("전화번호", re.compile(r"(?<!\d)(?:\+?82[\s-]*(?:\(0\))?)?(?:0?1[016789]|0\d{1,2})[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)")),
    # 여권번호 형식만 있는 경우: M12345678, EG1234567, M123A4567
    ("여권번호", re.compile(r"(?<![\w])(?:[a-z]{1,2}\d{7,9}|[a-z]\d{3}[a-z]\d{4})(?![\w])", re.I)),
]

# 계좌번호(단어 없이 번호만): 날짜(2026-11-28)를 잡지 않도록 숫자가 10~19자리일 때만 계좌로 본다.
_ACCOUNT = re.compile(r"(?<![\d-])\d(?:[\s-]?\d){9,18}(?![\d-])")
_ACCOUNT_CONTEXT = re.compile(r"(계좌|통장|account|账户|账号|帳號|tài\s*khoản)", re.I)


def _normalize(text):
    """전각 숫자(０１０), 눈에 안 보이는 문자, 다른 문자 체계의 숫자로 마스킹을 피하는 것을 막는다."""
    text = unicodedata.normalize("NFKC", text)
    text = "".join(ch for ch in text if unicodedata.category(ch) != "Cf")
    return "".join(str(unicodedata.decimal(ch)) if ch.isdecimal() else ch for ch in text)


def _replace(label, original):
    def sub(match):
        # 하이픈 없는 13자리 숫자는 등록번호와 계좌번호를 구분할 수 없다.
        # 바로 앞 15자 안에 '계좌', 'account' 같은 단어가 있으면 계좌번호로 본다.
        if label in ("외국인등록번호", "주민등록번호") and re.fullmatch(r"\d{13}", match.group()):
            if _ACCOUNT_CONTEXT.search(original[max(0, match.start() - 15):match.start()]):
                return TOKENS["계좌번호"]
        return TOKENS[label]
    return sub


def mask(text):
    """민감정보를 [PASSPORT_NUMBER] 같은 항목 표시로 바꾼 문장을 돌려준다."""
    if not text:
        return text or ""
    text = _normalize(text)
    for label, pattern in _RULES:
        text = pattern.sub(_replace(label, text), text)
    return _ACCOUNT.sub(TOKENS["계좌번호"], text).strip()


def strip_masks(text):
    """마스킹 표시를 지운 문장. 검색어를 만들거나 질문이 비었는지 볼 때 쓴다."""
    return MASK_TOKEN.sub(" ", text or "")


def detect(text):
    """마스킹된 항목 이름(한국어) 목록. 관리자 로그, 테스트용."""
    return [_LABEL_OF[token] for token in MASK_TOKEN.findall(mask(text))]
