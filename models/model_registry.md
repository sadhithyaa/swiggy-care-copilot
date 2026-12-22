# Local model registry

- v1 · model_v1.pkl · fitted logistic baseline
- v2 · model_v2.pkl · XGBoost champion, selected by mean CV AUC
- model_forest.pkl and model_xgb.pkl retain fitted estimators for report replay.
- segmenter.pkl contains the full customer scaler and K=3 estimator.
  customer_mapping.csv supplies descriptive labels. Unknown IDs require manual handling.

Only load trusted artifacts. Reproduce with pinned Python packages in requirements.txt
and the commands in docs/DEVELOPMENT_STATE.md. Use v2 for completed orders only.
Training and test customers overlap. Estimates are synthetic. Tier-2 positives are scarce.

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
