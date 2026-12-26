# Architecture

The browser uses bearer sessions to access project resources. FastAPI checks SQLite membership for each project operation. Local files are parsed into location-aware passages with optional JSON vectors. BM25 and cosine ranks can be fused. A quote must occur in a selected source before display.

Comparison checks explicit scope and units. A reviewer can capture two passages in an RFI. Version checks guard transitions from draft to review and from review to approval, rejection or changes requested. Snapshots survive deletion from the search index.

The Docker image runs one same-origin web service with temporary SQLite and no uploads. See [deployment and limits](../README.md).

