"""
답변 분류 
담당: 곽태연
"""
import os, requests
URL = os.getenv("CLASSIFIER_ENDPOINT_URL")
KEY = os.getenv("CLASSIFIER_ENDPOINT_KEY")
THRESHOLD = float(os.getenv("CLASSIFIER_THRESHOLD", "0.6"))
SEARCHABLE = {"account", "savings", "remittance"}

def classify(text_ko: str) -> dict:
    fallback = {"category": None, "confidence": 0.0, "use_filter": False, "is_other": False}
    try:
        r = requests.post(URL, json={"texts": [text_ko]},
                          headers={"Authorization": f"Bearer {KEY}"}, timeout=5)
        r.raise_for_status()
        res = r.json()[0]
    except Exception as e:
        print(f"[classifier] 분류 실패, 필터 없이 검색: {e}")
        return fallback                                
    label, conf = res["category"], float(res["confidence"])
    ok = conf >= THRESHOLD
    return {"category": label, "confidence": conf,
            "use_filter": ok and label in SEARCHABLE, "is_other": ok and label == "other"}