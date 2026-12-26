# SiteClause AI deployment report

## Verified deployment

- Public URL: https://siteclause-ai.onrender.com
- GitHub: https://github.com/Muxtadir/construction-contract-intelligence
- Render service: `siteclause-ai`
- Plan: Free ($0/month)
- Runtime: Single Docker web service serving the compiled React frontend through FastAPI
- Health endpoint: `https://siteclause-ai.onrender.com/health`
- Deployed commit: `4026bf6`
- Deployment result: Live; Render build/deploy completed in 18.4 seconds
- The later GitHub commit `5efa5fb` only publishes handoff documentation; it does not change the deployed application.

## Public verification

- HTTPS homepage loads.
- Recruiter Demo/read-only mode is visible.
- Bayview Medical Center Expansion dashboard renders.
- Dashboard API data renders: 4 documents, 1 open conflict, 1 draft RFI, 3 evidence passages.
- Public API health returns success.
- Same-origin API calls work after cold deployment.
- Public demo contains fictional data and mock integration labeling.

## Cloud configuration

The app supports local Ollama and hosted Groq/OpenAI-compatible embeddings through server-side environment variables. No provider credentials were configured or committed for this deployment, so the public demo uses the safe bundled/fallback evidence path when local inference is unavailable.

Optional Render variables:

- `GROQ_API_KEY` — authorized Groq key, server-side only
- `GROQ_MODEL` — for example `llama-3.1-8b-instant`
- `EMBEDDING_API_URL` — OpenAI-compatible embedding API base URL
- `EMBEDDING_API_KEY` — server-side embedding key
- `SITECLAUSE_EMBED_MODEL` — model compatible with indexed vector dimensions

## Cost and limitations

Verified Render plan cost: $0/month. Free services sleep after inactivity and may have cold-start latency. No paid resources were created. SQLite is temporary on the free web service; confidential uploads are not suitable for this deployment.

