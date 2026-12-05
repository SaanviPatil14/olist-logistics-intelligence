"""Phase 6: baselines on a time-based split. No tuning on the test set.

Run from project root (venv active):  python src/train_baselines.py
Needs data/processed/features.csv (python src/build_features.py).
"""
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_score, recall_score, roc_auc_score
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import OneHotEncoder, StandardScaler

ROOT = Path(__file__).resolve().parents[1]
SPLIT_DATE = pd.Timestamp("2018-04-01")   # Option A: test = 2018-04 to 2018-08
TOP_SHARE = 0.10                          # flag the 10% highest-risk orders

NUMERIC = ["same_state", "multi_seller_state", "n_items", "n_sellers", "items_price",
           "items_freight", "order_weight_g", "purchase_weekday", "purchase_hour"]
CATEGORICAL = ["customer_state", "seller_state", "main_category"]


def load_split():
    df = pd.read_csv(ROOT / "data" / "processed" / "features.csv",
                     parse_dates=["order_purchase_timestamp"])
    df["multi_seller_state"] = df["multi_seller_state"].astype(int)
    train = df[df["order_purchase_timestamp"] < SPLIT_DATE]
    test = df[df["order_purchase_timestamp"] >= SPLIT_DATE]
    assert len(train) + len(test) == 96203
    # Expected sizes come from the Step 3.2 monthly table (my arithmetic).
    assert len(test) == 32150 and int(test["is_late"].sum()) == 1421, "split differs from plan"
    return train, test


def make_model(numeric):
    # Imputers and scalers are fitted inside the pipeline on TRAIN data only.
    prep = ColumnTransformer([
        ("num", Pipeline([("impute", SimpleImputer(strategy="median", add_indicator=True)),
                          ("scale", StandardScaler())]), numeric),
        ("cat", Pipeline([("impute", SimpleImputer(strategy="constant", fill_value="missing")),
                          ("onehot", OneHotEncoder(handle_unknown="ignore", min_frequency=50))]),
         CATEGORICAL),
    ])
    return Pipeline([("prep", prep),
                     ("clf", LogisticRegression(max_iter=1000, class_weight="balanced"))])


def score_row(name, y, score, pred):
    return {"model": name,
            "PR_AUC": round(average_precision_score(y, score), 4),
            "ROC_AUC": round(roc_auc_score(y, score), 4),
            "precision": round(precision_score(y, pred, zero_division=0), 4),
            "recall": round(recall_score(y, pred, zero_division=0), 4),
            "orders_flagged": int(pred.sum())}


def main():
    train, test = load_split()
    y_tr, y_te = train["is_late"], test["is_late"]
    print(f"train {len(train)} (late {y_tr.mean():.2%}) | test {len(test)} (late {y_te.mean():.2%})")
    print(f"random-guess PR-AUC equals the test late rate: {y_te.mean():.4f}\n")

    rows = []
    # 1) Always on time.
    rows.append(score_row("always on time", y_te, np.zeros(len(test)), np.zeros(len(test), int)))

    # 2) Cross-state rule (multi-state orders count as cross-state).
    cross = (test["same_state"].fillna(0) == 0).astype(int)
    rows.append(score_row("rule: cross-state", y_te, cross.to_numpy(), cross.to_numpy()))

    # 3 and 4) Logistic regression without / with estimated_days.
    for label, numeric in [("logreg, no estimated_days", NUMERIC),
                           ("logreg, with estimated_days", NUMERIC + ["estimated_days"])]:
        model = make_model(numeric).fit(train[numeric + CATEGORICAL], y_tr)
        p = model.predict_proba(test[numeric + CATEGORICAL])[:, 1]
        cut = np.quantile(p, 1 - TOP_SHARE)       # uses scores only, not test labels
        rows.append(score_row(label, y_te, p, (p >= cut).astype(int)))

    res = pd.DataFrame(rows)
    print(res.to_string(index=False))
    res.to_csv(ROOT / "reports" / "baseline_results.csv", index=False)


if __name__ == "__main__":
    main()