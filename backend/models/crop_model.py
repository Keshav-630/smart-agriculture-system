import json, joblib
import pandas as pd
import config
from models.crop_profiles import PROFILES, FEATURES, MODELLED, fit_score

LABEL = {"rainfall": ("rainfall", " mm"), "humidity": ("humidity", "%"), "k": ("potassium", " kg/ha"), "p": ("phosphorus", " kg/ha"),
         "n": ("nitrogen", " kg/ha"), "temperature": ("temperature", "°C"), "ph": ("soil pH", "")}
_clf = None
def _model():
    global _clf
    if _clf is None:
        if not config.MODEL_PATH.exists():
            import subprocess, sys
            subprocess.run([sys.executable, str(config.ROOT / "ml_training" / "train_crop_model.py")], check=True)
        _clf = joblib.load(config.MODEL_PATH)
    return _clf

def metrics():
    p = config.MODEL_PATH.with_name("crop_model_metrics.json")
    return json.loads(p.read_text()) if p.exists() else {}

def explain(crop, x):
    """How each input compares with the range this crop was grown in, most influential input first."""
    out = []
    for f in metrics().get("importance", dict.fromkeys(FEATURES)):
        if f not in PROFILES[crop]: continue
        lo, hi = PROFILES[crop][f]; label, unit = LABEL[f]; ok = lo <= x[f] <= hi
        out.append({"key": f, "ok": ok, "label": label, "value": x[f], "range": [lo, hi],
                    "text": f"{label[0].upper()}{label[1:]} {x[f]:g}{unit} is {'inside' if ok else 'below' if x[f] < lo else 'above'} {lo:g}-{hi:g}{unit}"})
    return out

def recommend(reading, top=5):
    """Rank the 22 modelled crops. Suitability = 50% RandomForest probability + 50% fit to the crop's observed ranges.
    It is a relative index for comparing crops, not a yield guarantee."""
    x = {f: reading[f] for f in FEATURES}; clf = _model()
    proba = dict(zip(clf.classes_, clf.predict_proba(pd.DataFrame([x])[FEATURES])[0]))
    ranked = sorted(((c, .5 * proba[c] + .5 * fit_score(c, x)) for c in MODELLED), key=lambda t: -t[1])
    every = [{"crop": c, "icon": PROFILES[c]["icon"], "score": round(s * 100), "model": round(proba[c] * 100), "fit": round(fit_score(c, x) * 100)} for c, s in ranked]
    return {"best": every[0], "alternatives": every[1:top], "all": every, "reasons": explain(every[0]["crop"], x), "model_metrics": metrics()}
