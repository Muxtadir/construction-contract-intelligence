# SiteClause AI final verified results

## Identity and publication

- Repository: https://github.com/Muxtadir/construction-contract-intelligence
- Live application commit: `4026bf6`
- Latest documentation commit: `5efa5fb`
- GitHub attribution: `Muxtadir`, `muqtadir493@gmail.com`
- GitHub verification: `verified=true`, reason `valid`
- Countermove was not modified.

## Application

- Public URL: https://siteclause-ai.onrender.com
- Deployment: live on Render free plan
- Frontend/backend: single Docker service
- Public check: homepage, dashboard, health endpoint, demo mode, project data, and route rendering verified in a clean browser tab.

## AI and retrieval

- Local LLM: Ollama `llama2:latest`
- Local embedding model: Ollama `nomic-embed-text:latest`
- Retrieval: keyword, vector, hybrid, and hybrid reranking
- Held-out Recall@5: keyword 0.92; hybrid rerank 1.00 on 25 synthetic questions
- Held-out MRR: keyword 0.8067; hybrid rerank 1.00
- Conflict comparator: precision 0.25, recall 1.00, F1 0.40 on 100 synthetic cases

## Verification limitations

No live Groq key was configured, no human validation set was run, and the public free service uses temporary SQLite/demo fallback behavior. Procore remains a mock integration. These limitations are intentional and documented.

