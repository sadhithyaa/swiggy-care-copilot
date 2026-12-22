# Part A · Ready for review

The specified Documents project had no Git history. Initialized main and preserved the existing environment, generator and three raw files. SHA-256 checks matched the four pre-run digests. The generator was never run or edited.

## Deliverables

- Added src/data.py, src/features.py and src/part_a.py for loading, audit, cleaning, feature engineering and reproducible exports.
- Produced data/processed/orders_clean.csv and data/processed/orders_model.csv.
- Generated [audit](data_audit.md) and [EDA](eda_findings.md). Added this log, [development state](DEVELOPMENT_STATE.md), tests/test_part_a.py, .gitignore, .gitattributes and requirements.txt.
- Raw orders 4,080 × 21 with 80 exact duplicates and 364 missing cells (169 ratings and 195 ages). Tickets 900 × 4 with no missing cells, exact duplicates or unmatched orders.
- After removing duplicates, filled 165 ratings and 189 ages. Retained 410 orders above ₹705. Cleaned orders 4,000 × 22. Engineered orders 4,000 × 39. Both have 4,000 unique IDs and no missing cells. All 427 positive labels retained.
- Nine tests passed with warnings treated as errors. Verified boundaries, invalid input handling, unchanged numeric scales, target independence and exact reproducibility of CSV and report bytes.

No unresolved Part A failures. Await user review and explicit approval before starting Part B.

## Part B · Completed locally, pending review

The Part B request supplied the acceptance criteria. No separate original assignment document was present. Inspected main at cc2292f, read Part A code, checked aligned 4,000-row outputs and ran all nine original tests before implementation.

- Added src/segments.py and data/processed/customer_segments.csv. Three groups cover 1,048 observed customers. models/segmenter.pkl and models/customer_mapping.csv preserve the fitted pipeline and lookup.
- Added src/risk.py, src/train.py, src/evaluate.py, src/report.py and src/predict.py. Saved models/model_v1.pkl, model_v2.pkl, model_forest.pkl, model_xgb.pkl and cv.csv under models. Updated requirements.txt.
- Generated [modelling report](modelling_report.md) and [registry](../models/model_registry.md). XGBoost led on five-fold validation AUC (0.7754). Review cutoff 0.20 yielded ₹6,435 estimated cost for 800 held-out orders.
- Added tests/test_part_b.py. All 16 tests passed in 4.150 seconds with warnings treated as errors. Max absolute error across 32 single vs batch predictions was zero in memory and after CSV reload. All 800 held-out probabilities matched within 1e-9. Generator and raw hashes and both Part A exports passed their original checks.
- Updated this log and [development state](DEVELOPMENT_STATE.md) with replay instructions, versions and limitations.

Only 18 Tier-2 positives, overlapping customers and test-set threshold selection limit conclusions. No unresolved test failures. Await review before Part C.

## Part C · Completed locally, pending review

Verified main at c319be8 and 16 passing Part A/B tests before changes. Raw tickets contain 900 rows with no missing values and 150 labels per class. No existing source, generator, raw file or Part A/B result changed.

- Added src/text.py, src/minilm.py, src/ticket_model.py, src/train_tickets.py, src/triage.py and src/ticket_report.py. Updated .gitignore and requirements.txt.
- Exported data/processed/ticket_bow.npz, ticket_tfidf.npz and ticket_embeddings.npy in original ticket order. Fitted 170 unigrams on training tickets. Verified 900 × 384 genuine MiniLM vectors.
- Saved models/ticket_tfidf_v1.pkl, models/ticket_mlp_v1.pt and models/ticket_selection.json. The encoder cache is local and excluded from Git.
- Added tests/test_part_c.py and [text report](text_report.md). Updated this log and [development state](DEVELOPMENT_STATE.md).
- TF-IDF logistic accuracy 95.00%, macro F1 0.950050. MiniLM MLP accuracy 97.78%, macro F1 0.977866. Selected MLP. Required query returned late_delivery with confidence 0.999998. Both classifiers share one 180-row holdout.
- All 24 tests passed with warnings as errors in 12.139 seconds, including raw hashes, order predictions, embedding replay and checkpoint inference. pip check passed.

No unresolved test failures. Synthetic template reuse (105 processed holdout messages also seen in training), uncalibrated confidence and multiple issues per ticket limit interpretation. Wait for user review and approval before Part D.

## Part D · Implemented and evaluated

Verified clean main at 7c3b6a7, the preserved 12-section handbook and cached encoder. All 24 earlier tests passed before changes. No new dependencies. Added src/policy_store.py, src/rag.py, src/policy_cases.py, src/rag_eval.py, src/rag_report.py, prompts/system_prompt.md and tests/test_part_d.py. Created data/processed/policy_sections.json, data/processed/policy_fixed.json and [evaluation report](rag_report.md). Updated this log and DEVELOPMENT_STATE.md.

- Stored 12 complete sections and 16 fixed windows with 384-dimensional MiniLM vectors. All 66 section pairs agreed with sklearn to within 5.56e-16.
- Assignment Hit@1 and Hit@3 counts out of 12 were 10 and 11 for sections, 8 and 11 for fixed windows, 5 and 9 for keywords.
- The common 0.25 cutoff refused all three separate local out-of-scope cases and no assignment questions. Two incorrect first matches passed the cutoff. The wait question returned P04 instead of P01 and the escalation question returned P03 instead of P12.
- All 35 tests passed with warnings treated as errors in 13.228 seconds. The tests record observed ranking errors rather than assuming perfect retrieval.

Next step is user review. No Part E until approval.

## Part E · Completed and awaiting review

Verified main at d94307b with a clean tree, 35 passing baseline tests and no dependency conflicts. No standalone assignment file was present. Used the supplied Part E brief and the original P01 handbook. Raw and cleaned times matched all five numeric cases. Parts A–D, requirements, data and checkpoints were unchanged.

Added src/tools.py, src/memory.py, src/agent.py, src/agent_cases.py, src/agent_report.py, tests/test_part_e.py and [agent report](agent_report.md). Updated this log and DEVELOPMENT_STATE.md. The report includes the exact 12-turn session, eight separate scenarios and a v2 risk check. All 21 saved trace arrays parsed successfully with 30 public action records.

- All eight scenarios passed. ORD000266 was 104 minutes late with a calculated ₹100 P01 credit. No financial action occurred.
- The prompt buffer peaked at 149 words. It began omitting older messages at turn 5. Turn 11 retained Aarav and ORD000266. Turn 12 recalled turn 6 first (cosine 0.555209). All 24 messages remained in session history.
- Full suite with warnings as errors passed 47/47 in 11.547 seconds. No unresolved test failures.

Routing is English and rule based. Memory is in-process and the full history is unbounded. Similarity does not establish policy correctness. Review Part E before any Part F work.

## Part F · API and local deployment

Verified a clean main at 8fa2bbb and all 47 existing tests before work. The original generator and raw data matched cc2292f. No prior implementation, model, dataset or evaluation report was replaced. No retraining or external deployment.

- Added app.py, src/api_models.py, src/sessions.py and src/llm.py. The latter checks existing mock grounding and refusal from Part D. The four HTTP routes use the earlier services.
- Added src/api_evidence.py, src/benchmark.py, src/verify_artifacts.py, tests/test_part_f.py and notebooks/verify_deployment.ipynb. Updated requirements.txt, this log and DEVELOPMENT_STATE.md.
- Created [README](../README.md), [executed requests](api_log.md), [benchmark](benchmark.json) and [artifact manifest](artifacts.sha256.json).
- Verified one GET and ten POST requests over loopback, eight HTTP 200 and three deliberate HTTP 422 outcomes. Replayed the notebook cells and checked both real order probabilities and the agent follow-up. Server stopped after capture.
- The 100 warm predict_one calls averaged 9.909882 ms. One 4,000-row predict_batch run took 163.240000 ms including CSV I/O, or 0.040810 ms per order. Maximum absolute probability differences were zero for both 20 in memory and all 4,000 CSV rows.
- All 60 tests passed in 12.579 seconds with warnings as errors (9 A, 7 B, 8 C, 11 D, 12 E and 13 F). Dependency checks passed. The audit verified all 29 required paths, all README links, 49 dependency pins and 22 repository checksums plus the MiniLM weights.

Local academic scope only. No automated rejection, authentication, durable session storage, paid cloud deployment or dashboard. Prior evaluation limitations remain in the model card. Review the local checkpoint before any publication.
