# Implementation and verification plan

This is a development plan based on the chat brief. Authoritative assignment capture is pending. Do not infer grading criteria or raw schemas from this plan.

| Stage | Work | Evidence required before completion |
| --- | --- | --- |
| 1 | Reconcile the supplied source bundle against Parts A–F | Check full 100-mark text, generator, policy sections P01–P12, 12 queries, ID and tool rules, 12 turns, eight scenarios and API constraints. Compare original and copied generator bytes and record hashes. |
| 2 | Isolate CPU dependencies and establish services | Clean install, import checks, frontend production build and version locks |
| 3 | Preserve generator, run with seed 2604 and prepare data | Compare repeated raw hashes, reconcile counts and audit nulls, duplicates, outliers, distributions, imputation and feature availability |
| 4 | Fit risk and segmentation pipelines | Stratified holdout, five-fold training and tuning, all three estimators, held-out metrics, costs, fairness, explanations, baseline/champion reload and batch parity. Evaluate scaled K-Means for 2 through 6 and reconcile order-weighted rates |
| 5 | Compare ticket classifiers | Document preprocessing, manual TF-IDF and BoW. Verify TF-IDF logistic and MiniLM MLP reloads, confusion matrices, class metrics, errors and uncertain routing |
| 6 | Index handbook and run retrieval evaluation | Compare both chunkers on all supplied queries, check persisted cosine top-k, citations, mock behaviour and exact refusal |
| 7 | Integrate agent tools and bounded memory | Replay all eight scenarios and 12 turns. Test invalid IDs, isolation, recall, compensation and safe traces |
| 8 | Serve FastAPI | Validate typed contracts, status codes, logging and timing with real service integration tests. Benchmark batch and single calls on equivalent inputs |
| 9 | Connect eight dashboard modules | Verify controls, accessible states, API failures, empty data and responsive layouts against local services |
| 10 | Audit delivery | Rebuild from clean checkout, run full suite, reconcile metrics, model card, monitoring, responsible AI, reports, secrets and local main history |

Keep each milestone's file list, command results and open issues in PROJECT_PROGRESS.md. Do not publish.
