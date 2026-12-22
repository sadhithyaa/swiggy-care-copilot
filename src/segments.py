"""Descriptive clustering of observed customers, separate from risk estimation."""
import joblib
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.metrics import silhouette_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from threadpoolctl import threadpool_limits

from .data import PROCESSED, ROOT, read_orders

MODELS = ROOT / "models"
BEHAVIOUR = ["orders_last_90d", "avg_order_value_inr", "customer_tenure_days"]


def customers(orders):
    groups = orders.groupby("customer_id")[BEHAVIOUR]
    if orders[["customer_id", *BEHAVIOUR]].isna().any().any() or groups.nunique().gt(1).any().any():
        raise ValueError("Expected one consistent behaviour snapshot per customer")
    return groups.first()


def segment(orders):
    x = customers(orders)
    candidates, scores = {}, []
    with threadpool_limits(limits=1):
        for k in range(2, 7):
            pipe = make_pipeline(StandardScaler(), KMeans(k, random_state=42, n_init=20))
            labels = pipe.fit_predict(x)
            scores.append((k, pipe[-1].inertia_, silhouette_score(pipe[0].transform(x), labels)))
            candidates[k] = pipe
    scores = pd.DataFrame(scores, columns=["K", "Inertia", "Silhouette"])
    best = int(scores.loc[scores.Silhouette.idxmax(), "K"])
    if best != 3:
        raise ValueError("Reassess the three business profiles for this dataset")
    pipe = candidates[best]
    x["cluster"] = pipe[-1].labels_
    means = x.groupby("cluster")[BEHAVIOUR].mean()
    names = {means.orders_last_90d.idxmax(): "Frequent regulars",
             means.avg_order_value_inr.idxmax(): "High basket value",
             means.customer_tenure_days.idxmin(): "New occasional"}
    if len(names) != best:
        raise ValueError("Cluster descriptions overlap")
    x["segment"] = x.cluster.map(names)
    grouped = x.groupby("segment")
    profiles = grouped[BEHAVIOUR].mean()
    profiles["customers"] = grouped.size()
    refunds = orders.groupby(orders.customer_id.map(x.segment)).refund_requested
    profiles["orders"] = refunds.size()
    profiles["requests"] = refunds.sum()
    profiles["refund_pct"] = 100 * refunds.mean()
    MODELS.mkdir(exist_ok=True)
    joblib.dump(pipe, MODELS / "segmenter.pkl")
    x.to_csv(PROCESSED / "customer_segments.csv", lineterminator="\n")
    x.segment.to_csv(MODELS / "customer_mapping.csv", lineterminator="\n")
    return scores, profiles.reset_index()


if __name__ == "__main__":
    for result in segment(read_orders(PROCESSED / "orders_clean.csv")):
        print(result.to_string(index=False))
