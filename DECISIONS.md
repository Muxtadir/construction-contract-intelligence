# Engineering decisions

## Prototype

The original Bayview prototype used in-memory records to demonstrate source review. Shared mutable approvals, fixed identifiers and counts became unreliable as soon as reviewers added their own documents. The original synthetic experiment used 30 documents and 25 held-out retrieval questions.

## Current implementation

- Generate project IDs and seed only fictional excerpts per session. Resolve membership on the server and store each draft version with its evidence. Optimistic version checking protects against conflicting edits.
- Preserve source locations and compare explicit numeric intervals. A minimum can overlap a higher fixed value. Incomplete scope goes to a reviewer. No automatic choice of governing contract language.
- Keep SQLite and JSON vectors for small installations. Linear ranking simplifies local deployment and costs CPU on large collections. Fall back to BM25 when vectors are unavailable.
- Constrain local model output to a source index and exact quote. This addresses malformed structured output while leaving semantic relevance for review.
- Serve the frontend and API together. Disable uploads and inference on temporary public infrastructure. Publish bibliographic records only. Master guide options are not project commitments.
- Preserve published Git history and keep private evaluation notes outside the distribution. The previous application release was 4026bf6 and the pre-change main reference was b46d710.

## Remaining work

Move indexing into bounded workers, isolate file processing, enforce independent reviewer roles, migrate to durable managed storage and validate results with qualified reviewers before handling sensitive records.

## Evidence-linked drafting

Run a checksum-pinned SmolLM2 worker inside the single CPU container. No runtime provider account is needed. Keep extraction, units, comparison and citations in Python. Limit decoding to four relevant questions per eligible pair. Preserve the original selection alongside human edits. A worker timeout or malformed response yields an explicit template fallback. Do not silently retry expensive CPU jobs. Cache only the validated question within the same user, project and evidence for five minutes. Keep SQLite temporary and add indexes without changing existing records. See [the operating guide](docs/INFERENCE.md).

