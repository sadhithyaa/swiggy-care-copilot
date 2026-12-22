"""Train reproducible CPU models and persist selection evidence."""
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.impute import SimpleImputer
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import GridSearchCV, RandomizedSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits
from xgboost import XGBClassifier

from .risk import SEED, split
from .segments import MODELS


def pipeline(estimator, scale=False):
    return Pipeline([("median", SimpleImputer(strategy="median")),
                     ("scale", StandardScaler() if scale else "passthrough"),
                     ("model", estimator)])


def logistic(ratio=0):
    return pipeline(LogisticRegression(solver="liblinear", l1_ratio=ratio,
                                       random_state=SEED, max_iter=2000), True)


def searches():
    opts = dict(cv=StratifiedKFold(5, shuffle=True, random_state=SEED),
                scoring="roc_auc", return_train_score=True, error_score="raise", n_jobs=1)
    rf = RandomForestClassifier(n_estimators=120, oob_score=True, bootstrap=True,
                                random_state=SEED, n_jobs=2)
    boost = XGBClassifier(tree_method="hist", eval_metric="logloss", n_jobs=2, random_state=SEED)
    return {
        "Logistic": GridSearchCV(logistic(), {}, **opts),
        "Forest": GridSearchCV(pipeline(rf), {"model__max_depth": [4, 8, None],
                                             "model__min_samples_leaf": [1, 5, 15]}, **opts),
        "XGBoost": RandomizedSearchCV(pipeline(boost), {
            "model__max_depth": [2, 3, 5], "model__learning_rate": [.03, .07, .12],
            "model__n_estimators": [60, 120, 180], "model__subsample": [.75, 1.0],
            "model__min_child_weight": [1, 5, 10]}, n_iter=12, random_state=SEED, **opts)
    }


def train():
    MODELS.mkdir(exist_ok=True)
    orders, x, _, y, _ = split()
    fitted, results = {}, []
    with threadpool_limits(limits=2):
        for name, search in searches().items():
            search.fit(x, y)
            frame = pd.DataFrame(search.cv_results_)
            fields = ["params", "mean_train_score", "mean_test_score", "std_test_score",
                      *[f"split{i}_test_score" for i in range(5)]]
            results.append(frame[fields].assign(model=name, selected=frame.index == search.best_index_))
            fitted[name] = search.best_estimator_
            print(name, search.best_score_, search.best_params_, flush=True)
    scores = pd.concat(results, ignore_index=True)
    winner = scores.loc[scores.mean_test_score.idxmax(), "model"]
    scores.to_csv(MODELS / "cv.csv", index=False, lineterminator="\n")
    for version, name in [("v1", "Logistic"), ("v2", winner), ("forest", "Forest"),
                          ("xgb", "XGBoost")]:
        model = fitted[name]
        model.order_fields_ = list(orders.columns)
        model.categories_ = {c: sorted(orders.loc[x.index, c].unique().tolist())
                             for c in ["city_tier", "cuisine_category", "weather",
                                       "payment_mode", "membership_level"]}
        model.family_ = name
        joblib.dump(model, MODELS / f"model_{version}.pkl", compress=3)
    print("Champion", winner)


if __name__ == "__main__":
    train()
