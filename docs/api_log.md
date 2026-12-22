# Part F · Executed local API requests

Captured 2026-12-22T14:11:59.454662+00:00 on Windows using the existing CPU environment.
Only these synthetic examples are recorded. Server logs exclude bodies and session IDs.
Durations are single observations, including local HTTP overhead. Processing time comes
from the response header. The first GET includes connection setup.

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

Run `.venv/Scripts/python.exe -m src.api_evidence` in a second terminal to refresh this file.
The script uses a new synthetic session on each run. It verifies the expected statuses and
actual JSON before writing.

## 1. GET /health

HTTP 200 · 9.697 ms round trip · 1.441 ms processing
· Request ID `10c0bd6f1ae94599863e74d4cbbc10c1`

No request body.

Response

```json
{
  "status": "ok",
  "api_version": "1.0.0",
  "model_version": "v2",
  "ticket_classifier": true,
  "policy_retrieval": true,
  "agent": true
}
```

## 2. POST /predict-risk

HTTP 200 · 17.946 ms round trip · 16.311 ms processing
· Request ID `fd1d6dcf858244d48b614ea7cef7d504`

Request

```json
{
  "order_id": "ORD000266",
  "customer_id": "C0861",
  "order_date": "2026-05-08",
  "order_hour": 22,
  "city": "Bengaluru",
  "city_tier": "Metro",
  "cuisine_category": "North Indian",
  "membership_level": "Gold",
  "payment_mode": "UPI",
  "weather": "Clear",
  "items_count": 2,
  "order_value_inr": 406,
  "delivery_distance_km": 2.5,
  "promised_eta_min": 30,
  "actual_delivery_min": 134,
  "restaurant_rating": 3.7,
  "customer_age": 35.0,
  "customer_tenure_days": 899,
  "orders_last_90d": 15,
  "avg_order_value_inr": 338,
  "is_high_value_order": 0
}
```

Response

```json
{
  "order_id": "ORD000266",
  "probability": 0.8013577461242676,
  "threshold": 0.2,
  "classification": "high",
  "model_version": "v2",
  "human_review": true
}
```

## 3. POST /predict-risk

HTTP 200 · 12.494 ms round trip · 11.14 ms processing
· Request ID `9a941bb994bd44d98dacf02fd941b1ac`

Request

```json
{
  "order_id": "ORD000002",
  "customer_id": "C0973",
  "order_date": "2026-06-02",
  "order_hour": 16,
  "city": "Hyderabad",
  "city_tier": "Metro",
  "cuisine_category": "Fast Food",
  "membership_level": "Silver",
  "payment_mode": "UPI",
  "weather": "Rain",
  "items_count": 6,
  "order_value_inr": 688,
  "delivery_distance_km": 3.5,
  "promised_eta_min": 29,
  "actual_delivery_min": 37,
  "restaurant_rating": 3.2,
  "customer_age": 26.0,
  "customer_tenure_days": 347,
  "orders_last_90d": 8,
  "avg_order_value_inr": 811,
  "is_high_value_order": 0
}
```

Response

```json
{
  "order_id": "ORD000002",
  "probability": 0.0777181014418602,
  "threshold": 0.2,
  "classification": "below_threshold",
  "model_version": "v2",
  "human_review": false
}
```

## 4. POST /predict-risk

HTTP 422 · 1.903 ms round trip · 0.544 ms processing
· Request ID `c01b8f001d29436eba06d83b3e2fcaca`

Request

```json
{
  "order_id": "ORD00026"
}
```

Response

```json
{
  "error": "invalid_payload",
  "message": "Check required fields, formats and values.",
  "request_id": "c01b8f001d29436eba06d83b3e2fcaca",
  "fields": [
    "actual_delivery_min",
    "avg_order_value_inr",
    "city",
    "city_tier",
    "cuisine_category",
    "customer_age",
    "customer_id",
    "customer_tenure_days",
    "delivery_distance_km",
    "is_high_value_order",
    "items_count",
    "membership_level",
    "order_date",
    "order_hour",
    "order_id",
    "order_value_inr",
    "orders_last_90d",
    "payment_mode",
    "promised_eta_min",
    "restaurant_rating",
    "weather"
  ]
}
```

## 5. POST /triage

HTTP 200 · 15.994 ms round trip · 14.747 ms processing
· Request ID `991372e423fc4bb5856022100632da42`

Request

```json
{
  "text": "my order has not arrived and it is late"
}
```

Response

```json
{
  "category": "late_delivery",
  "confidence": 0.9999982118606567,
  "human_review": false
}
```

## 6. POST /triage

HTTP 200 · 14.094 ms round trip · 12.746 ms processing
· Request ID `8d1383af44bd41c79db42aee25409494`

Request

```json
{
  "text": "The food was cold and tasted stale when it arrived"
}
```

Response

```json
{
  "category": "food_quality",
  "confidence": 0.9999990463256836,
  "human_review": false
}
```

## 7. POST /triage

HTTP 422 · 1.772 ms round trip · 0.496 ms processing
· Request ID `549e163b55dc476db304bd64bee04e5c`

Request

```json
{
  "text": "   "
}
```

Response

```json
{
  "error": "invalid_payload",
  "message": "Check required fields, formats and values.",
  "request_id": "549e163b55dc476db304bd64bee04e5c",
  "fields": [
    "text"
  ]
}
```

## 8. POST /ask

HTTP 200 · 16.304 ms round trip · 14.676 ms processing
· Request ID `52b7c5c483fa42f499a1127e4e07172b`

Request

```json
{
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "message": "My order ORD000266 was very late."
}
```

Response

```json
{
  "answer": "ORD000266 was delivered in 134 minutes against a promised 30 minutes. Delay: 104 minutes. Calculated wallet credit: ₹100 [P01].",
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "trace": [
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
  ],
  "observations": [
    {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    },
    {
      "ok": true,
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  ]
}
```

## 9. POST /ask

HTTP 200 · 13.880 ms round trip · 12.513 ms processing
· Request ID `ae2d28bd5eba4f8786a1c3b253230fac`

Request

```json
{
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "message": "Will I get any compensation for it?"
}
```

Response

```json
{
  "answer": "ORD000266 was delivered in 134 minutes against a promised 30 minutes. Delay: 104 minutes. Calculated wallet credit: ₹100 [P01].",
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "trace": [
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
  ],
  "observations": [
    {
      "order_id": "ORD000266",
      "promised_eta_min": 30,
      "actual_delivery_min": 134,
      "order_value_inr": 406,
      "payment_mode": "UPI"
    },
    {
      "ok": true,
      "order_id": "ORD000266",
      "delay_min": 104,
      "compensation_inr": 100,
      "policy_id": "P01"
    }
  ]
}
```

## 10. POST /ask

HTTP 200 · 29.183 ms round trip · 27.677 ms processing
· Request ID `a573942597c64e66884a667821be5799`

Request

```json
{
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "message": "How long does a card refund take?"
}
```

Response

```json
{
  "answer": "Closest policy match (relevance unverified): Approved refunds go back to the original payment method. Wallet refunds are instant, UPI refunds take 2 to 3 business days, and card refunds take 5 to 7 business days. Refund timelines start when the refund is approved, not when the order was placed. [P02]",
  "session_id": "demo_c85be9698e0f41408f18e83ff44b2556",
  "trace": [
    {
      "thought": "Check the handbook for supporting evidence.",
      "action": "search_policy",
      "action_input": {
        "query": "How long does a card refund take?",
        "memory_turns": [
          1,
          2
        ]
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
  ],
  "observations": [
    {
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
  ]
}
```

## 11. POST /ask

HTTP 422 · 1.672 ms round trip · 0.478 ms processing
· Request ID `1fcaddbd80eb4fd68e91e9839a445dce`

Request

```json
{
  "session_id": "bad session",
  "message": "Hi"
}
```

Response

```json
{
  "error": "invalid_payload",
  "message": "Check required fields, formats and values.",
  "request_id": "1fcaddbd80eb4fd68e91e9839a445dce",
  "fields": [
    "session_id"
  ]
}
```

## Local batch and real-time comparison

Command `.venv/Scripts/python.exe -W error -m src.benchmark` using the same thread settings.
Python 3.11.9. No HTTP or model loading in these timings.
The input is the cleaned CSV in file order with only refund_requested removed.
One warm-up and a 20-row parity check preceded timing. Batch timing includes input
CSV reading, feature construction, inference, explanations and writing a new output CSV.

| Measurement | Observed |
|---|---:|
| First 100 individual calls | 990.988200 ms |
| Mean single call | 9.909882 ms |
| One batch of 4,000 | 163.240000 ms |
| Batch per order | 0.04081000 ms |
| Max absolute error, 20 in memory (limit 1e-9) | 0.0 |
| Max absolute error, 4,000 after CSV reload (limit 1e-6) | 0.0 |

A single call serves an immediate review request without waiting to collect other orders.
Batch scoring suits scheduled queue preparation and amortizes feature construction.
This local batch cost less per order, but the single trial does not predict performance under load.
The benchmark verifies matching order IDs and row counts before comparing scores.
