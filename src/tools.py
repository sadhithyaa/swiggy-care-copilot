"""Read-only adapters for local synthetic orders, model v2 and the policy handbook."""
import re
from functools import lru_cache

from . import predict, rag
from .data import PROCESSED, read_orders

ORDER_ID = re.compile(r"ORD[0-9]{6}")


def failure(code: str, message: str) -> dict:
    return {"ok": False, "error": {"code": code, "message": message}}


@lru_cache(maxsize=1)
def _records() -> dict:
    orders = read_orders(PROCESSED / "orders_clean.csv").drop(columns="refund_requested")
    if not orders.order_id.is_unique:
        raise ValueError("Ambiguous order data")
    return {r["order_id"]: r for r in orders.to_dict("records")}


def get_order_details(order_id: str | None = None) -> dict:
    """Return a copy of one cleaned order without the historical target, or an error."""
    return _lookup(order_id)


def _lookup(order_id: str | None) -> dict:
    if not isinstance(order_id, str) or not ORDER_ID.fullmatch(order_id):
        return failure("invalid_id", "Please provide ORD followed by exactly six digits.")
    try:
        record = _records().get(order_id)
    except (OSError, KeyError, ValueError):
        return failure("data_unavailable", "Order records are unavailable. Please try again later.")
    if record is None:
        return failure("not_found", "Sorry, I couldn't find that order. Please check the order ID.")
    return {"ok": True, "order": record.copy()}


def credit_inr(delay_min: int) -> int:
    """P01 uses inclusive 30 and 60 minute boundaries and non-stacking credits."""
    return 100 if delay_min >= 60 else 50 if delay_min >= 30 else 0


def check_delay_compensation(order_id: str | None = None) -> dict:
    """Calculate P01 wallet credit from the recorded ETA and delivery. No payout."""
    result = _lookup(order_id)
    if not result["ok"]:
        return result
    order = result["order"]
    delay = int(order["actual_delivery_min"] - order["promised_eta_min"])
    return dict(ok=True, order_id=order_id, delay_min=delay,
                compensation_inr=credit_inr(delay), policy_id="P01")


def predict_refund_risk(order_id: str | None = None) -> dict:
    """Score a completed order with Part B. Never approve or reject a request."""
    result = _lookup(order_id)
    if not result["ok"]:
        return result
    try:
        prediction = predict.predict_one(result["order"])
    except (ValueError, KeyError, OSError, RuntimeError, EOFError):
        return failure("prediction_unavailable", "Unable to score this order. Please request human review.")
    return dict(ok=True, classification="high" if prediction["human_review"] else "below_threshold",
                **prediction)


def search_policy(query: str, history: object = None) -> dict:
    """Delegate evidence ranking, memory formatting and exact refusals to Part D."""
    if not isinstance(query, str) or not any(c.isalnum() for c in query):
        return failure("invalid_query", "Please enter a policy question.")
    try:
        result = rag.answer(query, history=history)
    except (OSError, KeyError, ValueError, RuntimeError, TypeError):
        return failure("policy_unavailable", "Policy search is unavailable. Please ask a care specialist.")
    return dict(ok=True, **result, notice="Similarity measures relevance, not verified correctness.")
