"""Local post-delivery review support. Load only trusted project artifacts."""
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import xgboost as xgb

from .data import PROCESSED, RAW, ROOT, read_orders
from .risk import matrix
from .segments import MODELS

RISK_THRESHOLD = 0.20


@lru_cache(maxsize=2)
def load_model(version):
    if version not in ("v1", "v2"):
        raise ValueError("Expected v1 or v2")
    return joblib.load(MODELS / f"model_{version}.pkl")


@lru_cache(maxsize=1)
def mapping():
    frame = pd.read_csv(MODELS / "customer_mapping.csv")
    if frame.isna().any().any() or not frame.customer_id.is_unique:
        raise ValueError("Invalid customer mapping")
    return frame.set_index("customer_id").segment


def prepare(orders, model):
    missing = set(model.order_fields_) - set(orders)
    extra = set(orders) - set(model.order_fields_)
    if missing or extra or orders.empty or orders.isna().any().any():
        raise ValueError(f"Expected complete cleaned orders. Missing {sorted(missing)}, extra {sorted(extra)}")
    for col, allowed in model.categories_.items():
        if not orders[col].isin(allowed).all():
            raise ValueError(f"Unknown category in {col}")
    features = matrix(orders)
    if set(features) - set(model.feature_names_in_):
        raise ValueError("Unexpected feature")
    # Only absent, validated one-hot levels can be zero-filled.
    features = features.reindex(columns=model.feature_names_in_, fill_value=0)
    if not np.isfinite(features.to_numpy(dtype=float)).all():
        raise ValueError("Expected finite numeric inputs")
    return features


def predict_frame(orders):
    model = load_model("v2")
    features = prepare(orders, model)
    segments = orders.customer_id.map(mapping())
    if segments.isna().any():
        raise ValueError("Unknown customer ID. No segment available. Refer to human review.")
    p = model.predict_proba(features)[:, 1].astype(float)
    if not (np.isfinite(p) & (p >= 0) & (p <= 1)).all():
        raise ValueError("Invalid model probability")
    result = orders[["order_id", "customer_id"]].copy()
    result["segment"] = segments
    result["model_version"] = "v2"
    result["probability"] = p
    result["threshold"] = RISK_THRESHOLD
    result["human_review"] = p >= RISK_THRESHOLD
    if model.family_ == "XGBoost":
        data = xgb.DMatrix(model[:-1].transform(features), nthread=1)
        contributions = model[-1].get_booster().predict(data, pred_contribs=True)[:, :-1]
        result["explanation"] = [
            ", ".join(f"{features.columns[i]} {row[i]:+.3f}" for i in np.argsort(-abs(row))[:3])
            + " (log-odds contributions)" for row in contributions
        ]
    else:
        raise ValueError("Revalidate threshold and explanations for a changed champion")
    return result


def predict_one(order_dict):
    return predict_frame(pd.DataFrame([order_dict])).iloc[0].to_dict()


def predict_batch(input_csv, output_csv):
    dest = Path(output_csv).resolve()
    protected = (RAW, PROCESSED, MODELS, ROOT / "src")
    if dest == Path(input_csv).resolve() or any(dest.is_relative_to(p) for p in protected):
        raise ValueError("Choose a separate predictions file outside protected directories")
    result = predict_frame(read_orders(input_csv))
    with dest.open("x", encoding="utf-8", newline="") as stream:
        result.to_csv(stream, index=False, lineterminator="\n", float_format="%.17g")
    return result
