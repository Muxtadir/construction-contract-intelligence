# Project Status

Last updated: 2026-12-25

## Completed

- Initialized an independent project and local Git repository.
- Built a runnable FastAPI backend and React/Vite frontend.
- Seeded clearly fictional Bayview Medical Center Expansion documents and a concrete-strength conflict.
- Implemented evidence retrieval, conflict detection, typed workflow traces, RFI drafting, approval, and audit history.
- Added domain/product/architecture documentation and evaluation methodology.
- Added tests for core workflow and API health.
- Verified 3 backend tests pass with Python 3.13.
- Verified production frontend build succeeds with Vite.
- Verified localhost API smoke checks for health and project summary.
- Added local Ollama provider, real ingestion, embedding index, hybrid retrieval, SQLite persistence, and evaluation artifacts.

## Deliberate boundaries

- No live Procore credentials or external writes are configured: the integration is a labeled mock adapter.
- No live hosted model was available/configured during this build. Core demo behavior is deterministic and does not claim LLM benchmark results.
- PostgreSQL/pgvector, OCR, DOCX/XLSX ingestion, PDF export, and full auth are documented extension work; local demo data remains usable without them.

## Next work

- Add database persistence, migrations, account auth, and project-scoped RBAC.
- Add PyMuPDF/docx/openpyxl ingestion and background job retries.
- Add embedding provider and held-out evaluation runner with raw outputs.
- Add Playwright/CI and real screenshot/video capture after a browser session is available.

## Verification evidence

- Backend: `3 passed, 1 warning` from `backend/.venv/bin/pytest -q`.
- Frontend: Vite production build completed successfully; output in `frontend/dist/`.
- API smoke: `/health` returned OK; project summary returned 4 documents, 1 open conflict, 1 draft RFI, and 3 indexed passages.
- Environment note: Git initialization was attempted but blocked because `.git` is read-only in this workspace.

