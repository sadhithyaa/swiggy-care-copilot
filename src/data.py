"""Read-only raw inputs and order quality checks for Part A."""
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "data/raw"
PROCESSED = ROOT / "data/processed"


def read_orders(path):
    return pd.read_csv(path, dtype={"order_id": "str", "customer_id": "str"})


def read_tickets(path):
    return pd.read_csv(path, dtype={"ticket_id": "str", "order_id": "str"})


def audit_orders(df):
    unique = df.drop_duplicates()
    return {
        "shape": df.shape,
        "columns": df.columns.tolist(),
        "dtypes": df.dtypes.astype(str).to_dict(),
        "missing": df.isna().sum().to_dict(),
        "total_missing": int(df.isna().sum().sum()),
        "exact_duplicates": int(df.duplicated().sum()),
        "numeric_stats": df.describe().T,
        "unique_order_ids": df.order_id.nunique(),
        "conflicting_ids": unique.loc[unique.order_id.duplicated(False), "order_id"].nunique(),
        "invalid_dates": int(pd.to_datetime(df.order_date, format="%d-%m-%Y",
                                              errors="coerce").isna().sum()),
        "invalid_targets": int((~df.refund_requested.isin([0, 1])).sum()),
    }


def upper_fence(series):
    q1, q3 = series.quantile([.25, .75])
    return q3 + 1.5 * (q3 - q1)


def clean_orders(df):
    result = df.drop_duplicates(keep="first").copy()
    if not result.order_id.is_unique:
        raise ValueError("Conflicting order IDs remain after exact deduplication")
    result["order_date"] = pd.to_datetime(result.order_date, format="%d-%m-%Y")
    for column in ("restaurant_rating", "customer_age"):
        result[column] = result[column].fillna(result[column].median())
    result["is_high_value_order"] = (
        result.order_value_inr > upper_fence(result.order_value_inr)
    ).astype("int8")
    if result.isna().any().any():
        raise ValueError("Missing values remain after permitted imputations")
    if not result.refund_requested.isin([0, 1]).all():
        raise ValueError("Expected a binary refund target")
    return result.reset_index(drop=True)
