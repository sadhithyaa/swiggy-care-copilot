# Local architecture

Offline jobs read immutable inputs and write derived tables under data/processed. Only training jobs fit transformations. Local trusted model artifacts go under models. API workers perform inference only. One loopback FastAPI process owns bounded session memory and SQLite activity records. Vite proxies /api to that process. No production connections, account actions, payouts or refund rejection.

Verification sequence follows inventory, locked setup, raw provenance and cleaning, held-out risk and cluster evaluation, ticket comparison, policy retrieval evaluation, transcript replay, API integration, browser integration and clean rebuild. Independent fixture tests are distinct from assignment acceptance.
