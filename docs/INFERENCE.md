# Evidence-linked RFI drafting

```mermaid
flowchart LR
  A[Local uploads or hosted fictional excerpts] --> B[Project SQLite index]
  B --> C[BM25 or local hybrid search]
  B --> D[Two selected passages]
  C --> D
  D --> E[Python scope and unit checks]
  E --> F[SmolLM2 question selection]
  F --> G[Schema and exact citations]
  E --> H[Template or abstention]
  G --> I[Versioned draft]
  H --> I
  I --> J[Human review and PDF]
```

Open Compare in the Bayview demo. **Draft with model** posts two passage IDs with `assisted=true` to the project RFIs route. The server checks membership, fetches both passages and compares requirements. This is retrieval by ID. The optional search screen uses BM25 on hosted project excerpts. Local search also supports Nomic cosine similarity, reciprocal rank fusion and overlap reranking. Revision and document filters run before ranking. Duplicate text within a document revision is collapsed. The public catalog contains metadata.

The CPU worker reads two untrusted excerpts capped at 280 characters each. It decodes JSON using a grammar containing four question variants based on the component and unit. It cannot make numerical claims, use tools or approve a request. Python builds the subject and finding, validates the question, binds exact quotations and checks the original evidence again before submission and approval. Human edits require separate review. A valid quotation alone cannot establish applicability. Unsupported comparisons abstain from generation. A template remains available. Every version retains its provenance.

## Operations

Build with Docker for Linux amd64. The Dockerfile pins the llama-cpp-python wheel and [SmolLM2 Q4_K_M](https://huggingface.co/bartowski/SmolLM2-135M-Instruct-GGUF) by SHA-256, then exercises generation. [Upstream model](https://huggingface.co/HuggingFaceTB/SmolLM2-135M-Instruct) under [Apache 2.0](https://www.apache.org/licenses/LICENSE-2.0). Deploy the main revision on the existing Render service, check /health against the SHA, then run `TEST_URL=https://siteclause-ai.onrender.com MODEL_TEST=live node frontend/review.mjs` with Chrome. Configuration alone does not prove inference.

Local setup in the backend virtual environment uses `pip install --only-binary=:all: --extra-index-url https://abetlen.github.io/llama-cpp-python/whl/cpu llama-cpp-python==0.3.38` and `python backend/app/install_model.py /tmp/siteclause.gguf`. Set SITECLAUSE_MODEL to that file before starting the API. Ollama search remains independent. No external API key is needed for drafting.

One worker, 35 s deadline, 512 token context, 448 input and 60 generated tokens maximum. One account including all its sessions gets three uncached attempts per minute, eight globally per process. Three consecutive failures suspend attempts for a minute. A disconnect stops a running worker. Repeated requests within five minutes can reuse the same user's validated question for the same project and pair. Creating another draft still creates another record. No CPU retries. Optional local HTTP adapters retry transient errors twice with jitter.

GET /api/inference/metrics requires a bearer token matching server-only SITECLAUSE_METRICS_TOKEN. It returns 404 if unset. Counts reset on restart. Nearest-rank percentiles cover the last 256 samples per stage. Retrieval covers pair fetch and comparison, total ends before persistence and excludes browser/network time. No prompts, identities or source text in these aggregates. Set SITECLAUSE_DRAFTING=0 and restart for template fallback. Roll back the image via Render's last successful deploy for build or application failures. SQLite data is temporary. Project indexes are additive. Back up local databases before upgrades. Do not enter confidential content.

## Controlled local evaluation

A programmatically labeled suite held out ten components with ten variations each, after two development components. On 100 held-out pairs, 60 skipped inference and 40 ran the model. All 40 returned schema-valid selections with 80 exact server-bound citations. 39 asked about the targeted dimension. One emphasized a measurement reference point. This narrow proxy does not measure engineering correctness. Uncached median and p95 were 1.516 and 2.540 seconds, versus 0.24 and 0.42 milliseconds for immediate in-process repeats. The offline harness used a fresh quota state per pair. No concurrency or external API billing benchmark.

On ten paraphrased single-target queries against 36 synthetic passages with precomputed local Nomic embeddings, BM25, vector, hybrid and reranked hybrid all returned the target first. Deduplication increased mean distinct vector results in the first five from three to five. No demonstrated recall gain. See [historical corpus tests](EVALUATION.md) for separate results.
