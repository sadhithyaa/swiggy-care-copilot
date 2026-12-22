# Part B · Refund requests after delivery

The seed-2604 synthetic data contains 4,000 distinct completed orders and 427
requests (10.675%). The target records a request, not fraud, entitlement or approval.

## Customer segmentation

One record per observed customer. Each snapshot is constant across that
customer's orders. StandardScaler and K-Means fit all 1,048 customers with
20 initializations per K and seed 42. Silhouette uses standardized Euclidean
distances. The full-population mapping supplies context only.

| K | Inertia | Silhouette |
| --- | --- | --- |
| 2 | 1473.6338 | 0.5337 |
| 3 | 465.9061 | 0.7 |
| 4 | 362.448 | 0.5825 |
| 5 | 305.2331 | 0.5777 |
| 6 | 260.3505 | 0.4919 |

K=3 maximizes silhouette. Inertia drops sharply from two to three clusters.
Further splits lower cohesion relative to separation and add less explanatory value.

| segment | orders_last_90d | avg_order_value_inr | customer_tenure_days | customers | orders | requests | refund_pct |
| --- | --- | --- | --- | --- | --- | --- | --- |
| Frequent regulars | 14.0049 | 278.585 | 704.5728 | 412 | 2605 | 258 | 9.904 |
| High basket value | 5.1222 | 740.0037 | 510.9926 | 270 | 720 | 92 | 12.7778 |
| New occasional | 2.2213 | 325.9481 | 60.9863 | 366 | 675 | 77 | 11.4074 |

The first three numeric columns are customer means. Refund percentages use
order counts, avoiding an unweighted average of customer rates.
Frequent regulars have long tenure and make many small purchases.
High basket value customers spend substantially more per order at intermediate
frequency and have the highest observed request rate. New occasional customers
have short tenure and few recent orders. These profiles do not determine eligibility.

## Risk model selection

Training used 3,200 orders, including 342 requests. The stratified 800-order
holdout contains 85 requests. The 80/20 split and shuffled five-fold stratified CV
use seed 42. Each fold fits median imputation (original nulls restored) and
logistic standardization. The training partition defines the dummy vocabulary.
Both training medians match the serving inputs (rating 4.1, age 41).
The 36 inputs use Part A features including one-hot distance bands.
IDs, raw city, date, full-data high-value flag, segment and label are excluded.
Trees receive unscaled values.

Logistic uses liblinear, C=1, L2 and 2,000 maximum iterations.
Random Forest uses 120 bootstrap trees with OOB evaluation and a grid over
depth 4, 8 or unlimited and leaf size 1, 5 or 15.
XGBoost uses CPU histogram trees and 12 randomized trials with seed 42
over depth 2/3/5, learning rate .03/.07/.12, 60/120/180 trees,
subsampling .75/1 and minimum child weight 1/5/10. See models/cv.csv
for all candidates. There, test_score means validation folds, never the holdout.

- Logistic {}
- Forest {'model__max_depth': 8, 'model__min_samples_leaf': 15}
- XGBoost {'model__subsample': 1.0, 'model__n_estimators': 60, 'model__min_child_weight': 1, 'model__max_depth': 2, 'model__learning_rate': 0.07}

ROC-AUC ranks requests across thresholds despite class imbalance. It does not
measure probability calibration or review costs. Mean validation AUC selects
XGBoost before holdout evaluation. The gap is mean training minus mean validation
AUC for the same folds. Forest shows the largest overfit gap. The winner's
advantage is small compared with fold variability. Reuse of CV for tuning
and selection can be optimistic.

| model | Train | CV | SD | gap | Fold 1 | Fold 2 | Fold 3 | Fold 4 | Fold 5 |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Logistic | 0.7921 | 0.7642 | 0.0259 | 0.0279 | 0.7832 | 0.7689 | 0.7138 | 0.7836 | 0.7715 |
| Forest | 0.9024 | 0.7627 | 0.0265 | 0.1396 | 0.7872 | 0.7728 | 0.7143 | 0.7831 | 0.7561 |
| XGBoost | 0.8217 | 0.7754 | 0.0317 | 0.0463 | 0.807 | 0.782 | 0.7158 | 0.7961 | 0.7763 |

## Holdout at 0.50

| Model | Accuracy | Precision | Recall | F1 | AUC | TN | FP | FN | TP |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| No refund | 0.8938 | 0.0 | 0.0 | 0.0 | 0.5 | 715.0 | 0.0 | 85.0 | 0.0 |
| Logistic | 0.9138 | 0.9 | 0.2118 | 0.3429 | 0.7916 | 713.0 | 2.0 | 67.0 | 18.0 |
| Forest | 0.9125 | 1.0 | 0.1765 | 0.3 | 0.777 | 715.0 | 0.0 | 70.0 | 15.0 |
| XGBoost | 0.9138 | 0.9444 | 0.2 | 0.3301 | 0.7941 | 714.0 | 1.0 | 68.0 | 17.0 |

Confusion matrices read [[TN, FP], [FN, TP]]. Always predicting no request
has no predicted positives, so precision is set to zero. Random Forest OOB
accuracy is 0.903125 on training orders, a different measure from CV AUC.

## Review policy

| threshold | FP | FN | INR | Precision | Recall | Cost (one block ≈ ₹300) |
| --- | --- | --- | --- | --- | --- | --- |
| 0.2 | 61 | 46 | 6435 | 0.39 | 0.4588 | █████████████████████ |
| 0.3 | 16 | 60 | 7440 | 0.6098 | 0.2941 | █████████████████████████ |
| 0.4 | 3 | 64 | 7725 | 0.875 | 0.2471 | ██████████████████████████ |
| 0.5 | 1 | 68 | 8175 | 0.9444 | 0.2 | ███████████████████████████ |

At ₹15 per false positive and ₹120 per false negative, the minimum tested cost
is ₹6,435 at 0.20. Flag probabilities at or above this value
for human review only. Never automatically reject refunds. This selects a threshold
on the test set as an evaluation simplification. Estimated costs are optimistic,
not realized savings. Use out-of-fold estimates and a fresh temporal holdout
before operational use. Check calibration and review capacity.

## Logistic coefficients

| Feature | L1 | L2 |
| --- | --- | --- |
| delay_min | 1.0827 | 0.7157 |
| actual_delivery_min | 0.0 | 0.4809 |
| restaurant_rating | -0.4646 | -0.4648 |
| promised_eta_min | 0.0 | -0.2253 |
| orders_last_90d | -0.172 | -0.2132 |
| items_count | 0.1568 | 0.1653 |
| order_value_inr | -0.1061 | -0.1537 |
| membership_level_code | 0.0939 | 0.1434 |
| distance_band_10+ | 0.1204 | 0.121 |
| avg_order_value_inr | 0.0924 | 0.11 |
| payment_mode_UPI | -0.1661 | -0.1049 |
| payment_mode_Card | 0.0026 | 0.0552 |
| cuisine_category_Fast Food | 0.0425 | 0.0551 |
| payment_mode_Cash on Delivery | 0.0041 | 0.0538 |
| cuisine_category_Biryani | -0.0593 | -0.0525 |
| cuisine_category_Chinese | 0.038 | 0.05 |
| delivery_distance_km | 0.0 | -0.0474 |
| is_weekend | -0.0281 | -0.045 |
| order_month | 0.0376 | 0.0424 |
| cuisine_category_Desserts | -0.0445 | -0.0399 |
| order_hour | 0.0369 | 0.0392 |
| cuisine_category_South Indian | -0.0436 | -0.038 |
| delay_ratio | 0.0 | -0.0375 |
| customer_tenure_days | -0.0241 | -0.0361 |
| payment_mode_Wallet | 0.0 | 0.035 |
| order_dayofweek | 0.0106 | 0.0286 |
| distance_band_3-6 | 0.0 | -0.0266 |
| distance_band_6-10 | -0.0049 | -0.0235 |
| value_per_item | 0.0 | 0.018 |
| weather_Clear | 0.0242 | 0.0148 |
| weather_Rain | 0.0 | -0.0148 |
| cuisine_category_North Indian | 0.0 | 0.0147 |
| customer_age | 0.0102 | 0.0137 |
| city_tier_Tier-2 | -0.011 | -0.0128 |
| city_tier_Metro | 0.0118 | 0.0128 |
| distance_band_0-3 | 0.0285 | 0.006 |

At C=1, L1 has 9 exact zeros and L2 has 0 (before rounding).
Coefficients describe log-odds per standardized unit. Longer delays increase
estimated risk while higher ratings decrease it. L1 drops redundant terms such
as actual time and promised ETA. These are correlated with delay, so attribution
is not unique. Dummy coefficients also depend on coding and regularization.

## Forest attribution

| Feature | Impurity | AUC drop | SD |
| --- | --- | --- | --- |
| delay_min | 0.2862 | 0.0425 | 0.0172 |
| delay_ratio | 0.1986 | 0.0384 | 0.0175 |
| actual_delivery_min | 0.1381 | 0.0111 | 0.0053 |
| restaurant_rating | 0.0571 | 0.0218 | 0.0098 |
| delivery_distance_km | 0.0305 | -0.0004 | 0.0025 |
| value_per_item | 0.0289 | -0.0004 | 0.0035 |
| promised_eta_min | 0.0286 | -0.002 | 0.0026 |
| order_value_inr | 0.0281 | 0.0008 | 0.0027 |
| order_hour | 0.0275 | -0.0028 | 0.0036 |
| avg_order_value_inr | 0.0258 | -0.0009 | 0.0031 |

The ten largest impurity shares are paired with mean holdout ROC-AUC loss
after permuting each feature ten times (seed 42). SD measures variation across
permutations. Delay and rating show useful independent signal. Near-zero or
negative drops are weak evidence despite impurity rank. Correlation can mask
individual contributions and continuous features offer many split points.

## Group review at 0.20

| Group | Orders | Positives | Flagged | Share | Recall | Precision |
| --- | --- | --- | --- | --- | --- | --- |
| Metro | 634 | 67 | 69 | 0.1088 | 0.4328 | 0.4203 |
| Tier-2 | 166 | 18 | 31 | 0.1867 | 0.5556 | 0.3226 |
| Tier-2 minus Metro | -468 | -49 | -38 | 0.0779 | 0.1227 | -0.0977 |

Share means fraction flagged. Tier-2 has a higher flag share and recall but lower
precision. Only 18 Tier-2 positives make estimates indicative rather than conclusive.
More unnecessary reviews could burden those customers. Audit review waiting times
and errors by tier, increase Tier-2 sampling, compare uncertainty intervals over time
and test the effect of removing location proxies before changing policy.
Keep human appeal and correction available for both groups.

## Limits

The split is by order. 733 test orders belong to customers also seen in
training. Run customer-disjoint validation before claiming generalization to new customers.
Synthetic associations are not causal. Actual delivery and delay require completed
orders. Full-data descriptive segments and Part A summaries must stay outside
predictive fitting. No live decisions or production integrations are involved.
