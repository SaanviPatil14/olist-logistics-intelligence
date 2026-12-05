"""Phase 6: XGBoost on the same time split. Run: python src/train_xgb.py"""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder
from xgboost import XGBClassifier

sys.path.insert(0, str(Path(__file__).resolve().parent))
from train_baselines import CATEGORICAL, NUMERIC, ROOT, TOP_SHARE, load_split, score_row


def make_xgb(numeric, scale_pos_weight):
    prep = ColumnTransformer([
        ("num", SimpleImputer(strategy="median", add_indicator=True), numeric),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="missing")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=50))]),
         CATEGORICAL),
    ])
    clf = XGBClassifier(n_estimators=300, max_depth=4, learning_rate=0.05,
                        subsample=0.8, colsample_bytree=0.8, min_child_weight=20,
                        scale_pos_weight=scale_pos_weight, eval_metric="aucpr",
                        random_state=42, n_jobs=2)
    return Pipeline([("prep", prep), ("clf", clf)])


def main():
    train, test = load_split()
    y_tr, y_te = train["is_late"], test["is_late"]
    spw = (1 - y_tr.mean()) / y_tr.mean()
    rows = []
    for label, numeric in [("xgboost, no estimated_days", NUMERIC),
                           ("xgboost, with estimated_days", NUMERIC + ["estimated_days"])]:
        model = make_xgb(numeric, spw).fit(train[numeric + CATEGORICAL], y_tr)
        p = model.predict_proba(test[numeric + CATEGORICAL])[:, 1]
        cut = np.quantile(p, 1 - TOP_SHARE)
        rows.append(score_row(label, y_te, p, (p >= cut).astype(int)))

        # Top features (gain-based importance), for the version with estimated_days.
        if "estimated_days" in numeric:
            names = model.named_steps["prep"].get_feature_names_out()
            imp = pd.Series(model.named_steps["clf"].feature_importances_, index=names)
            print("Top 10 features by importance:\n", imp.nlargest(10).round(4).to_string(), "\n")

    res = pd.DataFrame(rows)
    print(res.to_string(index=False))
    res.to_csv(ROOT / "reports" / "xgb_results.csv", index=False)


if __name__ == "__main__":
    main()