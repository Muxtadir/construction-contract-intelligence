import csv, json, time, hashlib, datetime, httpx
from acquire import root, cache
from app.ingest import chunk_pages, extract

records = json.loads((cache / "records.json").read_text())
for code, link, rev in [
    ("UFC4", "ufc_3_301_01_2023_c4.pdf", "Change 4"),
    ("UFC0", "ARCHIVES/ufc_3_301_01_2023.pdf", "Archived original"),
]:
    fp = cache / (code + ".pdf")
    url = "https://www.wbdg.org/FFC/DOD/UFC/" + link
    if not fp.exists():
        try:
            resp = httpx.get(url, timeout=40)
            if resp.content.startswith(b"%PDF"):
                fp.write_bytes(resp.content)
        except httpx.HTTPError:
            pass
    if fp.exists():
        records.append(
            dict(
                id=code,
                title="Structural Engineering",
                publisher="DoD",
                url=url,
                date="2023",
                revision=rev,
                retrieved=str(datetime.date.fromtimestamp(fp.stat().st_mtime)),
                category="Unified Facilities Criteria",
                discipline="Structural",
                pages=0,
                sha256=hashlib.sha256(fp.read_bytes()).hexdigest(),
                reuse="Public reference only",
                redistribute="No permission assumed",
                demo="Metadata and links only",
                limitations="Historical comparison only. Check current issue.",
            )
        )
start = time.perf_counter()
with (cache / "chunks.jsonl").open("w") as out:
    for r in records:
        pages = extract(cache / (r["id"] + ".pdf"))
        chunks = chunk_pages(pages)
        r.update(
            pages=len(pages),
            chunks=len(chunks),
            quality=f"{sum(bool(p[2].strip()) for p in pages)} pages with text",
        )
        for loc, section, text in chunks:
            print(json.dumps([r["id"], loc, section, text]), file=out)
elapsed = time.perf_counter() - start
dest = root / "datasets/manifests"
dest.mkdir(exist_ok=True)
with (dest / "public.csv").open("w") as f:
    w = csv.DictWriter(f, lineterminator='\n', fieldnames=records[0].keys())
    w.writeheader()
    w.writerows(records)
(root / "backend/app/catalog.json").write_text(json.dumps(records, indent=2))
summary = dict(
    documents=len(records),
    pages=sum(r["pages"] for r in records),
    chunks=sum(r["chunks"] for r in records),
    seconds=elapsed,
)
print(summary)
(cache / "timing.json").write_text(json.dumps(summary))
