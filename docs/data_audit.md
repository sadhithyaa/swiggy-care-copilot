# Part A · Synthetic data audit

Rebuild with `python -m src.part_a`. Counts refer to the original files unless specified.

## Orders

4,080 rows × 21 columns. 364 missing cells,
80 exact duplicate rows beyond the first and
4,000 distinct order IDs. After exact deduplication,
0 IDs have conflicting records. The raw file has
0 invalid dates and 0 nonbinary or missing targets.

| Column | Type | Missing |
| --- | --- | --- |
| order_id | str | 0 |
| customer_id | str | 0 |
| order_date | str | 0 |
| order_hour | int64 | 0 |
| city | str | 0 |
| city_tier | str | 0 |
| cuisine_category | str | 0 |
| membership_level | str | 0 |
| payment_mode | str | 0 |
| weather | str | 0 |
| items_count | int64 | 0 |
| order_value_inr | int64 | 0 |
| delivery_distance_km | float64 | 0 |
| promised_eta_min | int64 | 0 |
| actual_delivery_min | int64 | 0 |
| restaurant_rating | float64 | 169 |
| customer_age | float64 | 195 |
| customer_tenure_days | int64 | 0 |
| orders_last_90d | int64 | 0 |
| avg_order_value_inr | int64 | 0 |
| refund_requested | int64 | 0 |

### Numeric summary

Counts exclude nulls. Standard deviations use the sample convention.

| Field | count | mean | std | min | 25% | 50% | 75% | max |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_hour | 4080.0 | 17.2833 | 3.7804 | 10.0 | 14.0 | 18.0 | 20.0 | 23.0 |
| items_count | 4080.0 | 3.5892 | 1.5836 | 1.0 | 2.0 | 3.0 | 5.0 | 9.0 |
| order_value_inr | 4080.0 | 397.3439 | 370.3997 | 95.0 | 244.75 | 312.0 | 430.0 | 8874.0 |
| delivery_distance_km | 4080.0 | 4.132 | 2.3687 | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 |
| promised_eta_min | 4080.0 | 36.5123 | 9.9172 | 15.0 | 29.0 | 35.0 | 42.0 | 80.0 |
| actual_delivery_min | 4080.0 | 50.9583 | 18.8397 | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 |
| restaurant_rating | 3911.0 | 4.084 | 0.4919 | 2.5 | 3.7 | 4.1 | 4.4 | 5.0 |
| customer_age | 3885.0 | 40.7977 | 13.8887 | 18.0 | 28.0 | 41.0 | 53.0 | 65.0 |
| customer_tenure_days | 4080.0 | 557.5735 | 293.4215 | 3.0 | 417.75 | 588.0 | 755.0 | 1309.0 |
| orders_last_90d | 4080.0 | 10.913 | 5.7751 | 1.0 | 5.0 | 13.0 | 15.0 | 22.0 |
| avg_order_value_inr | 4080.0 | 370.7203 | 184.1743 | 156.0 | 262.0 | 298.5 | 355.0 | 963.0 |
| refund_requested | 4080.0 | 0.1069 | 0.309 | 0.0 | 0.0 | 0.0 | 0.0 | 1.0 |

## Tickets

900 rows × 4 columns, 900 distinct ticket IDs,
0 exact duplicates, 0 missing cells and
0 references to unknown orders.
Ticket text is unchanged.

| Column | Type | Missing |
| --- | --- | --- |
| ticket_id | str | 0 |
| order_id | str | 0 |
| ticket_text | str | 0 |
| category | str | 0 |

## Order preparation

Keep the first identical row to prevent double counting. Fail on conflicting IDs.
Parse day-month-year with %d-%m-%Y and export ISO dates. Use observed medians
after deduplication to retain records and reduce sensitivity to extremes.

| Field | Values filled | Median |
| --- | --- | --- |
| restaurant_rating | 165 | 4.1 |
| customer_age | 189 | 41.0 |

Flag values strictly above Q3 + 1.5 × IQR (₹705.00).
Retain all 410 flagged orders.

## Output verification

- orders_clean.csv has 4,000 rows × 22 columns, 4,000 unique IDs, 0 duplicates and 0 missing cells.
- orders_model.csv has 4,000 rows × 39 columns, 0 missing bands and 427 refund requests.
- Month is 1–12, Monday is 0 and weekends are Saturday and Sunday. Delay is actual minus promised minutes. Negative values denote early delivery. Delay ratio divides this signed difference by promised minutes. Value per item divides INR by item count.
- Distance bands in km are [0,3], (3,6], (6,10] and (10,∞). Basic, Silver and Gold map to 0, 1 and 2. City tier, cuisine, payment mode and weather use separate binary columns per observed level.
- Keep IDs, city, date and the original binary target for traceability. Exclude identifiers and the label from future predictors. No scaling is applied. Fit scaling only on training folds.
