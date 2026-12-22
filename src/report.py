"""Rebuild Part B reports from fitted artifacts and the fixed split."""
import pandas as pd

from .data import ROOT, PROCESSED, read_orders
from .evaluate import evaluate
from .part_a import table
from .predict import RISK_THRESHOLD
from .segments import MODELS, segment


def report():
    r = evaluate()
    if r["threshold"] != RISK_THRESHOLD or r["winner"] != "XGBoost":
        raise ValueError("Review deployment settings after retraining")
    scores, profiles = segment(read_orders(PROCESSED / "orders_clean.csv"))
    cv = r["cv"].rename(columns={"mean_train_score": "Train", "mean_test_score": "CV",
                                 "std_test_score": "SD", **{f"split{i}_test_score": f"Fold {i+1}"
                                                           for i in range(5)}})
    summary = table(cv[["model", "Train", "CV", "SD", "gap", *[f"Fold {i}" for i in range(1, 6)]]])
    params = "\n".join(f"- {row.model} {row.params}" for row in cv.itertuples())
    comparison = table(r["comparison"])
    zeros = r["coefs"].eq(0).sum()
    cost = r["cost"].copy()
    cost["Cost (one block ≈ ₹300)"] = cost.INR.map(lambda v: "█" * round(v/300))
    threshold = cost.loc[cost.threshold.eq(RISK_THRESHOLD)].iloc[0]
    folds = f"""Training used 3,200 orders, including 342 requests. The stratified 800-order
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

{params}

ROC-AUC ranks requests across thresholds despite class imbalance. It does not
measure probability calibration or review costs. Mean validation AUC selects
XGBoost before holdout evaluation. The gap is mean training minus mean validation
AUC for the same folds. Forest shows the largest overfit gap. The winner's
advantage is small compared with fold variability. Reuse of CV for tuning
and selection can be optimistic.

{summary}

## Holdout at 0.50

{comparison}

Confusion matrices read [[TN, FP], [FN, TP]]. Always predicting no request
has no predicted positives, so precision is set to zero. Random Forest OOB
accuracy is {r['oob']:.6f} on training orders, a different measure from CV AUC.

## Review policy

{table(cost)}

At ₹15 per false positive and ₹120 per false negative, the minimum tested cost
is ₹{threshold.INR:,} at {RISK_THRESHOLD:.2f}. Flag probabilities at or above this value
for human review only. Never automatically reject refunds. This selects a threshold
on the test set as an evaluation simplification. Estimated costs are optimistic,
not realized savings. Use out-of-fold estimates and a fresh temporal holdout
before operational use. Check calibration and review capacity."""
    text = f"""# Part B · Refund requests after delivery

The seed-2604 synthetic data contains 4,000 distinct completed orders and 427
requests (10.675%). The target records a request, not fraud, entitlement or approval.

## Customer segmentation

One record per observed customer. Each snapshot is constant across that
customer's orders. StandardScaler and K-Means fit all 1,048 customers with
20 initializations per K and seed 42. Silhouette uses standardized Euclidean
distances. The full-population mapping supplies context only.

{table(scores)}

K=3 maximizes silhouette. Inertia drops sharply from two to three clusters.
Further splits lower cohesion relative to separation and add less explanatory value.

{table(profiles)}

The first three numeric columns are customer means. Refund percentages use
order counts, avoiding an unweighted average of customer rates.
Frequent regulars have long tenure and make many small purchases.
High basket value customers spend substantially more per order at intermediate
frequency and have the highest observed request rate. New occasional customers
have short tenure and few recent orders. These profiles do not determine eligibility.

## Risk model selection

{folds}

## Logistic coefficients

{table(r['coefs'])}

At C=1, L1 has {zeros.L1} exact zeros and L2 has {zeros.L2} (before rounding).
Coefficients describe log-odds per standardized unit. Longer delays increase
estimated risk while higher ratings decrease it. L1 drops redundant terms such
as actual time and promised ETA. These are correlated with delay, so attribution
is not unique. Dummy coefficients also depend on coding and regularization.

## Forest attribution

{table(r['importance'])}

The ten largest impurity shares are paired with mean holdout ROC-AUC loss
after permuting each feature ten times (seed 42). SD measures variation across
permutations. Delay and rating show useful independent signal. Near-zero or
negative drops are weak evidence despite impurity rank. Correlation can mask
individual contributions and continuous features offer many split points.

## Group review at {RISK_THRESHOLD:.2f}

{table(r['groups'])}

Share means fraction flagged. Tier-2 has a higher flag share and recall but lower
precision. Only 18 Tier-2 positives make estimates indicative rather than conclusive.
More unnecessary reviews could burden those customers. Audit review waiting times
and errors by tier, increase Tier-2 sampling, compare uncertainty intervals over time
and test the effect of removing location proxies before changing policy.
Keep human appeal and correction available for both groups.

## Limits

The split is by order. {r['overlap']} test orders belong to customers also seen in
training. Run customer-disjoint validation before claiming generalization to new customers.
Synthetic associations are not causal. Actual delivery and delay require completed
orders. Full-data descriptive segments and Part A summaries must stay outside
predictive fitting. No live decisions or production integrations are involved.
"""
    registry = f"""# Local model registry

- v1 · model_v1.pkl · fitted logistic baseline
- v2 · model_v2.pkl · XGBoost champion, selected by mean CV AUC
- model_forest.pkl and model_xgb.pkl retain fitted estimators for report replay.
- segmenter.pkl contains the full customer scaler and K=3 estimator.
  customer_mapping.csv supplies descriptive labels. Unknown IDs require manual handling.

Only load trusted artifacts. Reproduce with pinned Python packages in requirements.txt
and the commands in docs/DEVELOPMENT_STATE.md. Use v2 for completed orders only.
Training and test customers overlap. Estimates are synthetic. Tier-2 positives are scarce.

{folds}
"""
    for path, content in [(ROOT / "docs/modelling_report.md", text),
                          (MODELS / "model_registry.md", registry)]:
        path.write_text(content, encoding="utf-8", newline="\n")


if __name__ == "__main__":
    report()
