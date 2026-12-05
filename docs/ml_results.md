# ML Results: Late-Delivery Prediction

Target: is_late (calendar-day rule), delivered orders with a delivery date, purchased 2017-01 to 2018-08.
Split by purchase date: train 2017-01 to 2018-03 (64,053 orders, 7.98% late);
test 2018-04 to 2018-08 (32,150 orders, 4.42% late). Random-guess PR-AUC = 0.0442.
Flagging rule: top 10% of test orders by score (3,215 orders), chosen without test labels.

| Model | PR-AUC | ROC-AUC | Precision | Recall |
|---|---|---|---|---|
| Always on time | 0.0442 | 0.500 | 0 | 0 |
| Cross-state rule | 0.0445 | 0.503 | 0.0446 | 0.606 |
| Logistic regression, no estimated_days | 0.0645 | 0.592 | 0.0756 | 0.171 |
| Logistic regression, with estimated_days | 0.0972 | 0.716 | 0.1170 | 0.265 |
| XGBoost, no estimated_days | 0.0577 | 0.563 | 0.0650 | 0.147 |
| XGBoost, with estimated_days | 0.0845 | 0.675 | 0.1023 | 0.232 |

## Findings
- Order attributes known at purchase give weak prediction: 1.3 to 1.5 times random without
  estimated_days, about 2.2 times with it.
- XGBoost (fixed, untuned parameters) did not beat logistic regression.
- Geography features dominate XGBoost importance (customer state, same_state, seller state).
- About 9 in 10 flagged orders are on time (precision 0.076 to 0.117).

## Limitations
- Spike-month lateness (2017-11, 2017-12, 2018-02, 2018-03) looks system-wide and is not
  captured by order attributes.
- Test period is calmer than training (4.42% vs 7.98% late).
- estimated_days: timing of the estimate is unverified; for SP-to-SP orders its median fell from
  about 17 days (2017Q3 to 2018Q2) to 10.07 (2018Q3, test only). Treat the 0.0972 as an upper bound.
- Population is conditioned on delivery: the model answers "if delivered, will it be late?".
- Hyperparameters were not tuned; no cross-validation across time was done.