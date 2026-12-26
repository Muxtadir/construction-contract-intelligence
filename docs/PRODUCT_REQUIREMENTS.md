# Product requirements

## Scope and assumptions

SiteClause AI is a local-first assistant for project managers and project engineers reviewing construction documents. Sample data is fictional. Requirements below are desk-research-derived assumptions, not customer interview findings.

## Personas and workflow

- Project engineer: uploads/reviews documents, investigates conflicts, prepares an RFI.
- Project manager: prioritizes risk, edits and approves an RFI.
- Reviewer: inspects source evidence and flags uncertainty.
- Administrator: controls projects, users, integrations and retention.

Current manual flow: locate revisions → compare specifications/drawings/contracts → copy exact excerpts → ask the responsible party for clarification → track approval and audit history. Bottlenecks are revision ambiguity, evidence hunting, inconsistent RFI quality, and loss of decision context.

## Functional requirements

1. Keep project data isolated and preserve document/revision/page or section metadata.
2. Retrieve evidence with source citations and abstain when evidence is insufficient.
3. Compare requirements without independently choosing an engineering answer.
4. Draft a structured RFI linked to evidence and require human approval.
5. Record workflow traces, decisions, and audit events.
6. Make integration status and mock/live boundaries explicit.

## Nonfunctional requirements

Accessible keyboard navigation, clear error/empty/loading states, safe file handling, idempotent ingestion, structured logs, retries/timeouts, project-scoped authorization, reproducible evaluation, and no external transmission without explicit authorization.

## Acceptance criteria

The demo user can open the fictional project, inspect two conflicting requirements, see exact excerpts and revisions, generate an RFI, approve it, and see the action recorded. Unsupported engineering conclusions are not presented as authoritative.

