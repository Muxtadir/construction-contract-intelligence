# Construction engineering decisions

This is the requested persistent decision record. It supplements `DECISIONS.md`.

## Local model choice

Use the already-installed Ollama service with `llama2:latest` for generation and `nomic-embed-text:latest` for embeddings. This avoids API charges and satisfies the local Mac demonstration constraint. The provider metadata is returned by `/api/system/provider`.

## Storage choice

Use SQLite for local persistence instead of requiring Docker/PostgreSQL. The schema stores users, sessions, projects, memberships, documents, chunks, embeddings, RFIs, and audit events. PostgreSQL remains a deployment follow-up.

## Retrieval choice

Persist embeddings as JSON vectors in SQLite and calculate cosine similarity in Python. Combine semantic score and keyword overlap for hybrid retrieval, then apply a lightweight exact-token reranker. This is intentionally dependency-light and reproducible for the Mac demo.

## Evidence safety

LLM output never creates citations directly. The workflow maps only validated integer citation indices back to retrieved database passages. Invalid structured output causes abstention/verification failure.

## Evaluation choice

Use original synthetic TXT/DOCX/PDF documents and held-out questions. Report both favorable retrieval results and unfavorable conflict false-positive results. No human-quality or production-scale claims are made.

## Current known issue

Llama 2 can be slow and can return schema-valid but semantically poor values. The system exposes latency, validates types, retains raw outputs, and leaves human approval required.

