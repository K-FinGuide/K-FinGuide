from math import isfinite


LABELS = ("account", "savings", "remittance")
THRESHOLD = 0.8


def normalize_predictions(value):
    """Accept the team's multi-label API and validate before building any filter."""
    if not isinstance(value, list) or len(value) > len(LABELS) + 1:
        raise ValueError("Expected a list of classification results")
    seen = set()
    predictions = []
    for item in value:
        label = item["label"]
        score = item["confidence"]
        terms = item["keywords"]
        if label not in (*LABELS, "other") or label in seen:
            raise ValueError("Invalid or duplicate label")
        if type(score) not in (float, int) or not isfinite(score) or not 0 <= score <= 1:
            raise ValueError("Invalid confidence")
        if not isinstance(terms, list) or any(not isinstance(term, str) for term in terms):
            raise ValueError("Invalid keywords")
        seen.add(label)
        predictions.append({"label": label, "confidence": score, "keywords": terms[:5]})
    return sorted(predictions, key=lambda item: item["confidence"], reverse=True)
