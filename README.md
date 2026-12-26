# SiteClause AI

Construction contract intelligence for evidence-backed document review, conflict detection, and human-approved RFI drafting.

This is an original, local-first portfolio application using fictional project data. It is not affiliated with or branded as Procore. The core demo is intentionally deterministic so every conclusion is inspectable and reproducible; live LLM inference and Procore access are explicit extension points, not fabricated capabilities.

Live demo: https://siteclause-ai.onrender.com

## Run locally

```bash
./scripts/start.sh
```

Then open http://localhost:5174. The API is at http://localhost:8001 and its health endpoint is http://localhost:8001/health. Override with `API_PORT=8000 FRONTEND_PORT=5173 ./scripts/start.sh` if those ports are free.

For cloud deployment, Render uses the included `render.yaml` and `Dockerfile`. Set `GROQ_API_KEY` for hosted generation. For cloud embeddings, set `EMBEDDING_API_URL` to an OpenAI-compatible `/v1` base URL and `EMBEDDING_API_KEY`; the embedding model must match the indexed vector model. No credentials are committed.

Manual startup:

```bash
cd backend && python3 -m venv .venv && . .venv/bin/activate && pip install -r requirements.txt && uvicorn app.main:app --reload --port 8000
cd frontend && npm install && npm run dev
```

## What works today

- Fictional Bayview Medical Center Expansion project dashboard
- Document library with revision-aware evidence
- Hybrid-style local retrieval using keyword scoring plus metadata filters
- Conflict detection for the 4,000 PSI vs 5,000 PSI concrete requirements
- Side-by-side source evidence review
- Structured RFI draft generation from a conflict
- Human review: edit, submit, approve, reject/request changes
- Audit history and workflow trace events
- Evaluation screen clearly labeling metrics as synthetic/local and measured by the included runner
- Mock Procore adapter status with no claim of live access

## Architecture

```mermaid
flowchart LR
  UI[React + TypeScript UI] --> API[FastAPI API]
  API --> WF[Typed workflow orchestrator]
  WF --> ING[Document/evidence services]
  WF --> RET[Keyword + semantic provider boundary]
  WF --> CON[Conflict detector]
  WF --> RFI[RFI drafter + verifier]
  API --> AUDIT[(Audit trail)]
  API --> ADAPTER[Integration adapter]
```

See [PROJECT_STATUS.md](PROJECT_STATUS.md), [docs/SOLUTION_ARCHITECTURE.md](docs/SOLUTION_ARCHITECTURE.md), and [CONSTRUCTION_SEND_TO_CHATGPT.md](CONSTRUCTION_SEND_TO_CHATGPT.md) for implementation status and defensible evidence.

