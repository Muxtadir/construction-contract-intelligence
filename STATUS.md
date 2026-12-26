# SiteClause AI engineering status

Updated: 2026-12-25

## Implemented and verified

- Ollama local inference provider discovered and configured: `llama2:latest`.
- Ollama local embeddings discovered and configured: `nomic-embed-text:latest`.
- PDF, DOCX, TXT, and CSV ingestion with page/section references, SHA-256 duplicate detection, SQLite persistence, chunking, and status/error tracking.
- Real vector embeddings, keyword retrieval, hybrid retrieval, and hybrid reranking.
- Typed answer/RFI workflow with evidence citation validation and abstention on invalid/insufficient output.
- SQLite users, sessions, projects, documents, chunks, RFIs, and audit tables; local registration/login endpoints.
- 30 original synthetic documents indexed successfully: TXT, DOCX, PDF across 3 fictional projects.
- 100 retrieval questions, 30 unanswerable questions, 100 comparison cases, and 25 RFI cases generated with independent labels.
- Retrieval benchmark completed on a 25-question held-out split; raw predictions saved.
- Conflict comparator benchmark completed on 100 cases; false positives are reported honestly.
- Frontend build and 6 backend tests pass.

## Measured results

- Keyword Recall@5: 0.92; hybrid-rerank Recall@5: 1.00 on 25 held-out synthetic questions.
- Keyword MRR: 0.8067; hybrid-rerank MRR: 1.00.
- Hybrid-rerank retrieval latency: P50 268.49 ms, P95 845.52 ms.
- Conflict comparator: accuracy 0.91, precision 0.25, recall 1.00, F1 0.40 on 100 synthetic cases.
- Real local Llama 2 answer smoke: 35.81 s workflow latency; the model returned an invalid non-string answer and schema validation rejected it.

## Remaining blockers / limitations

- The local Llama 2 model is slow and sometimes produces semantically weak structured output; no human validation set has been run.
- OCR, DOCX pagination, PostgreSQL/Alembic, complete RBAC enforcement, export, Playwright, Docker/CI, and live Procore access remain incomplete.
- The evaluation corpus is original synthetic data, not customer data or a construction-industry benchmark.
- The browser UI has a connected AI Search view; document upload UI and authentication screens still need wiring.

