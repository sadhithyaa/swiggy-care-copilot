"""Held-out diagnostics. Model selection is already frozen by src.train."""
import joblib
import numpy as np
import pandas as pd
from sklearn.inspection import permutation_importance
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score, precision_score,
                             recall_score, roc_auc_score)

from .risk import SEED, split
from .segments import MODELS
from .train import logistic


def metrics(y, prob, threshold=.5):
    pred = prob >= threshold
    tn, fp, fn, tp = confusion_matrix(y, pred, labels=[0, 1]).ravel()
    return dict(Accuracy=accuracy_score(y, pred), Precision=precision_score(y, pred, zero_division=0),
                Recall=recall_score(y, pred, zero_division=0), F1=f1_score(y, pred, zero_division=0),
                AUC=roc_auc_score(y, prob), TN=tn, FP=fp, FN=fn, TP=tp)


def costs(y, prob):
    rows = []
    for threshold in [.2, .3, .4, .5]:
        m = metrics(y, prob, threshold)
        rows.append(dict(threshold=threshold, FP=m["FP"], FN=m["FN"],
                         INR=15*m["FP"] + 120*m["FN"], Precision=m["Precision"], Recall=m["Recall"]))
    return pd.DataFrame(rows)


def fairness(y, prob, tier, threshold):
    rows = []
    for group in ["Metro", "Tier-2"]:
        mask = tier.eq(group).to_numpy()
        m = metrics(y[mask], prob[mask], threshold)
        rows.append(dict(Group=group, Orders=mask.sum(), Positives=y[mask].sum(),
                         Flagged=(prob[mask] >= threshold).sum(), Share=(prob[mask] >= threshold).mean(),
                         Recall=m["Recall"], Precision=m["Precision"]))
    frame = pd.DataFrame(rows).set_index("Group")
    frame.loc["Tier-2 minus Metro"] = frame.loc["Tier-2"] - frame.loc["Metro"]
    return frame.reset_index()


def evaluate():
    orders, x, xt, y, yt = split()
    models = {v: joblib.load(MODELS / f"model_{v}.pkl") for v in ["v1", "forest", "xgb", "v2"]}
    results = {"No refund": metrics(yt, np.zeros(len(yt)))}
    for model in models.values():
        results[model.family_] = metrics(yt, model.predict_proba(xt)[:, 1])
    champion = models["v2"]
    prob = champion.predict_proba(xt)[:, 1]
    cost = costs(yt, prob)
    threshold = float(cost.loc[cost.INR.idxmin(), "threshold"])
    groups = fairness(yt, prob, orders.loc[xt.index, "city_tier"], threshold)
    l1 = logistic(1).fit(x, y)
    coefs = pd.DataFrame({"Feature": x.columns, "L1": l1[-1].coef_[0],
                          "L2": models["v1"][-1].coef_[0]}).sort_values("L2", key=abs, ascending=False)
    forest = models["forest"]
    # Permute only the ten selected columns while keeping all others intact.
    top = pd.Series(forest[-1].feature_importances_, index=x.columns).nlargest(10)
    def score(estimator, subset, labels):
        full = xt.copy()
        full[subset.columns] = subset
        return roc_auc_score(labels, estimator.predict_proba(full)[:, 1])
    perm = permutation_importance(forest, xt[top.index], yt, scoring=score,
                                  random_state=SEED, n_repeats=10)
    importance = pd.DataFrame({"Feature": top.index, "Impurity": top.values,
                               "AUC drop": perm.importances_mean, "SD": perm.importances_std})
    scores = pd.read_csv(MODELS / "cv.csv")
    best = scores.loc[scores.selected].copy()
    best["gap"] = best.mean_train_score - best.mean_test_score
    overlap = orders.loc[xt.index].customer_id.isin(orders.loc[x.index].customer_id).sum()
    return dict(comparison=pd.DataFrame(results).T.rename_axis("Model").reset_index(),
                cost=cost, groups=groups, coefs=coefs, importance=importance, cv=best,
                oob=forest[-1].oob_score_, winner=champion.family_, threshold=threshold,
                overlap=overlap)


if __name__ == "__main__":
    for key, val in evaluate().items():
        print(key, val.to_string(index=False) if isinstance(val, pd.DataFrame) else val)
