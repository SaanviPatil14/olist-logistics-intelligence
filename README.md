# E-commerce Operations & Logistics Intelligence

Analysis of ~100,000 Olist (Brazil) e-commerce orders: where deliveries run late, which stage causes the delay, and whether lateness can be predicted at purchase time.

**Tools:** Python (pandas, scikit-learn, XGBoost), PostgreSQL, Power BI, Git.

## Key results

Population: 96,203 delivered orders with a delivery date, purchased 2017-01 to 2018-08.

- **6.79% of orders (6,531) arrived later than promised.** Lateness comes in spikes: Nov 2017, Feb 2018 and Mar 2018 reach 12-19%, while most months are 1-7%.
- **Late orders lose their time in carrier transit:** median 26.20 days vs 6.95 for on-time orders.
- **Late orders get much worse reviews:** mean 2.27 vs 4.29; 53.76% one-star vs 6.60% (association, not proven cause).
- **RJ is the standout:** 12.1% late and 22.9% of all late orders from 12.8% of orders.
- **Raw seller late rates mislead:** 3 of the 10 worst sellers had 0-6.5% late outside the spike months.
- **Prediction from order data is weak:** PR-AUC 0.0645 (0.0972 with the delivery estimate, whose timing is unverified) vs 0.0442 for random guessing.

![Overview](reports/dashboard/Overview.png)

Full write-up with all findings, recommendations and limitations: [docs/final_report.md](docs/final_report.md)

## Data quality work

- A naive join of orders, items and payments inflated payment value by 27.9%. Child tables are aggregated before joining.
- Illogical date orders (1,359 and 23 orders) are flagged and kept, not dropped.
- SQL and Power BI results reconcile exactly with pandas (checked by asserts in the scripts).

## Project structure

```
data/raw/        Olist CSVs (download from Kaggle, not in repo)
data/processed/  cleaned data (generated, not in repo)
notebooks/       01 understanding, 02 cleaning, 03 EDA
src/             clean_data.py, build_db.py, build_features.py, train_*.py
sql/             schema, view, analysis and export queries
powerbi/         olist_dashboard.pbix
reports/         charts and dashboard screenshots
docs/            data dictionary, EDA findings, SQL summary, ML design/results, final report
```

## How to reproduce

1. Download the dataset from Kaggle ("Brazilian E-Commerce Public Dataset by Olist") into `data/raw/`.
2. Create a Python environment and install: `pip install -r requirements.txt` (exact versions in `requirements-lock.txt`).
3. Run:

```bash
python src/clean_data.py
sudo service postgresql start     # PostgreSQL 16, user/db "olist" (see docs/sql_summary.md)
python src/build_db.py
python src/build_features.py
python src/train_baselines.py
python src/train_xgb.py
```

## Limitations

Causes of the spikes were not tested. The model predicts only "if delivered, will it be late?". Seller and category rates are not adjusted for destination or month. See the final report for the full list.

## Data source and license

Olist Brazilian E-Commerce Public Dataset (Kaggle, by Olist), licensed.
The raw CSVs are not included. `powerbi/olist_dashboard.pbix` embeds order-level data derived
from the dataset and is shared under the same license (non-commercial, attribution, share-alike).