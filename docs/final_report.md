# E-commerce Operations & Logistics Intelligence

**Olist Brazilian e-commerce dataset: where deliveries run late, and what it costs**

Tools: Python (pandas, scikit-learn, XGBoost), PostgreSQL, Power BI, Git.

## Executive summary

- **Population:** 96,203 delivered orders with a delivery date, purchased 2017-01 to 2018-08. Of these, 6,531 (6.79%) arrived on a later calendar date than promised.
- **Lateness is clustered in time, not steady.** Most months are 1-7% late, but Nov 2017, Feb 2018 and Mar 2018 reach 12-19%. The spikes hit every destination group.
- **Late orders lose their time in carrier transit.** The median carrier-to-customer stage is 26.20 days for late orders against 6.95 for on-time orders.
- **Late orders get far worse reviews:** mean 2.27 vs 4.29, and 53.76% one-star vs 6.60%. This is an association, not proven cause.
- **A model using order attributes predicts lateness only weakly** (PR-AUC 0.0645 without the delivery estimate, 0.0972 with it, against 0.0442 for random guessing).
- **Causes were not tested.** Capacity, carrier behaviour and seasonality are hypotheses. Recommendations are labelled by evidence strength.

## 1. Business questions

1. How big is the late-delivery problem, and when does it occur?
2. Where (state, route) is delivery slow or late?
3. Which stage of the journey drives delay, and does lateness hurt customer satisfaction?
4. Are some sellers or categories underperforming?
5. Can lateness be predicted at the time of purchase?

## 2. Approach

| Phase | What was done |
|---|---|
| Data understanding | 9 tables profiled: keys, grain, nulls, orphans. A naive join of orders, items and payments inflated payment value by 27.9% (20,470,726.66 vs the true 16,008,872.12), so child tables were aggregated before joining. |
| Cleaning | Reproducible `src/clean_data.py` with asserts against verified numbers. Dates parsed, illogical date orders flagged (1,359 and 23 orders) and kept, one review per order, category gaps labelled `unknown` (1.44% of items), seller city text cleaned. |
| EDA | Monthly, state, route, seller, review, stage, category and weight analysis. |
| SQL | PostgreSQL schema, an `orders_enriched` view and analysis queries. Every key result matches the pandas result. |
| Dashboard | Power BI, 5 pages, checked against the pandas and SQL totals. |
| ML | Time-based split, leakage audit, baselines and XGBoost. |

**Definition of late:** delivered on a later calendar date than the estimated date. The estimate is stored at midnight, so a same-day delivery meets the promise. Under the stricter timestamp rule the late rate would be 8.11%. The two rules disagree on 1,292 of 96,470 orders (before the window filter).

**Analysis window:** 2017-01 to 2018-08. The 2016 months and Sep/Oct 2018 hold 0-324 orders a month (Nov 2016 has none), too few for stable rates.

## 3. Findings

### 3.1 When: lateness comes in spikes

![Overview](../reports/dashboard/Overview.png)

- Monthly late rates: 2017-11 12.40%, 2018-02 14.13%, 2018-03 18.96%. Most other months are 1-7% (full delivery population, by purchase month).
- Feb and Mar 2018 hold 2,254 of 6,534 late orders (about 34.5%) in the full delivery population.
- Within the spike months, all destination groups rise: other states reach 23.7% in Mar 2018, SP 9.4%, RJ 34.5%.

### 3.2 Where: RJ and the Northeast

![Geography](../reports/dashboard/Geography.png)

- SP is 42% of orders with a 4.50% late rate. RJ is 12.8% of orders but 22.9% of late orders (12.14% late).
- Highest rates: AL 21.46%, MA 17.53%, SE 15.36%, PI 13.89%, CE 13.83%, mostly small volumes.
- Same-state orders are faster (median 6.53 days, 4.53% late) than cross-state orders (12.81 days, 8.11% late).
- With SP sellers fixed as origin, delivery time rises with distance but the late rate does not follow it (MG 5.30%, RJ 14.20%).
- RJ stays high longer than other states: in Dec 2017 RJ was at 24.0% while other states had fallen to 6.5%.

### 3.3 Why it matters: stages and reviews

![Stages and reviews](../reports/dashboard/Stages%20and%20Reviews.png)

- Median days, late vs on time: carrier to customer 26.20 vs 6.95; approval to carrier 3.07 vs 1.79.
- Review score by delay: early 4.29, on the date 4.03, 1-3 days late 3.29, 4-7 days 2.10, 8-14 days 1.67, 15+ days 1.72. The drop is steepest in the first week.
- These figures cover the 95,560 orders with a review. They show association only.

### 3.4 Sellers

![Sellers](../reports/dashboard/Sellers.png)

- Among 94,931 single-seller orders, the top 10 sellers by late count account for about 15.6% of late orders. Lateness is spread out.
- Ranking by raw late rate misleads: 3 of the 10 worst sellers had 0-6.5% late outside the spike months. Five stayed at 19-30% (candidates for review, small samples, destination mix not tested).

### 3.5 Categories and freight

![Categories](../reports/dashboard/Categories.png)

- The top 12 of 74 categories hold 69.0% of item revenue (health_beauty 9.3%, watches_gifts 8.8%, bed_bath_table 7.8%).
- Freight as a share of price: furniture_decor 23.7%, housewares 23.2%, garden_tools 20.6%, watches_gifts 8.4%.
- Category late rates range from about 4.3% to 12.1% (32 categories with 300+ single-category orders). The spread is modest.

## 4. Late-delivery prediction

Target: `is_late`. Prediction time: order placement. Split by purchase date: train 2017-01 to 2018-03 (7.98% late), test 2018-04 to 2018-08 (4.42% late). Review data, delivery dates and stage durations were excluded as leakage.

| Model | PR-AUC | Precision (top 10%) | Recall |
|---|---|---|---|
| Random guess | 0.0442 | | |
| Cross-state rule | 0.0445 | 0.0446 | 0.606 |
| Logistic regression, no estimate | 0.0645 | 0.0756 | 0.171 |
| Logistic regression, with estimate | 0.0972 | 0.1170 | 0.265 |
| XGBoost, no estimate | 0.0577 | 0.0650 | 0.147 |
| XGBoost, with estimate | 0.0845 | 0.1023 | 0.232 |

- Order attributes give weak prediction. About 9 in 10 flagged orders are on time.
- XGBoost with fixed, untuned parameters did not beat logistic regression.
- The estimated delivery days feature improves results, but its timing is unverified and its distribution shifts: the SP-to-SP median estimate was about 17 days from 2017Q3 to 2018Q2 and 10.07 in 2018Q3. Treat the with-estimate result as an upper bound.

## 5. Recommendations

| # | Recommendation | Evidence |
|---|---|---|
| 1 | Plan carrier capacity and contingencies for peak periods, especially RJ | **Supported** that lateness sits in transit and in spike months. **Hypothesis** that capacity is the cause |
| 2 | Add a late-risk step for RJ and Northeast routes (e.g. longer promised dates, carrier review) | **Supported** that these routes are late more often. The fix is a **Hypothesis** |
| 3 | Contact customers once an order is 1-3 days past the promise | **Supported** that reviews fall steeply in week one. The effect of contacting is a **Hypothesis** |
| 4 | Score sellers on late rate outside spike months with a minimum order count | **Supported** |
| 5 | Review sellers 2a1348, ef990a, beadbe, 835f0f, ad7815 | **Supported** as candidates. **Needs data** (small samples, destination mix) |
| 6 | Revisit shipping price or packaging for low-priced bulky categories | **Supported** that freight share is high. **Needs data** on cost and margin |
| 7 | Do not build automated alerts on the current model | **Supported** (precision 0.076 to 0.117) |
| 8 | Collect richer pre-purchase data (carrier, seller handling time, stock location) | **Needs data** |

## 6. Limitations

- The causes of the spike months and of RJ's persistent lateness were not tested.
- The population is conditioned on delivery. The model answers "if delivered, will it be late?".
- The test period is calmer than training, and no time-series cross-validation was done.
- Seller and category rates are not adjusted for destination or month mix.
- Review links are associations, and seller samples are small.
- No cost or margin data exists, so financial impact was not quantified.
- Estimated-date timing is unverified (section 4).
- Two category names were translated manually from Portuguese.

## 7. Reproduce

```bash
pip install -r requirements.txt            # exact versions: requirements-lock.txt
python src/clean_data.py                   # data/processed/*.csv, prints "All checks passed."
sudo service postgresql start
python src/build_db.py                     # PostgreSQL tables + view, with asserts
psql -h localhost -U olist -d olist -f sql/06_exports.sql
psql -h localhost -U olist -d olist -f sql/07_exports_bi.sql
python src/build_features.py
python src/train_baselines.py
python src/train_xgb.py
```

Raw data: download the Olist dataset from Kaggle into `data/raw/` (not included in the repo). Notebooks are in `notebooks/`, SQL in `sql/`, the dashboard in `powerbi/olist_dashboard.pbix`, and detailed notes in `docs/`.