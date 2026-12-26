# Solution architecture

## Current implementation

The frontend is React + TypeScript + Vite. The backend is FastAPI + Pydantic. The local demo uses typed in-memory fixture data to make the critical workflow runnable without credentials or a database. The retrieval and integration boundaries are designed so deterministic services can be replaced with a vector/keyword index and authorized providers.

```mermaid
flowchart TD
  A[Upload / project data] --> B[Ingestion + metadata]
  B --> C[(Document index)]
  C --> D[Retriever: keyword + semantic + metadata]
  D --> E[Conflict detector]
  E --> F[RFI drafter]
  F --> G[Verifier: citation + consistency]
  G --> H[Human approval]
  H --> I[Audit + optional transactional adapter]
```

## Explicit agent boundaries

Document processing and retrieval are deterministic/provider services. Conflict detection compares normalized requirements and returns uncertainty. RFI drafting is structured generation in the target architecture; the local demo uses a deterministic template so it cannot invent unsupported claims. Verification checks required evidence fields and source identity. Only a human can approve an RFI.

## Production evolution

PostgreSQL + pgvector, BM25, background ingestion jobs, PyMuPDF/python-docx/openpyxl, OCR fallback, local embeddings, provider abstraction, Alembic, OAuth/RBAC, rate limiting, and object storage are the next implementation layer. They are not claimed as complete in this local MVP.

