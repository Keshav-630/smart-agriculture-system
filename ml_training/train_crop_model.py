"""Train the crop recommender on datasets/crop_recommendation.csv (Kaggle "Crop Recommendation Dataset", 22 crops).

To use your own data, replace that CSV keeping the columns N,P,K,temperature,humidity,ph,rainfall,label."""
import json, sys
from pathlib import Path
import joblib, pandas as pd
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "backend"))
from models.crop_profiles import FEATURES, LABELS, RANGES_PATH
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import classification_report
from sklearn.model_selection import StratifiedKFold, cross_val_score, train_test_split

CSV = ROOT / "datasets" / "crop_recommendation.csv"
MODELS = ROOT / "backend" / "models"

def load():
    df = pd.read_csv(CSV); df.columns = [c.strip().lower() for c in df.columns]
    unknown = set(df["label"]) - set(LABELS)
    if unknown: raise SystemExit(f"Add these crops to crop_profiles.py first: {sorted(unknown)}")
    df["label"] = df["label"].map(LABELS)
    return df[FEATURES + ["label"]].dropna().drop_duplicates()

def main():
    df = load(); X, y = df[FEATURES], df["label"]
    make = lambda: RandomForestClassifier(n_estimators=200, random_state=1, n_jobs=1)
    Xtr, Xte, ytr, yte = train_test_split(X, y, test_size=.2, stratify=y, random_state=1)
    rep = classification_report(yte, make().fit(Xtr, ytr).predict(Xte), output_dict=True)
    cv = cross_val_score(make(), X, y, cv=StratifiedKFold(5, shuffle=True, random_state=1))
    clf = make().fit(X, y)
    joblib.dump(clf, MODELS / "crop_model.joblib", compress=3)
    ranges = {crop: {f: [round(float(g[f].quantile(q)), 1) for q in (.05, .95)] for f in FEATURES} for crop, g in df.groupby("label")}
    RANGES_PATH.write_text(json.dumps(ranges, indent=1))
    metrics = {"holdout_accuracy": round(rep["accuracy"], 4), "macro_precision": round(rep["macro avg"]["precision"], 4),
               "macro_recall": round(rep["macro avg"]["recall"], 4), "macro_f1": round(rep["macro avg"]["f1-score"], 4),
               "cv_accuracy_mean": round(float(cv.mean()), 4), "cv_accuracy_std": round(float(cv.std()), 4),
               "dataset": "Kaggle Crop Recommendation", "rows": len(df), "crops": int(y.nunique()),
               "importance": {f: round(float(v), 3) for f, v in sorted(zip(FEATURES, clf.feature_importances_), key=lambda t: -t[1])},
               "note": "Accuracy is measured on unseen rows of this dataset. Real fields are noisier, so expect lower accuracy in practice."}
    (MODELS / "crop_model_metrics.json").write_text(json.dumps(metrics, indent=2))
    print(json.dumps(metrics, indent=2))

if __name__ == "__main__":
    main()
