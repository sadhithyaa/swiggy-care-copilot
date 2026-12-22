"""Capture only explicit synthetic fixtures from a running loopback server."""
import json
from datetime import datetime, timezone
from time import perf_counter
from uuid import uuid4

import httpx

from .data import PROCESSED, ROOT, read_orders


def capture() -> None:
    orders = read_orders(PROCESSED / "orders_clean.csv").drop(columns="refund_requested")
    examples = [orders.loc[orders.order_id == oid].iloc[0].to_dict()
                for oid in ("ORD000266", "ORD000002")]
    sid = "demo_" + uuid4().hex
    cases = [
        ("/health", None, 200),
        ("/predict-risk", examples[0], 200),
        ("/predict-risk", examples[1], 200),
        ("/predict-risk", {"order_id": "ORD00026"}, 422),
        ("/triage", {"text": "my order has not arrived and it is late"}, 200),
        ("/triage", {"text": "The food was cold and tasted stale when it arrived"}, 200),
        ("/triage", {"text": "   "}, 422),
        ("/ask", {"session_id": sid, "message": "My order ORD000266 was very late."}, 200),
        ("/ask", {"session_id": sid, "message": "Will I get any compensation for it?"}, 200),
        ("/ask", {"session_id": sid, "message": "How long does a card refund take?"}, 200),
        ("/ask", {"session_id": "bad session", "message": "Hi"}, 422),
    ]
    sections = [f"""# Part F · Executed local API requests

Captured {datetime.now(timezone.utc).isoformat()} on Windows using the existing CPU environment.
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
"""]
    with httpx.Client(base_url="http://127.0.0.1:8000", timeout=60, trust_env=False) as client:
        for i, (path, payload, expected) in enumerate(cases, 1):
            method = "GET" if payload is None else "POST"
            start = perf_counter()
            resp = client.get(path) if payload is None else client.post(path, json=payload)
            ms = (perf_counter()-start)*1000
            body = resp.json()
            if resp.status_code != expected:
                raise RuntimeError((path, resp.status_code, body))
            request = "No request body." if payload is None else (
                "Request\n\n```json\n" + json.dumps(payload, indent=2) + "\n```")
            sections.append(f"""## {i}. {method} {path}

HTTP {resp.status_code} · {ms:.3f} ms round trip · {resp.headers['X-Processing-Ms']} ms processing
· Request ID `{resp.headers['X-Request-ID']}`

{request}

Response

```json
{json.dumps(body, ensure_ascii=False, indent=2)}
```
""")
            print(i, path, resp.status_code, round(ms, 3), str(body)[:190])
    b = json.loads((ROOT / "docs/benchmark.json").read_text())
    sections.append(f"""## Local batch and real-time comparison

Command `.venv/Scripts/python.exe -W error -m src.benchmark` using the same thread settings.
Python {b['python']}. No HTTP or model loading in these timings.
The input is the cleaned CSV in file order with only refund_requested removed.
One warm-up and a 20-row parity check preceded timing. Batch timing includes input
CSV reading, feature construction, inference, explanations and writing a new output CSV.

| Measurement | Observed |
|---|---:|
| First 100 individual calls | {b['single_total_ms']:.6f} ms |
| Mean single call | {b['single_mean_ms']:.6f} ms |
| One batch of {b['orders']:,} | {b['batch_ms']:.6f} ms |
| Batch per order | {b['batch_mean_ms']:.8f} ms |
| Max absolute error, 20 in memory (limit 1e-9) | {b['memory_max_error_20']} |
| Max absolute error, 4,000 after CSV reload (limit 1e-6) | {b['csv_max_error_4000']} |

A single call serves an immediate review request without waiting to collect other orders.
Batch scoring suits scheduled queue preparation and amortizes feature construction.
This local batch cost less per order, but the single trial does not predict performance under load.
The benchmark verifies matching order IDs and row counts before comparing scores.
""")
    (ROOT / "docs/api_log.md").write_text("\n".join(sections), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    capture()
