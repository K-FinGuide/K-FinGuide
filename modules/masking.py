"""
민감정보 마스킹
담당: 유지원

번역, OpenAI 등 외부 서비스로 보내기 전에 실행
로그에도 마스킹된 문장만 저장
"""
import re

_RULES = [
    # 외국인등록번호: 앞 6자리 + 뒤 7자리, 뒷자리 첫 숫자 5~8 (예: 990101-5123456)
    ("외국인등록번호", re.compile(r"(?<!\d)\d{6}\s?-?\s?[5-8]\d{6}(?!\d)")),
    # 주민등록번호: 뒷자리 첫 숫자 1~4
    ("주민등록번호", re.compile(r"(?<!\d)\d{6}\s?-?\s?[1-4]\d{6}(?!\d)")),
    # 휴대전화: 010-1234-5678, +82 10 1234 5678
    ("전화번호", re.compile(r"(?:\+82[\s-]?|(?<!\d)0)1[016789][\s-]?\d{3,4}[\s-]?\d{4}(?!\d)")),
    # 여권번호: 영문 1~2자 + 숫자 7~8자 (예: M12345678, EG1234567)
    ("여권번호", re.compile(r"(?<![A-Za-z0-9])[A-Za-z]{1,2}\d{7,8}(?![A-Za-z0-9])")),
    # 비밀번호: "비밀번호 1234", "password: 123456", "PIN 0000"
    ("비밀번호", re.compile(r"(?i)(?:비밀번호|비번|password|passcode|pin)\s*(?:은|는|이|:|=)?\s*\d{4,8}")),
]

# 계좌번호: 숫자와 하이픈 조합. 날짜(2026-11-28)를 잡지 않도록 숫자 10~16자리일 때만 계좌로 본다.
_ACCOUNT = re.compile(r"(?<![\d-])\d{2,6}(?:[\s-]\d{2,8}){1,3}(?![\d-])|(?<!\d)\d{10,16}(?!\d)")


def _mask_account(match):
    digits = re.sub(r"\D", "", match.group())
    return "[계좌번호]" if 10 <= len(digits) <= 16 else match.group()


_ACCOUNT_WORDS = re.compile(r"(?i)(계좌|통장|account|账户|账号|tài khoản)")


def _label_for(label, match, text):
    """하이픈 없는 13자리 숫자는 등록번호와 계좌번호를 구분할 수 없다.
    바로 앞 15자 안에 '계좌', 'account' 같은 단어가 있으면 계좌번호로 본다."""
    if label in ("외국인등록번호", "주민등록번호") and re.fullmatch(r"\d{13}", match.group()):
        if _ACCOUNT_WORDS.search(text[max(0, match.start() - 15):match.start()]):
            return "[계좌번호]"
    return f"[{label}]"


def mask(text):
    """민감정보를 [항목명] 으로 바꾼 문장을 돌려준다."""
    if not text:
        return text
    for label, pattern in _RULES:
        text = pattern.sub(lambda m, t=text, l=label: _label_for(l, m, t), text)
    return _ACCOUNT.sub(_mask_account, text)


def detect(text):
    """마스킹된 항목 이름 목록을 돌려준다. 관리자 로그, 테스트용."""
    return re.findall(r"\[(외국인등록번호|주민등록번호|전화번호|여권번호|비밀번호|계좌번호)\]", mask(text))
