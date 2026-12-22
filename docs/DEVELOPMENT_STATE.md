# Local checkpoint · Part A only

Work from C:\Users\S.ADHITHYAA\Documents\swiggy-care-copilot in PowerShell.
Existing Python 3.11.9 virtual environment with NumPy 2.4.6 and pandas 3.1.2. No dependencies installed. requirements.txt pins the existing libraries. Tests use unittest.

## Commands and verification

Inspected with `git status -sb`, `git log -3 --oneline`, `Get-FileHash src/generate_data.py,data/raw/*` and `.venv/Scripts/python.exe -V`. Ran `git init -b main` after confirming no repository existed. Read raw inputs directly with pandas. Never regenerate over the preserved inputs.

Run these commands from the project root to reproduce the outputs and checks.

```powershell
.venv/Scripts/python.exe -W error -m src.part_a
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
```

The first run passed nine tests with deprecation warnings. Updated weekday accessors to day_of_week and repeated with warnings as errors. All nine passed in 0.892 seconds. See [progress](PROJECT_PROGRESS.md) for output shapes, validation and file inventory. The source integrity test uses the original SHA-256 hashes. Use `git log -1 --oneline` to identify the local checkpoint.

## Scope and next step

Review [feature definitions](data_audit.md) and [findings](eda_findings.md), especially the signed delay ratio and right-closed bands. Full-data cleaning is a descriptive simplification. Segmentation has not been performed. No scaling or target transformation occurred. The exported table retains metadata and is not a ready-to-fit predictor matrix. Wait for explicit approval before Part B. No push.

## Part B checkpoint · supersedes the Part A pause

The same Python 3.11.9 environment retains NumPy 2.4.6 and pandas 3.1.2. Installed scikit-learn 1.8.0, XGBoost 3.2.0, SciPy 1.17.1, joblib 1.5.3 and threadpoolctl 3.6.0. pip freeze also recorded python-dateutil 4.0.0 and tzdata 2026.6. No separate specification file was found. Followed the Part B instructions supplied in chat.

### Commands and reproduction

Inspected git status -sb, git log -4 --oneline, git ls-files -co --exclude-standard, the Python sources and processed data. Nine original tests passed before modelling. Used pip install with the five pins above, pip check and pip freeze. To reproduce sequentially from the existing Part A exports, run in PowerShell from this repository. The training and reporting commands replace derived Part B artifacts.

```powershell
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m src.segments
.venv/Scripts/python.exe -m src.train
.venv/Scripts/python.exe -m src.evaluate
.venv/Scripts/python.exe -m src.report
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
```

Early attempts to import scikit-learn during installation and evaluate before training finished failed. Both succeeded after their prerequisites completed. Reporting refreshes segmentation and checks champion and threshold. All 16 tests passed, including original source hashes and deterministic Part A exports. See PROJECT_PROGRESS.md for file inventory and numeric checks.

### Inference contract

Import load_model, predict_one and predict_batch from src.predict. Use v1 or v2 with load_model. For single and batch calls supply the columns of orders_clean.csv except refund_requested. Use ISO dates, complete fields and a mapped customer ID. For example, in a fresh Python process after training:

```python
import pandas as pd
from src.predict import predict_one, predict_batch
orders = pd.read_csv("data/processed/orders_clean.csv").drop(columns="refund_requested")
print(predict_one(orders.iloc[0].to_dict()))
orders.head(32).to_csv("input_example.csv", index=False, mode="x")
predictions = predict_batch("input_example.csv", "predictions_example.csv")
```

Use new output paths. A missing feature, unexpected category or unmapped customer raises ValueError before export. Route unknown customers to manual assistance. The mapping is descriptive and excluded from fitting. The explanation gives the three largest absolute XGBoost log-odds contributions. A review flag never rejects or approves a refund. Restart inference after artifact replacement because models and mappings are cached.

### Open limitations and next step

Read the modelling report before reuse. This is a post-delivery synthetic estimate. Small Tier-2 sample, repeated customers across partitions, non-nested selection and threshold tuning on the holdout limit generalization. No live use or publication. Next step is user review of Part B. Wait for explicit approval before beginning Part C.

## Part C checkpoint · replaces the Part B pause

Inspected git status -sb, git log -3 --oneline, git ls-files, the generator and ticket distribution. Preserved main history. The initial uncapped baseline test process ran slowly and was stopped after successful capped reruns. Set two threads for this CPU. The pre-change run with -B passed all 16 tests in 1.909 seconds. The combined run passed all 24 in 12.139 seconds.

Installed nltk==3.9.2 torch==2.8.0 transformers==4.57.3 sentence-transformers==5.1.2 huggingface-hub==0.36.2 with the existing requirements. Recorded resolved packages via pip freeze in requirements.txt. pip check reported no broken requirements. Python 3.11.9, CPU only.

### Replay on Windows

From the existing project root with the virtual environment in place, use the pinned requirements for installation. Running training replaces the Part C derived files. Download requires internet on a fresh clone. The local encoder cache is ignored and checked against the official weight digest.

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
.venv/Scripts/python.exe -m pip install -r requirements.txt
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m src.minilm
.venv/Scripts/python.exe -m src.train_tickets
.venv/Scripts/python.exe -m src.ticket_report
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
```

Call src.triage.classify_ticket(text) for category, confidence and human_review. Invalid or empty input raises ValueError. Restart after retraining to clear cached models. The selected neural classifier requires the exact local encoder snapshot. No alternative embeddings are used. Trust only project-generated checkpoints.

See PROJECT_PROGRESS.md for file inventory and metrics and text_report.md for training, confusion matrices, errors and limits. No open test failures. The 0.60 review cutoff is provisional. Next step is review of Part C, including repeated-template bias and routing of multi-issue messages. No Part D work until explicit approval.

## Part D checkpoint · awaiting review

Preflight used git status -sb, git log -3 --oneline, git ls-files, handbook and state inspection, pip check and a 24-test baseline. Used the same Python 3.11.9 environment with sentence-transformers 5.1.2, torch 2.8.0, NumPy 2.4.6 and scikit-learn 1.8.0. Requirements unchanged. Use the Part C snapshot instructions for a fresh checkout.

### Reproduction

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
.venv/Scripts/python.exe -m src.policy_store
.venv/Scripts/python.exe -W error -m src.rag_eval
.venv/Scripts/python.exe -W error -m src.rag_report
.venv/Scripts/python.exe -W error -m unittest discover -s tests
```

Skip the first command when using the committed stores. It rebuilds the derived policy vectors only. Import retrieve, build_prompt, mock_llm and answer from src.rag. answer returns a dictionary containing answer, evidence, score and citation. A refusal has a null citation even though the ranked evidence remains available for review. This is an extractive Python mock with no paid service. History is optional prompt data, not persistent memory.

Final validation passed 35 tests. See PROJECT_PROGRESS.md for file inventory and counts. The 0.25 cutoff was evaluated on the same 15 questions used to choose it. Two unrelated first hits survive it. Review docs/rag_report.md before approving any Part E work.

## Part E checkpoint · awaiting explicit review

Windows Python 3.11.9, existing pinned dependencies and shared cached MiniLM model. No packages installed. Inspected git status -sb, git log -5 --oneline, git ls-files, prior state, model interfaces and P01. Checked raw and cleaned CSV rows against the supplied scenarios. The original 35 tests passed before changes. A first console replay hit cp1252 encoding on the rupee symbol. The UTF-8 replay and report completed successfully.

### Local replay and validation

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -B -m pip check
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
.venv/Scripts/python.exe -W error -m src.agent_report
```

Import Memory from src.memory and run_agent from src.agent. Use one Memory instance per session. Pass it to run_agent(message, session) for sequential turns. The return fields are response, trace, recalled, buffer_tokens and dropped. Internal respond, get_facts and recall entries represent local actions. Tool observations omit unnecessary customer fields. Keep history and traces private. No authorization, server, persistent session database or payouts are implemented.

The latest suite passed all 47 tests including 12 new integration tests. See PROJECT_PROGRESS.md and agent_report.md for replay metrics and limitations. Next step is explicit review of Part E. Do not start Part F without approval.

## Part F · Final local assignment checkpoint

Work continued in the Documents checkout at 8fa2bbb. Inspected Git history and files, existing callable interfaces, reports, inputs and local cache. No separate original assignment document was in the repository. Audited against the supplied Part F specification and prior briefs. The initial README, notebooks directory and standalone llm module were absent. Added a model card and setup guide, a runnable verification notebook and a readiness adapter that calls the existing deterministic mock.

Python 3.11.9 on Windows, CPU only. Installed FastAPI 0.121.3, Pydantic 2.12.5, Starlette 0.50.0, Uvicorn 0.38.0 and HTTPX 0.28.1 into the existing environment with prior pins preserved. The initial AnyIO 4.16.0 exposed a Starlette TestClient deprecation under -W error. Pinned AnyIO 4.11.0, reran pip check, refreshed the HTTP record and kept warnings enabled. No existing tests changed. The final 13 API tests and full 60-test suite passed. A static import audit covered 39 Python files and matched imported external packages to requirements.txt. Installed versions matched all 49 pins.

### Commands executed for validation and reproducibility

```powershell
$env:OMP_NUM_THREADS='2'
$env:MKL_NUM_THREADS='2'
$env:OPENBLAS_NUM_THREADS='2'
$env:PYTHONUTF8='1'
.venv/Scripts/python.exe -m pip check
.venv/Scripts/python.exe -m src.verify_artifacts
.venv/Scripts/python.exe -W error -m src.benchmark
.venv/Scripts/python.exe -m uvicorn app:app --host 127.0.0.1 --port 8000 --workers 1 --no-access-log
# Second terminal during server operation
.venv/Scripts/python.exe -W error -m src.api_evidence
# After stopping the server
.venv/Scripts/python.exe -W error -m unittest discover -s tests -v
```

The benchmark and capture refresh docs/benchmark.json and docs/api_log.md. The notebook code cells were executed in order with Python in the existing virtual environment. The verification used that environment rather than a second clean installation. Fresh checkouts require the pinned public MiniLM snapshot as documented in README.md.

All required source files, seven reports and requested directories were present and nonempty. See PROJECT_PROGRESS.md for changed files and measured timings. The frozen startup probes do not detect later drift. Sessions expire lazily and are local to one worker. Caller-selected session keys are not user authentication. Monitoring recommendations are proposals. No unresolved test failures. The next step is user review only. Do not publish or begin additional features without explicit approval.
