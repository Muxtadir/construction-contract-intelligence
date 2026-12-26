# SiteClause AI — verified engineering handoff

## Project

- Name: SiteClause AI / Construction Contract Intelligence
- Deployment: LIVE at https://siteclause-ai.onrender.com
- GitHub: https://github.com/Muxtadir/construction-contract-intelligence
- GitHub identity: `Muxtadir`, signed/verified with `muqtadir493@gmail.com`
- Live application commit: `4026bf6`; later documentation commits are also signed/verified
- Local app: `http://localhost:5174`; API: `http://localhost:8001`

## Implemented stack

React, TypeScript, Vite, CSS, FastAPI, Pydantic, Uvicorn, SQLite, PyMuPDF, python-docx, Ollama, `llama2:latest`, `nomic-embed-text:latest`, cosine vector search, keyword overlap retrieval, hybrid retrieval, hybrid reranking, pytest.

## Implemented functionality

- Persistent SQLite users, sessions, projects, documents, chunks, embeddings, RFIs, and audit schema.
- Local account registration/login with scrypt password hashing and bearer sessions.
- PDF/DOCX/TXT/CSV extraction, page/section references, chunking, SHA-256 duplicate detection, and ingestion status.
- Real local Ollama embeddings and generation provider with model/latency metadata.
- Keyword, vector, hybrid, and hybrid-rerank retrieval.
- Evidence-grounded answer workflow with source metadata and abstention/structured-output validation.
- RFI generation workflow with citation mapping and human approval in the existing UI.
- Connected AI Search screen in the existing SiteClause UI.
- Clearly labeled mock Procore adapter; no live credentials or external writes.

## Architecture

```mermaid
flowchart LR
  U[React UI] --> A[FastAPI]
  A --> DB[(SQLite)]
  A --> ING[PDF/DOCX/TXT/CSV ingestion]
  ING --> EMB[Ollama nomic-embed-text]
  EMB --> DB
  A --> RET[Keyword + vector + hybrid retrieval]
  RET --> LLM[Ollama llama2]
  LLM --> VER[Typed validation + citation mapping]
  VER --> HUMAN[Human RFI approval]
```

## Verified data and metrics

- Documents indexed: 30 original synthetic documents; 10 TXT, 10 DOCX, 10 PDF across 3 fictional projects.
- Retrieval questions: 100 labeled; 75 development and 25 held-out.
- Unanswerable questions: 30.
- Comparison cases: 100.
- RFI cases: 25.
- Embedding model: `nomic-embed-text:latest` through local Ollama.
- LLM: `llama2:latest` through local Ollama.
- Held-out Recall@5: keyword 0.92; hybrid-rerank 1.00.
- Held-out MRR: keyword 0.8067; hybrid-rerank 1.00.
- Hybrid-rerank retrieval P50/P95: 268.49 / 845.52 ms.
- Conflict comparator: precision 0.25, recall 1.00, F1 0.40, accuracy 0.91 on 100 synthetic cases.
- Real Llama 2 answer smoke: 35.81 s workflow latency; the model returned an invalid non-string answer and the current validator rejects it rather than presenting it as a result.

Raw results: `evaluation/results/retrieval_benchmark.json`, `evaluation/results/conflict_benchmark.json`, `evaluation/results/ingestion_eval.json`, `evaluation/results/llm_answer_smoke.json`.

## Limitations

Results are synthetic/local and not human-validated. Llama 2 is slow and can produce weak structured content. OCR, full RBAC enforcement, PostgreSQL/Alembic, Playwright coverage, and live Procore access remain incomplete. The public Render deployment uses a free service with temporary SQLite persistence and fictional demo data.

## Resume bullets

1. Built a local construction document intelligence pipeline using Ollama embeddings, SQLite persistence, PDF/DOCX/TXT/CSV ingestion, hybrid retrieval, evidence citation mapping, and approval-gated RFI workflows.
2. Evaluated keyword, vector, hybrid, and reranked retrieval on a held-out synthetic corpus, improving Recall@5 from 0.92 to 1.00 while measuring local latency trade-offs.
3. Designed typed, traceable AI workflows that abstain on insufficient or invalid evidence and preserve human control over consequential construction RFIs.

## Exact evidence locations

- Engineering decisions: `CONSTRUCTION_ENGINEERING_DECISIONS.md`
- Status: `STATUS.md`
- Metrics CSV: `CONSTRUCTION_VERIFIED_METRICS.csv`
- Raw results: `evaluation/results/`
- Source implementation: `backend/app/`
- Frontend: `frontend/src/`
- Deployment report: `SITECLAUSE_DEPLOYMENT_REPORT.md`
- Final verified results: `SITECLAUSE_FINAL_VERIFIED_RESULTS.md`
- Decision log: `DECISIONS.md`
