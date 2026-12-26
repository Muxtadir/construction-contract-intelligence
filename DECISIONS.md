# Engineering decision log

This file records material decisions made while building SiteClause AI. Dates use the local project date. It distinguishes implemented behavior from planned production work so the portfolio remains defensible.

## 2026-12-25 — Product identity

Decision: use **SiteClause AI** as the product identity and **Construction Contract Intelligence** as the project description.

Rationale: the brief requested an original product and explicitly prohibited copying proprietary branding or UI. The UI therefore uses a navy/orange construction-enterprise visual language without Procore branding.

## 2026-12-25 — Start with the core demo path

Decision: prioritize a complete local workflow over an empty enterprise scaffold: fictional project → source evidence → conflict → RFI draft → human approval → audit.

Rationale: this is the smallest path that demonstrates applied AI workflow design, construction domain understanding, evidence traceability, human-in-the-loop approval, and product ownership.

## 2026-12-25 — Deterministic local demo

Decision: use typed in-memory synthetic fixtures for the initial runnable application.

Rationale: no model credentials, database service, or Procore credentials were available. Deterministic fixtures keep the demo runnable and reproducible without inventing model performance or external integration success. The code documents replacement boundaries for production services.

## 2026-12-25 — Fictional project and scenario

Decision: seed Bayview Medical Center Expansion with a 4,000 PSI specification versus a 5,000 PSI structural drawing requirement for parking structure columns.

Rationale: the brief explicitly requested this representative scenario. The documents and project are labeled fictional; the system surfaces the discrepancy and does not choose the governing engineering requirement.

## 2026-12-25 — Evidence-first conflict detection

Decision: every conflict includes document identity, revision, section/page reference, exact excerpt, affected scope, uncertainty, and suggested clarification.

Rationale: a construction reviewer needs to inspect the source and distinguish a real conflict from different locations, components, or revisions. This supports explainability and safe abstention.

## 2026-12-25 — Human approval gate

Decision: RFI drafting is allowed locally, but approval is an explicit project-manager action; external transmission is not implemented.

Rationale: RFIs can create consequential project communication. The brief requires human approval and prohibits external transmission without explicit authorization.

## 2026-12-25 — Mock Procore adapter

Decision: expose integration status as `MOCK INTEGRATION` and do not claim live Procore API access.

Rationale: no authorized sandbox credentials were provided. Official Procore docs were reviewed; live OAuth, permissions, pagination, retries, and write operations remain an extension requiring credentials and approval.

## 2026-12-25 — Evaluation honesty

Decision: report only tiny deterministic local-fixture checks and label them synthetic/local, with limitations.

Rationale: the brief prohibits fabricated benchmarks. No live LLM, production corpus, independent human labels, or meaningful latency/load test was available. The evaluation endpoint and JSON make this limitation visible rather than hiding it.

## 2026-12-25 — Stack selection

Decision: use FastAPI/Pydantic for the API and React/TypeScript/Vite for the UI.

Rationale: this matches the requested stack, is fast to run locally on macOS, has strong typing at the API boundary, and supports a polished interactive demo without overengineering the first pass.

## 2026-12-25 — Production roadmap boundary

Decision: document PostgreSQL/pgvector, BM25, OCR, document parsers, auth/RBAC, background jobs, migrations, CI, and Playwright as planned rather than representing them as implemented.

Rationale: these are important enterprise requirements, but claiming them without code/tests would make the evidence package less credible. `PROJECT_STATUS.md` and the handoff report list them explicitly.

## 2026-12-25 — Python compatibility

Decision: use Python 3.13 for the local backend virtual environment and startup default.

Rationale: the host defaulted to Python 3.14, but the pinned Pydantic native dependency failed to build because its PyO3 version does not yet support 3.14. Python 3.13 was available and installed successfully.

## 2026-12-25 — Git boundary

Decision: do not modify the existing `.git` mount.

Rationale: `git init` returned `Operation not permitted`; the workspace exposes `.git` as read-only. The source files are complete, but repository initialization/commit remains an environment-level blocker.

## 2026-12-26 — GitHub identity and signed publication

Decision: publish SiteClause AI with the same verified GitHub identity used for the user's Countermove repository, using `muqtadir493@gmail.com` and the user's existing signing key. Keep Countermove untouched.

Rationale: the first SiteClause commits used `muqtadir@users.noreply.github.com`, which did not match the signing identity recognized by GitHub and therefore appeared as unverified. Because the workspace `.git` mount is read-only, a separate temporary Git directory was used to create one clean, signed SiteClause commit and force-push only this repository's `main` branch. GitHub API verification confirmed commit `4026bf6` as `Muxtadir`, `verified=true`, reason `valid`.

Scope and limitation: this intentionally rewrote SiteClause history into one clean signed commit; no Countermove repository or commit history was changed. The temporary Git directory is not part of the project and no private key or credential was committed.

## 2026-12-26 — Public demo deployment

Decision: deploy SiteClause AI as a separate Render free web service at `https://siteclause-ai.onrender.com`.

Rationale: the user requested a public demo with no paid resources. The single Docker service serves the compiled React frontend through FastAPI, uses same-origin API calls in production, and falls back to fictional demo evidence when hosted model credentials are absent. The service is suitable for portfolio demonstration, not confidential production uploads; free-instance sleep and temporary SQLite persistence are documented limitations.

