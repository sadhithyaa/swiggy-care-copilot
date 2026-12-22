"""Replay the supplied cases and generate an auditable local Markdown report."""
import json

from .agent import run_agent
from .agent_cases import DELIVERIES, SCENARIOS, TRANSCRIPT
from .data import ROOT, RAW, read_orders
from .memory import Memory
from .tools import get_order_details


def record(message: str, result: dict) -> str:
    """Render exact output and the agent's real trace, without embedding vectors."""
    turns = ", ".join(f"{m['turn']} ({m['score']:.6f})" for m in result["recalled"]) or "none"
    actions = " → ".join(t["action"] for t in result["trace"])
    trace = json.dumps(result["trace"], ensure_ascii=False, indent=2)
    return f"""**Customer** — {message}

**Agent** — {result['response']}

Actions — {actions}. Buffer after reply — {result['buffer_tokens']} words.
Older messages omitted — {'yes' if result['dropped'] else 'no'}. Vector matches (turn and cosine) — {turns}.

```json
{trace}
```
"""


def report() -> str:
    """Measure the exact scripted exchange, isolated scenarios and one risk prediction."""
    session = Memory()
    results = [run_agent(message, session) for message in TRANSCRIPT]
    transcript = [f"### Turn {i}\n\n{record(q, r)}"
                  for i, (q, r) in enumerate(zip(TRANSCRIPT, results), 1)]
    tests = [run_agent(message, Memory()) for message in SCENARIOS]
    scenarios = [f"### Scenario {i}\n\n{record(q, r)}"
                 for i, (q, r) in enumerate(zip(SCENARIOS, tests), 1)]
    raw = read_orders(RAW / "orders.csv")
    rows = []
    for (oid, *expected), result in zip(DELIVERIES, tests):
        original = raw.loc[raw.order_id == oid].drop_duplicates()
        if len(original) != 1:
            raise ValueError("Unexpected raw order count")
        first, second = [item["observation"] for item in result["trace"]]
        timing = [first["promised_eta_min"], first["actual_delivery_min"]]
        if timing != original.iloc[0][["promised_eta_min", "actual_delivery_min"]].tolist():
            raise ValueError("Raw and cleaned times differ")
        values = timing + [second["delay_min"], second["compensation_inr"]]
        if values != expected:
            raise ValueError(f"Unexpected scenario for {oid}: {values}")
        rows.append("| " + oid + " | " + " | ".join(map(str, values)) + " |")
    risk = "What is the refund risk for ORD000266?"
    risk_result = run_agent(risk, Memory())
    first_drop = next(i for i, r in enumerate(results, 1) if r["dropped"])
    top = results[-1]["recalled"][0]
    row = get_order_details(session.get("order_id"))["order"]
    return f"""# Part E · Local customer-care agent

This simulation reads completed synthetic orders. It never pays credit, changes
an account, accepts or rejects a refund, or contacts a production service.

## Perceive, reason, act and observe

1. Perceive validates text and identifies explicit IDs, requests and references to earlier turns.
2. Reason uses deterministic routing. Explicit IDs take priority. Personal delay and
   risk follow-ups can use the last confirmed order. Fact questions and earlier-message
   requests use separate memory operations. General questions go to policy search.
3. Act calls the selected adapters. A declarative support complaint can first invoke
   the existing Part C classifier. Low-confidence classifications request human review.
4. Observe checks success before dependent actions and distinguishes record facts,
   model scores, quoted policies and estimates. Each trace contains a short public
   routing summary, action, input and observation. Internal respond, recall and
   get_facts actions are not order or policy tool calls.

## Tool contracts and error handling

- get_order_details(order_id) reads a copy of one unique cleaned row without refund_requested.
  The full tool returns customer and payment fields. Traces show a smaller operational subset.
- check_delay_compensation(order_id) uses actual_delivery_min minus promised_eta_min.
  Under P01, below 30 minutes earns ₹0, 30–59 earns ₹50 and 60 or more earns ₹100.
  The tool returns ID, signed delay, INR amount and policy reference.
- predict_refund_risk(order_id) calls Part B predict_one without the historical label.
  It reports model version, probability, configured cutoff, class and explanation.
  Missing mappings or scoring failures require human assistance.
- search_policy(query, history) delegates to Part D answer and preserves its top three
  passages, similarity, citation and exact refusal. Traces summarize ranked IDs.
  A cosine match is not proof of relevance. Existing Part D retrieval errors remain possible.

Tools return ok plus results or a structured error with code and message.
Only uppercase ORD followed by six ASCII digits is valid. A malformed ID does
not dispatch an order tool. A missing record ends that lookup immediately.
Repeated IDs in a message are deduplicated. Unsuccessful ID attempts block
implicit reuse until another order is confirmed. No model is retrained.

## Memory and source separation

Each Memory instance owns one history and fact dictionary. A turn is one
user/assistant exchange. Only user messages contribute to fact extraction
and vector recall. English introduction patterns capture name and city.
The agent confirms the order ID against the dataset before saving it.
MiniLM vectors have {session.vectors[0]['embedding'].size} dimensions. The shared Part C
encoder runs locally. Cosine search runs before inserting the current user
message. The response includes up to two earlier matches and their scores.

The recent buffer retains a contiguous suffix of complete messages up to 150
whitespace words. Counts below measure message text after each reply.
The policy call uses prior messages, reserving space for facts and relevant
recall within the same memory text budget. JSON labels, current question and
policy evidence are outside the word approximation. Part D serializes history
under [MEMORY] separately from [POLICY] lines. Its deterministic mock accepts
only a verified handbook passage. User claims cannot replace the source.

In this replay, older text first left the recent buffer on turn {first_drop}.
The maximum observed buffer was {max(r['buffer_tokens'] for r in results)} words.
All {len(session.history)} role messages and {len(session.vectors)} user embeddings remain.
Saved facts were {json.dumps(session.facts)}. The self-reported city is distinct
from the order city ({row['city']}). They do not establish the customer's identity.
Turn 12 retrieved turn {top['turn']} first with cosine {top['score']:.6f}.

## Single agent versus multiple agents

- A single orchestrator selects tools and owns one session state.
- A multi-agent design distributes tasks among independent decision makers.
- Multiple agents can separate specialist responsibilities or work concurrently.
- They also need message protocols, conflict resolution and shared-state controls.
- One coordinator can stop dependent actions immediately after an invalid lookup.
- This small sequential workflow benefits from a single ordered execution trace.
- Specialized tools already isolate prediction, retrieval and compensation rules.
- Additional autonomous agents would add coordination costs without a demonstrated need.

## Persistent 12-turn replay

{chr(10).join(transcript)}
## Eight independent scenarios

Each scenario starts a fresh session. Raw and cleaned delivery minutes agree
with all supplied values. The repeated raw ORD000001 is an exact duplicate.
The final three scenarios below show the unknown ID, malformed ID and card policy.

| Order | Promised min | Actual min | Delay min | Calculated INR |
|---|---:|---:|---:|---:|
{chr(10).join(rows)}

{chr(10).join(scenarios)}
## Additional Part B integration check

{record(risk, risk_result)}
## Security, limitations and next steps

The examples contain synthetic data. Tool traces and prompts may contain
identifiers and user text. Keep them private, redact before logging and limit
retention. In-memory sessions require a distinct instance per conversation
and serialized access. They are lost on restart. The 150-word window does not
limit the full history. Add expiry and storage quotas before long-running use.
Only load trusted local checkpoints. No paid API or external model is used.
Order IDs are lookup keys, not authorization. Verify ownership in any real service.

Routing and fact extraction cover common English patterns only. Multi-intent
messages and ambiguous names can be misread. Vector search always returns
the closest available matches, including weak ones. A clarification threshold
needs separate evaluation. Classifier confidence is uncalibrated, Part B is a
post-delivery estimate and policy answers quote complete synthetic provisions.
No identity verification, live order tracking or financial action is implemented.
"""


if __name__ == "__main__":
    (ROOT / "docs/agent_report.md").write_text(report(), encoding="utf-8", newline="\n")
