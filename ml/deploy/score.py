import os, json, joblib
def init():
    global model
    for root, _, files in os.walk(os.environ["AZUREML_MODEL_DIR"]):
        if "model.joblib" in files:
            model = joblib.load(os.path.join(root, "model.joblib"))
def run(raw_data):
    data = json.loads(raw_data)
    texts = data.get("texts") or [data["text"]]
    out = []
    for p in model.predict_proba(texts):
        i = int(p.argmax())
        out.append({"category": str(model.classes_[i]), "confidence": round(float(p[i]), 4)})
    return out