# Part E · Local customer-care agent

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
MiniLM vectors have 384 dimensions. The shared Part C
encoder runs locally. Cosine search runs before inserting the current user
message. The response includes up to two earlier matches and their scores.

The recent buffer retains a contiguous suffix of complete messages up to 150
whitespace words. Counts below measure message text after each reply.
The policy call uses prior messages, reserving space for facts and relevant
recall within the same memory text budget. JSON labels, current question and
policy evidence are outside the word approximation. Part D serializes history
under [MEMORY] separately from [POLICY] lines. Its deterministic mock accepts
only a verified handbook passage. User claims cannot replace the source.

In this replay, older text first left the recent buffer on turn 5.
The maximum observed buffer was 149 words.
All 24 role messages and 12 user embeddings remain.
Saved facts were {"name": "Aarav", "city": "Pune", "order_id": "ORD000266"}. The self-reported city is distinct
from the order city (Bengaluru). They do not establish the customer's identity.
Turn 12 retrieved turn 6 first with cosine 0.555209.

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

### Turn 1

**Customer** — Hi, I am Aarav from Pune.

**Agent** — Hello! I can check a completed order or look up a care policy.

Actions — respond. Buffer after reply — 19 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Reply directly without running a tool.",
    "action": "respond",
    "action_input": {},
    "observation": {
      "response": "Hello! I can check a completed order or look up a care policy."
    }
  }
]
```

### Turn 2

**Customer** — My order ORD000266 was very late.

**Agent** — ORD000266 was delivered in 134 minutes against a promised 30 minutes. Delay: 104 minutes. Calculated wallet credit: ₹100 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 44 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  }
]
```

### Turn 3

**Customer** — Will I get any compensation for it?

**Agent** — ORD000266 was delivered in 134 minutes against a promised 30 minutes. Delay: 104 minutes. Calculated wallet credit: ₹100 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 70 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  }
]
```

### Turn 4

**Customer** — Also what is the refund timeline for UPI?

**Agent** — Closest policy match (relevance unverified): Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]

Actions — search_policy. Buffer after reply — 128 words.
Older messages omitted — no. Vector matches (turn and cosine) — 2 (0.270697), 3 (0.217788).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "Also what is the refund timeline for UPI?",
      "memory_turns": [
        2,
        3
      ]
    },
    "observation": {
      "ok": true,
      "answer": "Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]",
      "score": 0.5638976520672554,
      "citation": "P02",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P02",
        "P12",
        "P05"
      ]
    }
  }
]
```

### Turn 5

**Customer** — Can I use two promo codes next time?

**Agent** — Closest policy match (relevance unverified): Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]

Actions — search_policy. Buffer after reply — 149 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 2 (0.239860), 3 (0.153262).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "Can I use two promo codes next time?",
      "memory_turns": [
        2,
        3
      ]
    },
    "observation": {
      "ok": true,
      "answer": "Only one promo code can be applied to an order. Expired or minimum-value-not-met codes are rejected at checkout. Discounts are not combinable with wallet cashback offers. [P08]",
      "score": 0.641566742985742,
      "citation": "P08",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P08",
        "P06",
        "P09"
      ]
    }
  }
]
```

### Turn 6

**Customer** — How do I change my registered mobile number?

**Agent** — Closest policy match (relevance unverified): The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]

Actions — search_policy. Buffer after reply — 145 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 5 (0.220298), 2 (0.134728).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "How do I change my registered mobile number?",
      "memory_turns": [
        5,
        2
      ]
    },
    "observation": {
      "ok": true,
      "answer": "The registered mobile number can be changed from the account settings after verifying a one-time password sent to the existing number. Accounts locked after repeated failed sign-in attempts are unlocked after identity verification. [P09]",
      "score": 0.6367610852418005,
      "citation": "P09",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P09",
        "P08",
        "P10"
      ]
    }
  }
]
```

### Turn 7

**Customer** — Do Gold members get free delivery?

**Agent** — Closest policy match (relevance unverified): Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11]

Actions — search_policy. Buffer after reply — 130 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 2 (0.192119), 3 (0.187873).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "Do Gold members get free delivery?",
      "memory_turns": [
        2,
        3
      ]
    },
    "observation": {
      "ok": true,
      "answer": "Gold members get free delivery on orders above 199 INR and priority handling of care tickets. Membership is granted to customers with 12 or more orders in the last 90 days. [P11]",
      "score": 0.7699940059704926,
      "citation": "P11",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P11",
        "P06",
        "P01"
      ]
    }
  }
]
```

### Turn 8

**Customer** — The app freezes on the cart page.

**Agent** — Closest policy match (relevance unverified): For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10]

Actions — classify_ticket → search_policy. Buffer after reply — 136 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 2 (0.188172), 7 (0.129605).

```json
[
  {
    "thought": "Identify the reported support issue.",
    "action": "classify_ticket",
    "action_input": {
      "text": "The app freezes on the cart page."
    },
    "observation": {
      "category": "app_or_account",
      "confidence": 0.9999548196792603,
      "human_review": false
    }
  },
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "The app freezes on the cart page.",
      "memory_turns": [
        2,
        7
      ]
    },
    "observation": {
      "ok": true,
      "answer": "For crashes, freezing or blank screens, customers should update the app to the latest version and clear its cache. If the problem continues, care logs a technical ticket and shares the ticket number. [P10]",
      "score": 0.5539033421813572,
      "citation": "P10",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P10",
        "P07",
        "P06"
      ]
    }
  }
]
```

### Turn 9

**Customer** — What is the cancellation fee after the restaurant accepts?

**Agent** — Closest policy match (relevance unverified): An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07]

Actions — search_policy. Buffer after reply — 146 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 4 (0.324125), 7 (0.306508).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "What is the cancellation fee after the restaurant accepts?",
      "memory_turns": [
        4,
        7
      ]
    },
    "observation": {
      "ok": true,
      "answer": "An order can be cancelled free of charge within 60 seconds of placing it. After the restaurant accepts the order, a cancellation fee equal to 50 percent of the order value applies. Once the order is picked up it cannot be cancelled. [P07]",
      "score": 0.7850709269441845,
      "citation": "P07",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P07",
        "P05",
        "P04"
      ]
    }
  }
]
```

### Turn 10

**Customer** — Is Cash on Delivery allowed for a 2500 rupee order?

**Agent** — Closest policy match (relevance unverified): Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06]

Actions — search_policy. Buffer after reply — 149 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 7 (0.419972), 9 (0.230250).

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "Is Cash on Delivery allowed for a 2500 rupee order?",
      "memory_turns": [
        7,
        9
      ]
    },
    "observation": {
      "ok": true,
      "answer": "Cash on Delivery is available only for orders up to 2000 INR. Orders above 2000 INR must be paid online. Customers with repeated refused deliveries may lose the cash option. [P06]",
      "score": 0.7241320458605415,
      "citation": "P06",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P06",
        "P08",
        "P11"
      ]
    }
  }
]
```

### Turn 11

**Customer** — Remind me which order I complained about and what is my name?

**Agent** — Name: Aarav. Order ID: ORD000266.

Actions — get_facts. Buffer after reply — 120 words.
Older messages omitted — yes. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Check facts provided in this session.",
    "action": "get_facts",
    "action_input": {
      "keys": [
        "name",
        "order_id"
      ]
    },
    "observation": {
      "name": "Aarav",
      "order_id": "ORD000266"
    }
  }
]
```

### Turn 12

**Customer** — What did I ask earlier about changing my number?

**Agent** — Aarav, the closest earlier message was turn 6: “How do I change my registered mobile number?”

Actions — recall. Buffer after reply — 145 words.
Older messages omitted — yes. Vector matches (turn and cosine) — 6 (0.555209), 11 (0.305899).

```json
[
  {
    "thought": "Find the closest earlier customer message.",
    "action": "recall",
    "action_input": {
      "query": "What did I ask earlier about changing my number?"
    },
    "observation": {
      "turn": 6,
      "score": 0.5552092250729846
    }
  }
]
```

## Eight independent scenarios

Each scenario starts a fresh session. Raw and cleaned delivery minutes agree
with all supplied values. The repeated raw ORD000001 is an exact duplicate.
The final three scenarios below show the unknown ID, malformed ID and card policy.

| Order | Promised min | Actual min | Delay min | Calculated INR |
|---|---:|---:|---:|---:|
| ORD000266 | 30 | 134 | 104 | 100 |
| ORD000047 | 41 | 99 | 58 | 50 |
| ORD000009 | 37 | 67 | 30 | 50 |
| ORD000001 | 31 | 60 | 29 | 0 |
| ORD000002 | 29 | 37 | 8 | 0 |

### Scenario 1

**Customer** — Check delay compensation for ORD000266

**Agent** — ORD000266 was delivered in 134 minutes against a promised 30 minutes. Delay: 104 minutes. Calculated wallet credit: ₹100 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 24 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  }
]
```

### Scenario 2

**Customer** — Check delay compensation for ORD000047

**Agent** — ORD000047 was delivered in 99 minutes against a promised 41 minutes. Delay: 58 minutes. Calculated wallet credit: ₹50 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 24 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000047"
    },
    "observation": {
      "order_id": "ORD000047",
      "promised_eta_min": 41,
      "actual_delivery_min": 99,
      "order_value_inr": 751,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000047"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000047",
      "delay_min": 58,
      "compensation_inr": 50,
      "policy_id": "P01"
    }
  }
]
```

### Scenario 3

**Customer** — Check delay compensation for ORD000009

**Agent** — ORD000009 was delivered in 67 minutes against a promised 37 minutes. Delay: 30 minutes. Calculated wallet credit: ₹50 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 24 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000009"
    },
    "observation": {
      "order_id": "ORD000009",
      "promised_eta_min": 37,
      "actual_delivery_min": 67,
      "order_value_inr": 204,
      "payment_mode": "Card"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000009"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000009",
      "delay_min": 30,
      "compensation_inr": 50,
      "policy_id": "P01"
    }
  }
]
```

### Scenario 4

**Customer** — Check delay compensation for ORD000001

**Agent** — ORD000001 was delivered in 60 minutes against a promised 31 minutes. Delay: 29 minutes. Calculated wallet credit: ₹0 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 24 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000001"
    },
    "observation": {
      "order_id": "ORD000001",
      "promised_eta_min": 31,
      "actual_delivery_min": 60,
      "order_value_inr": 334,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000001"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000001",
      "delay_min": 29,
      "compensation_inr": 0,
      "policy_id": "P01"
    }
  }
]
```

### Scenario 5

**Customer** — Check delay compensation for ORD000002

**Agent** — ORD000002 was delivered in 37 minutes against a promised 29 minutes. Delay: 8 minutes. Calculated wallet credit: ₹0 [P01].

Actions — get_order_details → check_delay_compensation. Buffer after reply — 24 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000002"
    },
    "observation": {
      "order_id": "ORD000002",
      "promised_eta_min": 29,
      "actual_delivery_min": 37,
      "order_value_inr": 688,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Apply the P01 delay thresholds.",
    "action": "check_delay_compensation",
    "action_input": {
      "order_id": "ORD000002"
    },
    "observation": {
      "ok": true,
      "order_id": "ORD000002",
      "delay_min": 8,
      "compensation_inr": 0,
      "policy_id": "P01"
    }
  }
]
```

### Scenario 6

**Customer** — ORD999999

**Agent** — Sorry, I couldn't find that order. Please check the order ID.

Actions — get_order_details. Buffer after reply — 12 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Check the requested order.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD999999"
    },
    "observation": {
      "ok": false,
      "error": {
        "code": "not_found",
        "message": "Sorry, I couldn't find that order. Please check the order ID."
      }
    }
  }
]
```

### Scenario 7

**Customer** — ORD00026

**Agent** — Please provide ORD followed by exactly six digits.

Actions — respond. Buffer after reply — 9 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Reply directly without running a tool.",
    "action": "respond",
    "action_input": {},
    "observation": {
      "response": "Please provide ORD followed by exactly six digits."
    }
  }
]
```

### Scenario 8

**Customer** — How long does a card refund take?

**Agent** — Closest policy match (relevance unverified): Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]

Actions — search_policy. Buffer after reply — 57 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Check the handbook for supporting evidence.",
    "action": "search_policy",
    "action_input": {
      "query": "How long does a card refund take?",
      "memory_turns": []
    },
    "observation": {
      "ok": true,
      "answer": "Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]",
      "score": 0.7221833677584557,
      "citation": "P02",
      "notice": "Similarity measures relevance, not verified correctness.",
      "ranked_ids": [
        "P02",
        "P01",
        "P05"
      ]
    }
  }
]
```

## Additional Part B integration check

**Customer** — What is the refund risk for ORD000266?

**Agent** — ORD000266 was delivered in 134 minutes against a promised 30 minutes. Predicted refund-request probability: 80.14% (v2, threshold 20%). Flagged for human review. No refund decision was made.

Actions — get_order_details → predict_refund_risk. Buffer after reply — 34 words.
Older messages omitted — no. Vector matches (turn and cosine) — none.

```json
[
  {
    "thought": "Read the synthetic order record.",
    "action": "get_order_details",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    }
  },
  {
    "thought": "Estimate refund-request risk for review.",
    "action": "predict_refund_risk",
    "action_input": {
      "order_id": "ORD000266"
    },
    "observation": {
      "ok": true,
      "classification": "high",
      "order_id": "ORD000266",
      "model_version": "v2",
      "probability": 0.8013577461242676,
      "threshold": 0.2,
      "human_review": true,
      "explanation": "delay_min +1.845, delay_ratio +1.074, actual_delivery_min +0.784 (log-odds contributions)"
    }
  }
]
```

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
