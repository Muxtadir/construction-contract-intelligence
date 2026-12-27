# SiteClause AI

[Explore the live demo](https://siteclause-ai.onrender.com/) · [API reference](https://siteclause-ai.onrender.com/docs) · [Engineering decisions](DECISIONS.md)

A construction reviewer finds two concrete strengths. Do they describe the same element, at the same age, under the same conditions? SiteClause brings both passages into one review and carries the evidence into a request for information (RFI).

![Comparing two fictional bridge requirements](docs/screens/comparison.png)

## Review a project

Project managers, engineers, estimators and contractors can open an isolated fictional Bayview project, compare requirements, draft a clarification and review its history. Select **Compare → Draft RFI → Submit for review**. Approval records an internal decision. Nothing is sent externally.

The public explorer searches publisher metadata and links to original PDFs. To search full text, import authorized files locally. The hosted preview disables uploads and external model APIs. In Compare, **Draft with model** uses an embedded SmolLM2 model to select a clarification question. **Draft RFI** uses a template. [Inference, evaluation and rollback](docs/INFERENCE.md). Its SQLite data can disappear on restart. Use fictional data only.

## How it works

```mermaid
flowchart LR
 UI[React / TypeScript / Vite] --> API[FastAPI / Pydantic / Uvicorn]
 API --> Parse[PyMuPDF / python-docx / openpyxl / CSV and text]
 Parse --> DB[(SQLite passages and vectors)]
 DB --> Rank[BM25 + cosine / reciprocal rank fusion]
 Rank --> Quote[Exact quote validation]
 DB --> Compare[Scope and numeric intervals]
 Compare --> Draft[RFI with source snapshots]
 Draft --> Human[Review / PDF / audit]
```

SHA-256 detects repeat uploads by project and revision. Chunks carry page, paragraph, row or line references. Local Ollama can embed with Nomic and select a quote using Llama 2. Search falls back to BM25. Unsupported model output falls back to a labeled extract. Review source context before taking action.

![Internal RFI draft with evidence](docs/screens/draft.png)

## Evaluation

[69 public PDFs](datasets/manifests/public.csv) from UFGS and UFC yielded 2,994 pages and 9,726 chunks. On 100 source-derived keyword probes BM25 recovered the originating chunk first 79% of the time and within five results 100% of the time. These probes reuse document terms. On 120 templated comparisons precision was 100%, recall 80% and F1 88.9%. [Methods and limitations](docs/EVALUATION.md).

## Run locally

Use Python 3.13 and Node 22. Run `./scripts/start.sh` and open [localhost:5174](http://localhost:5174). The local API serves [OpenAPI docs](http://localhost:8001/docs). Set `API_PORT` and `FRONTEND_PORT` for alternate ports and configure a matching allowed origin. For local models install Ollama and pull `nomic-embed-text` and `llama2`.

Use `SITECLAUSE_DATA_DIR` for storage, `SITECLAUSE_VECTORS=0` for lexical indexing, and `OLLAMA_URL`, `SITECLAUSE_LLM_MODEL` and `SITECLAUSE_EMBED_MODEL` for local inference. Optional server settings include `GROQ_API_KEY`, `GROQ_MODEL`, `EMBEDDING_API_URL` and `EMBEDDING_API_KEY`. Configuring remote providers can transmit text and incur costs. Obtain permission first.

```sh
docker build -t siteclause .
docker run --rm -p 10000:10000 siteclause
backend/.venv/bin/pytest backend/tests
npm --prefix frontend ci
npm --prefix frontend test
npm --prefix frontend run build
# With Chrome and the local API serving the build
TEST_URL=http://127.0.0.1:8001 npm --prefix frontend run e2e
```

Render runs the same preview container on PORT with /health. Session tokens expire after 12 hours. Membership gates access. The demo allows one person to simulate both author and reviewer. Automatic comparisons scan up to 40 passages. OCR requires system support. Priorities include durable storage, asynchronous indexing, stronger access policies and independently graded examples. External integration is mocked.

## Ownership

No open-source license is granted here. Publisher documents retain their own terms. AI assistance contributed to implementation, tests and documentation.

