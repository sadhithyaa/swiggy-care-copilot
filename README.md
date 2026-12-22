# Swiggy Care Copilot

Local academic prototype for customer-care decision support. It uses synthetic data generated on this machine and has no connection to Swiggy production systems. It cannot issue compensation, reject refunds or access live accounts. Use only synthetic requests on loopback.

[HTTP evidence and benchmark](docs/api_log.md) · [Model registry](models/model_registry.md) · [Development and replay instructions](docs/DEVELOPMENT_STATE.md) · [Verification notebook](notebooks/verify_deployment.ipynb)

## Run locally

Verified on Windows with Python 3.11.9, CPU inference, two math threads and one Uvicorn worker. No GPU or API keys are required. Use the repository root as the working directory. In a fresh checkout, install 64-bit CPython 3.11.9 and point the first command at that interpreter if its installation path differs. Keep the existing virtual environment if present.

```powershell
if (!(Test-Path .venv/Scripts/python.exe)) {
    & "$env:LOCALAPPDATA/Programs/Python/Python311/python.exe" -m venv .venv
}
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m src.minilm
.venv/Scripts/python.exe -m src.verify_artifacts
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
.venv/Scripts/python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
```

A fresh installation needs network access for packages and the pinned public encoder snapshot. The encoder cache is deliberately outside Git. The download command checks existing weights and skips cached files. Model inference uses local files only. Do not run the generator over the preserved source data. No training is needed to start the API. Use only trusted checkpoints and verify them before loading.

Open [interactive API documentation](http://127.0.0.1:8000/docs), [OpenAPI JSON](http://127.0.0.1:8000/openapi.json) or [health](http://127.0.0.1:8000/health). Stop the server with Ctrl+C.

### Exercise the API

| Route | Input | Output |
|---|---|---|
| GET /health | None | Startup probe status, API version, risk version and classifier, retrieval and agent availability |
| POST /predict-risk | One complete cleaned order without refund_requested | ID, probability, threshold, classification, model version and human_review |
| POST /triage | JSON text field | Original category, confidence and human_review |
| POST /ask | JSON message and session_id | Answer, session ID, public trace and observations |

Use the [recorded request bodies](docs/api_log.md) in Swagger. The prediction schema requires all 21 cleaned input fields, including is_high_value_order. Pass numeric JSON values, an ISO date, a mapped synthetic customer and no target. The model scores the supplied payload. It does not authenticate IDs or verify that submitted values match the order. To try a follow-up in a second PowerShell terminal:

```powershell
$base = 'http://127.0.0.1:8000'
Invoke-RestMethod "$base/health"
$sid = [guid]::NewGuid().ToString('N')
foreach ($message in @('My order ORD000266 was late.', 'Will I get any compensation for it?')) {
    $body = @{session_id=$sid;message=$message} | ConvertTo-Json
    Invoke-RestMethod "$base/ask" -Method Post -ContentType 'application/json' -Body $body
}
```

Startup runs a real prediction and classification, verifies a cited P02 passage and an empty-context refusal, and checks P01 compensation in a disposable session. Health is a startup snapshot. A failed check yields degraded status and HTTP 503. The agent is marked ready only if all dependencies passed. Restore the missing files and restart to rerun checks.

Validation errors return 422, capacity errors 429, unavailable services 503 and unexpected failures a generic 500. Request errors include error, message, request_id and fields. An unknown order or unsupported policy in a valid conversation can produce a normal 200 reply with a refusal. Request IDs and server processing time are exposed in X-Request-ID and X-Processing-Ms. JSON logs contain UTC time, ID, method, route template, status, duration and error class. The documented command disables default access logs. Bodies, query strings, credentials, session IDs and order details are excluded. Responses and public traces can still contain user-provided details, so treat them as private.

### Session ownership

Supply an opaque, unique session ID with 1–64 characters. Start with an ASCII letter or digit and use letters, digits, underscores or hyphens. Each active ID gets its own Part E Memory. One process-wide lock serializes agent work and eviction, trading concurrency for simple consistency. Failed agent turns roll back appended entries and facts. No session survives a restart.

| Environment variable | Default | Behaviour |
|---|---:|---|
| CARE_MAX_SESSIONS | 64 | Reject new sessions at capacity |
| CARE_IDLE_SECONDS | 1800 | Remove idle entries on the next agent request |
| CARE_MAX_TURNS | 100 | Reject additional turns until expiry or a new session |

Use positive integers and restart after changes. Session IDs are lookup keys. Reusing an ID accesses the same history. There is no authentication, ownership check, durable persistence or cross-worker synchronization. Keep the service off shared networks. The model and query caches are process-local and separate from session memory. Session expiry does not guarantee secure erasure.

## Model Card

### Intended use and data

This project supports review of completed synthetic food-delivery orders, ticket routing and handbook lookup. The original [seed-2604 generator](src/generate_data.py) created 4,080 order records, 900 tickets and 12 synthetic policies. Removing 80 exact duplicates left 4,000 orders from 1,048 observed customers. There were 427 refund requests (10.675%). A request is neither a determination of entitlement nor evidence of fraud.

### Evaluated components

| Component | Measured result | Interpretation |
|---|---|---|
| XGBoost v2 | Mean five-fold training-partition ROC-AUC 0.7754, holdout ROC-AUC 0.7941 | Selected by validation ranking. Logistic v1 achieved 0.7642 mean CV AUC |
| Risk review at 0.20 | 100 of 800 flagged, 39 true positives, 61 false positives, 46 missed, precision 39.00%, recall 45.88% | Estimated ₹6,435 at ₹15 per FP and ₹120 per FN. The cutoff was selected on this test sample |
| K-Means | Three segments, silhouette 0.7000 | Full-population segments are descriptive metadata outside risk fitting |
| MiniLM + PyTorch MLP | 176/180 correct, macro-F1 0.9779 versus TF-IDF logistic 0.9500 | Six balanced categories. Scores below 0.60 prompt review. Confidence is uncalibrated |
| MiniLM policy retrieval | Section Hit@1 10/12 and Hit@3 11/12 | P01 wait question matched P04 and P12 escalation matched P03. Both passed the 0.25 cutoff |
| Deterministic Python mock | Three local out-of-scope questions refused, zero in-scope refusals | Quotes only the first verified passage. An authentic citation can still be irrelevant |
| Rule-based agent | Eight scripted scenarios passed, 12-turn replay completed | Limited English patterns and weak vector matches can misroute other messages |

**High risk recommends human review. No automated denial is permitted.** A low score must not prevent a customer from requesting help. Post-delivery signals are unavailable at checkout. The risk split shares customers across partitions (733 of 800 test orders), and CV was reused for tuning and selection. Evaluate a fresh time split and unseen customers before extending use. For tickets, 55 holdout messages exactly matched training strings and 105 matched after preprocessing. The same holdout selected the classifier. The retrieval threshold was selected using the same 15 questions. These academic measurements do not establish production performance.

### Fairness at the review threshold

| City tier | Orders | Actual requests | Flagged | Review share | Recall | Precision |
|---|---:|---:|---:|---:|---:|---:|
| Metro | 634 | 67 | 69 | 10.88% | 43.28% | 42.03% |
| Tier-2 | 166 | 18 | 31 | 18.67% | 55.56% | 32.26% |

Tier-2 review share was 7.79 percentage points higher and precision 9.77 points lower. Only 18 positive Tier-2 orders make these estimates indicative. Audit unnecessary reviews and waiting times, gather more labeled cases, check location proxies and support appeal before any real deployment. This comparison alone cannot demonstrate fairness.

## Monitoring

These are **proposed triggers** for future monitoring. No production limits have been validated and no live alerting is enabled.

| Signal | Proposed trigger | Response |
|---|---|---|
| Ticket macro-F1 | Below 0.90 over 300 newly reviewed tickets | Inspect errors by category and template family. Re-evaluate on novel messages |
| Delivery delay drift | Population stability index above 0.20 in 1,000 orders versus training bins | Check changed units and missing data first. Revalidate on recent orders |
| Review quality | Precision below 0.30 or recall below 0.35 over 1,000 labeled orders | Inspect calibration, tier gaps and review capacity. Re-estimate cutoffs on independent data |
| Policy accuracy | Hit@1 below 80% on 50 independently labeled queries or any invalid citation | Inspect source revision, rebuild changed passages and rerun refusal tests |
| API reliability | More than 2% 5xx in 15 minutes with at least 100 requests | Inspect sanitized logs and repeat readiness checks before restoring traffic |

Re-evaluate after handbook, schema or model changes. Consider retraining only after repeated performance degradation on representative, independently labeled samples and diagnosis of data issues. Compare a candidate with the incumbent on a new holdout, review subgroup effects and retain a rollback version.

## Versioning and reproduction

Git records code, documentation, synthetic fixtures and local model files. The [registry](models/model_registry.md) describes model_v1.pkl and model_v2.pkl. The ticket models use versioned filenames and [selection metadata](models/ticket_selection.json). [SHA-256 values](docs/artifacts.sha256.json) cover the generator, raw files, processed inputs and model artifacts. The verifier normalizes CRLF only in derived CSV and JSON files. The original raw bytes and generator are checked unchanged. MiniLM weights are verified against the revision and hash in src/minilm.py. DVC is a possible future extension and is not configured.

Reproduce the benchmark and HTTP log using the same thread settings. Run the capture with the server listening. These commands refresh only the corresponding evidence files. The benchmark uses temporary CSVs and compares every row by ID.

```powershell
.venv/Scripts/python.exe -W error -m src.benchmark
.venv/Scripts/python.exe -W error -m src.api_evidence
```

The [notebook](notebooks/verify_deployment.ipynb) inspects the captured data and repeats predictions without training. Its Python cells work with the project environment. A notebook viewer is optional. Historical offline training and evaluation commands are documented in [development state](docs/DEVELOPMENT_STATE.md).

## Responsible AI checklist

| Consideration | Status | Evidence and remaining work |
|---|---|---|
| Dataset representativeness | Not met | Synthetic orders and templated English tickets have no demonstrated real-world coverage |
| Missing values and outliers | Met | [Audit](docs/data_audit.md) documents 165 rating and 189 age imputations after deduplication, zero remaining nulls and 410 retained flagged orders |
| Bias and fairness | Partially met | Two city tiers evaluated. Small positive counts and untested groups limit conclusions |
| Cross-validation stability | Partially met | [Five-fold results](docs/modelling_report.md) show XGBoost AUC SD 0.0317. No independent customer-disjoint evaluation |
| Explainability | Partially met | Part B has per-order log-odds contributions and forest permutation scores. The public risk endpoint exposes only the recommendation and score |
| Customer privacy | Partially met | Synthetic inputs, log redaction tests and session separation. No authenticated access or secure deletion |
| Human oversight | Partially met | Review flags and no automatic rejection. No staffed review or appeal process |
| Monitoring and retraining | Partially met | Triggers and actions proposed above. No automated monitoring, retraining or validation in production |

## Evidence by assignment part

- A · [Data audit](docs/data_audit.md) and [EDA](docs/eda_findings.md)
- B · [Segmentation and risk modelling](docs/modelling_report.md)
- C · [Ticket comparison and confusion matrices](docs/text_report.md)
- D · [Policy retrieval and failures](docs/rag_report.md)
- E · [Agent scenarios, conversation and traces](docs/agent_report.md)
- F · [Actual HTTP executions](docs/api_log.md), [benchmark JSON](docs/benchmark.json) and [progress](docs/PROJECT_PROGRESS.md)
