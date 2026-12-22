"""Single deterministic orchestrator. No generated reasoning or external services."""
import re

from . import tools, triage
from .memory import ID_TOKEN, Memory

DELAY = re.compile(r"\b(?:late|delays?|delayed|compensat\w*|overdue|not arrived)\b", re.I)
RISK = re.compile(r"\b(?:risk|risky|likelihood|probability|predict\w*)\b", re.I)
BAD = re.compile(r"\bord(?!er\b|ers\b)(?=[\w#-]|\s*[\d#]|\b)[\w#-]*\b", re.I)
QUESTION = re.compile(r"\?|^(?:how|when|can|is|what|do|will|why|explain|tell me)\b", re.I)
SUPPORT = re.compile(r"\b(?:app|food|payment|charged|refund|package|missing|delivery|account|otp|item|wallet|order)\b", re.I)


def _trace(trace: list, action: str, inputs: dict, thought: str, observation: dict) -> None:
    trace.append(dict(thought=thought, action=action, action_input=inputs, observation=observation))


def _orders(ids: list[str], delay: bool, risk: bool, memory: Memory, trace: list) -> str:
    replies = []
    for oid in ids:
        args = {"order_id": oid}
        result = tools.get_order_details(oid)
        if not result["ok"]:
            memory.order_blocked = True
            _trace(trace, "get_order_details", args, "Check the requested order.", result)
            replies.append(result["error"]["message"])
            continue
        row = result["order"]
        memory.facts["order_id"] = oid
        memory.order_blocked = False
        summary = {k: row[k] for k in ("order_id", "promised_eta_min", "actual_delivery_min",
                                       "order_value_inr", "payment_mode")}
        _trace(trace, "get_order_details", args, "Read the synthetic order record.", summary)
        replies.append(f"{oid} was delivered in {row['actual_delivery_min']} minutes "
                       f"against a promised {row['promised_eta_min']} minutes.")
        if delay:
            credit = tools.check_delay_compensation(oid)
            _trace(trace, "check_delay_compensation", args, "Apply the P01 delay thresholds.", credit)
            if credit["ok"]:
                replies.append(f"Delay: {credit['delay_min']} minutes. "
                               f"Calculated wallet credit: ₹{credit['compensation_inr']} [P01].")
            else:
                replies.append(credit["error"]["message"])
        if risk:
            pred = tools.predict_refund_risk(oid)
            _trace(trace, "predict_refund_risk", args, "Estimate refund-request risk for review.",
                   {k: v for k, v in pred.items() if k not in {"customer_id", "segment"}})
            if pred["ok"]:
                decision = "Flagged for human review." if pred["human_review"] else "Below review threshold."
                replies.append(f"Predicted refund-request probability: {pred['probability']:.2%} "
                               f"({pred['model_version']}, threshold {pred['threshold']:.0%}). "
                               f"{decision} No refund decision was made.")
            else:
                replies.append(pred["error"]["message"])
    return " ".join(replies)


def _policy(message: str, session: Memory, trace: list) -> tuple[str, list]:
    recalled = session.recall(message)
    context = session.context(recalled)
    result = tools.search_policy(message, history=context)
    observation = {key: value for key, value in result.items() if key != "evidence"}
    observation["ranked_ids"] = [r["policy_id"] for r in result.get("evidence", [])]
    _trace(trace, "search_policy", {"query": message, "memory_turns": [
        r["turn"] for r in context["recalled"]]}, "Check the handbook for supporting evidence.", observation)
    if not result["ok"]:
        return result["error"]["message"], recalled
    if not result["citation"]:
        return result["answer"], recalled
    return "Closest policy match (relevance unverified): " + result["answer"], recalled


def _route(message: str, session: Memory, trace: list) -> tuple[str, list]:
    ids = list(dict.fromkeys(ID_TOKEN.findall(message)))
    delay, risk = bool(DELAY.search(message)), bool(RISK.search(message))
    lower = message.lower()
    if ids:
        reply = _orders(ids, delay, risk, session, trace)
        if (not session.order_blocked and not (delay or risk)
                and re.search(r"\b(?:policy|timeline|refund|cancel\w*|fee|promo|discount)\b", lower)
                and QUESTION.search(message)):
            policy, recalled = _policy(message, session, trace)
            return f"{reply} {policy}", recalled
        return reply, []
    if BAD.search(message) or re.search(r"\border\s*(?:id\s*)?#?\s*\d", lower):
        session.order_blocked = True
        return "Please provide ORD followed by exactly six digits.", []
    if re.search(r"\b(?:earlier|previously|before)\b", lower) and re.search(r"\b(?:ask\w*|said|mention\w*)\b", lower):
        recalled = session.recall(message)
        if not recalled:
            return "I have no earlier messages in this session.", []
        match = recalled[0]
        _trace(trace, "recall", {"query": message}, "Find the closest earlier customer message.",
               {"turn": match["turn"], "score": match["score"]})
        prefix = f"{session.get('name')}, " if session.get("name") else ""
        return f"{prefix}the closest earlier message was turn {match['turn']}: “{match['text']}”", recalled
    if re.search(r"\b(?:remind me|my name\?|which order|what city|my city|who am i)\b", lower) or "what is my name" in lower:
        keys = [key for key, token in [("name", "name"), ("city", "city"), ("order_id", "order")]
                if token in lower or (key == "name" and "who am i" in lower)]
        known = {k: session.get(k) for k in keys if session.get(k)}
        _trace(trace, "get_facts", {"keys": keys}, "Check facts provided in this session.", known)
        labels = {"name": "Name", "city": "City", "order_id": "Order ID"}
        return (" ".join(f"{labels[k]}: {v}." for k, v in known.items())
                or "I don't have that information in this session."), []
    general = re.search(r"\b(?:rules?|policy|policies|thresholds?|how does|in general)\b", lower)
    if (delay or risk) and not general:
        if session.get("order_id") and not session.order_blocked:
            return _orders([session.get("order_id")], delay, risk, session, trace), []
        return "Please provide your order ID (ORD followed by six digits).", []
    if not QUESTION.search(message) and not general and SUPPORT.search(message):
        try:
            category = triage.classify_ticket(message)
        except (ValueError, RuntimeError, OSError, KeyError):
            _trace(trace, "classify_ticket", {"text": message}, "Identify the support issue.",
                   {"error": "classification_unavailable"})
            return "Ticket classification is unavailable. Please request human assistance.", []
        _trace(trace, "classify_ticket", {"text": message}, "Identify the reported support issue.", category)
        if category["human_review"]:
            return "This issue needs human review. Please clarify the main problem.", []
        if category["category"] == "late_delivery":
            if session.get("order_id") and not session.order_blocked:
                return _orders([session.get("order_id")], True, False, session, trace), []
            return "Please provide your order ID (ORD followed by six digits).", []
        return _policy(message, session, trace)
    if QUESTION.search(message) or general or re.search(r"\b(?:promo codes?|coupons?|gold benefits|escalation|cash on delivery|cancellation fee)\b", lower):
        return _policy(message, session, trace)
    return "Hello! I can check a completed order or look up a care policy.", []


def run_agent(message: str, session: Memory) -> dict:
    """Perceive a message, route, execute and observe before appending this exchange."""
    if not isinstance(session, Memory) or not isinstance(message, str) or not message.strip():
        raise ValueError("Expected a message and a Memory session")
    trace = []
    response, recalled = _route(message.strip(), session, trace)
    session.add_user(message, extract_order=False)
    if not trace:
        _trace(trace, "respond", {}, "Reply directly without running a tool.", {"response": response})
    session.add_assistant(response)
    buffer = session.history_for_prompt()
    return dict(response=response, trace=trace, recalled=recalled,
                buffer_tokens=sum(len(row["text"].split()) for row in buffer),
                dropped=len(buffer) < len(session.history))
