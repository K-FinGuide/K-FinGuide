import re
import unicodedata


PATTERNS = tuple(re.compile(pattern, re.I) for pattern in (
    r"(?:비밀번호|암호|password|passcode|pin\s*(?:code)?|密码|密碼|mật khẩu)\s*(?:은|는|이|가|：|:|=|\bis\b|为|是|là)?\s*[^\s,;]{3,}",
    r"(?:여권번호|여권\s*번호|passport(?:\s*(?:number|no\.?|#))?|护照号码|護照號碼|số hộ chiếu|계좌\s*번호|account\s*(?:number|no\.?|#)|账号|帳號|số tài khoản)\s*(?:은|는|이|가|：|:|=|\bis\b|为|是|là)?\s*[A-Z0-9][A-Z0-9-]{4,}",
    r"(?<![\w])(?:[A-Z]\d{8}|[A-Z]\d{3}[A-Z]\d{4}|[A-Z]{2}\d{7,9})(?![\w])",
    r"(?<!\d)(?:\+?82[\s-]*(?:\(0\))?)?(?:0?1[016789]|0\d{1,2})[\s-]?\d{3,4}[\s-]?\d{4}(?!\d)",
    r"(?<!\d)\d{6}[\s-]?\d{7}(?!\d)",
    r"(?<!\d)(?:\d[ -]?){9,19}(?!\d)",
    r"[\w.+-]+@[\w.-]+\.[A-Z]{2,}",
))


def mask(text):
    text = unicodedata.normalize("NFKC", text)
    text = "".join(char for char in text if unicodedata.category(char) != "Cf")
    text = "".join(str(unicodedata.decimal(char)) if char.isdecimal() else char for char in text)
    for pattern in PATTERNS:
        text = pattern.sub("[REDACTED]", text)
    return text.strip()
