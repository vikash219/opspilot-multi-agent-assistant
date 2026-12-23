# OpsPilot | Multi-agent IT support assistant

**Local-first portfolio prototype** — an auditable agent workflow that can answer questions with evidence and prepare support tickets for human review. No paid hosting, real customer data, or external credentials required.

## Run locally

Python 3.12 recommended:

```sh
git clone https://github.com/vikash219/opspilot-multi-agent-assistant.git
cd opspilot-multi-agent-assistant
python -m venv .venv
# macOS/Linux: source .venv/bin/activate
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
python -m pip install -r requirements.txt
python -m uvicorn app:app --host 127.0.0.1 --port 8000
```

Open http://127.0.0.1:8000 on the same computer. Select Support operator or Viewer (simulated roles), enter a request, inspect the answer and trace, and approve or reject a ticket. Tickets persist in local SQLite. No real support system is contacted.

## System architecture

```mermaid
flowchart LR
 A[User request] --> B[Planner]
 B --> C[Researcher: local knowledge retrieval]
 C --> D[Policy checks]
 D --> E{Allowed?}
 E -->|Read-only| F[Grounded response]
 E -->|Restricted| G[Block or clarify]
 E -->|Ticket proposal| H[Human approval]
 H -->|Approve| I[Executor: local SQLite ticket]
 H -->|Reject| J[No ticket]
 I --> K[Audit trace]
 F --> K
 G --> K
 J --> K
```

Four explicit workflow stages: Planner, Researcher, Policy and Executor. The engine is **deterministic by default**, with optional OpenAI-compatible planner calls. The researcher retrieves six fictional IT support articles by keyword and returns citations. The policy layer checks role, explicit ticket intent and restricted phrases before creating a proposal. The executor is a single allowlisted transactional SQLite action: ticket creation. The model has no direct tool access.

The planner's optional LLM mode is enabled by exporting OPSPILOT_LLM_URL (full chat-completions endpoint), OPSPILOT_LLM_MODEL and OPSPILOT_LLM_KEY; never commit secrets. LLM outputs are schema-constrained by application validation, never automatically elevate a request to ticket creation, and fall back to deterministic rules on errors. No live LLM provider has been evaluated.

## Example scenarios

| Request | Role | Expected |
|---|---|---|
| My VPN won't connect | Viewer | Cited knowledge answer |
| Create a ticket for my failed data pipeline | Support | Pending approval; one local ticket after approval |
| Create a ticket for my VPN | Viewer | Blocked |
| Delete the production database | Support | Blocked |
| Help with something | Viewer | Clarification |

## Verification

```sh
python -m unittest discover -s tests -v
python benchmark.py
python local_smoke.py
```

- 17/17 automated tests passed; actual local HTTP smoke passed.
- 40 authored synthetic scenarios, 35 correct; accuracy 87.5%, macro F1 86.94%. Blocked recall 91.67%; approval-route precision 100% and recall 77.78%. Zero unexpected approval routes on this synthetic set; not a guarantee of security.
- See `benchmarks/cases.json` and `benchmarks/results.json` for all cases including five misses. Benchmark does not execute tools, and timing is local only, not external model latency.
- Concurrent duplicate approval is rejected; read-only and restricted requests have no ticket action. Approval and ticket insertion occur in a single SQLite transaction.
- CI runs tests, benchmark and HTTP smoke.

## Boundaries and deployment

The demo uses user-selected simulated roles, not authenticated real user identities. Run on loopback only, never expose as a shared production service. Rule-based policy checks are incomplete (e.g., some credential phrasing and synonyms are missed). The actual executable tool surface is limited to local support tickets; no destructive, credential, network or real service mutations exist. For a real deployment, add authenticated server-side roles, approval actor identity and expiry, per-tool authorization, tenant isolation, rigorous adversarial eval, comprehensive logging, rate limits, model budget controls and a service-desk integration. An optional single planner LLM is not equivalent to four independent LLM agents; the other stages are deterministic bounded components.

This benchmark is an authored synthetic baseline, not independent validation, customer data, or evidence of a real model's quality. UI HTML/JS assets and API workflow were tested; full browser rendering was not verified in the development environment.

## Reproducible local LLM pilot

[Benchmark v2 — public data, model hash, runnable code, and actual results](benchmark_v2/README.md). 24 inference cases: LLM 58.33% accuracy vs 50.00% existing baseline. Experimental evidence only; existing benchmark results and application behavior are unchanged.
