# Part A · Exploratory findings

## Distributions

Outliers fall strictly outside the quartiles extended by 1.5 IQR on either side.
Skewness is the adjusted sample coefficient. Raw summaries omit missing observations.

### Raw orders including duplicates

| Field | N | Min | Q1 | Median | Q3 | Max | Skewness | Outliers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_value_inr | 4080 | 95.0 | 244.75 | 312.0 | 430.0 | 8874.0 | 12.342 | 421 |
| delivery_distance_km | 4080 | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 | 1.0593 | 106 |
| actual_delivery_min | 4080 | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 | 2.6294 | 108 |
| restaurant_rating | 3911 | 2.5 | 3.7 | 4.1 | 4.4 | 5.0 | -0.1385 | 13 |

### Cleaned orders

| Field | N | Min | Q1 | Median | Q3 | Max | Skewness | Outliers |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| order_value_inr | 4000 | 95.0 | 245.0 | 311.0 | 429.0 | 8874.0 | 12.5939 | 410 |
| delivery_distance_km | 4000 | 0.4 | 2.4 | 3.7 | 5.4 | 14.0 | 1.0649 | 105 |
| actual_delivery_min | 4000 | 13.0 | 39.0 | 49.0 | 59.0 | 290.0 | 2.5992 | 105 |
| restaurant_rating | 4000 | 2.5 | 3.8 | 4.1 | 4.4 | 5.0 | -0.1438 | 23 |

order_value_inr has the largest absolute skewness (12.59).
Median order value is ₹311 compared with a mean of
₹396.19. Large purchases pull the mean upward.
Imputation adds observations at the median and can change rating quartiles and outlier counts.

## Numeric associations

Pearson correlations on cleaned orders before feature engineering, sorted by absolute magnitude.
The strongest association is actual_delivery_min (r = +0.3323).

| Field | Pearson r |
| --- | --- |
| actual_delivery_min | 0.3323 |
| restaurant_rating | -0.12 |
| order_hour | 0.0784 |
| items_count | 0.0503 |
| avg_order_value_inr | 0.0366 |
| orders_last_90d | -0.0364 |
| is_high_value_order | 0.022 |
| customer_tenure_days | -0.0175 |
| delivery_distance_km | 0.0161 |
| promised_eta_min | 0.0143 |
| customer_age | -0.0072 |
| order_value_inr | 0.0032 |

## Refund requests

427 of 4,000 distinct orders (10.675%)
have requests. These are historical synthetic labels, not approved payouts.

### city_tier

| city_tier | Orders | Requests | Rate (%) |
| --- | --- | --- | --- |
| Tier-2 | 817 | 107 | 13.0967 |
| Metro | 3183 | 320 | 10.0534 |

Tier-2 exceeds Metro by 3.04 percentage points.

### payment_mode

| payment_mode | Orders | Requests | Rate (%) |
| --- | --- | --- | --- |
| Cash on Delivery | 694 | 84 | 12.1037 |
| Wallet | 406 | 46 | 11.33 |
| Card | 743 | 80 | 10.7672 |
| UPI | 2157 | 217 | 10.0603 |

Cash on Delivery exceeds UPI by 2.04 percentage points.

### weather

| weather | Orders | Requests | Rate (%) |
| --- | --- | --- | --- |
| Rain | 770 | 113 | 14.6753 |
| Clear | 3230 | 314 | 9.7214 |

Rain exceeds Clear by 4.95 percentage points.

## Limitations

Synthetic observations do not establish causality or real customer behaviour.
Customers can contribute multiple orders. Group rates are unadjusted.
Cleaning statistics use all available rows. Full-data segmentation statistics are
also a known descriptive simplification for later work. No segmentation was run.
For held-out modelling, learn preprocessing statistics from training folds only.
Actual delivery and derived delays are unavailable before delivery completes.
