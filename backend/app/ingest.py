import csv, hashlib, re
from pathlib import Path
from docx import Document as DocxDocument
import fitz
from .db import connect, now
from .inference import embed, InferenceError
from .config import UPLOAD_DIR

ALLOWED = {".pdf", ".docx", ".txt", ".csv", ".xlsx"}


def extract(path: Path):
    import zipfile, openpyxl

    ext = path.suffix.lower()
    pages = []
    if ext in (".docx", ".xlsx"):
        with zipfile.ZipFile(path) as z:
            if (
                sum(x.file_size for x in z.infolist()) > 48000000
                or len(z.infolist()) > 1200
            ):
                raise ValueError("Archive limit")
    if ext == ".pdf":
        with fitz.open(path) as doc:
            if not doc.is_pdf or len(doc) > 1500:
                raise ValueError("Invalid PDF or page limit")
            for i, p in enumerate(doc):
                text = p.get_text()
                if not text.strip():
                    try:
                        text = p.get_text(textpage=p.get_textpage_ocr())
                    except RuntimeError:
                        pass
                pages.append((f"p. {i + 1}", "", text))
    elif ext == ".docx":
        doc = DocxDocument(path)
        pages = [
            (f"Paragraph {i}", "", p.text) for i, p in enumerate(doc.paragraphs, 1)
        ]
        pages.extend(
            (f"Table {i} row {j}", "", " | ".join(c.text for c in r.cells))
            for i, t in enumerate(doc.tables, 1)
            for j, r in enumerate(t.rows, 1)
        )
    elif ext == ".xlsx":
        book = openpyxl.load_workbook(
            path, read_only=True, data_only=True, keep_links=False
        )
        for sheet in book:
            if (sheet.max_column or 0) > 256 or (sheet.max_row or 0) > 10000:
                raise ValueError("Sheet limit")
            for i, row in enumerate(sheet.values, 1):
                if i > 10000:
                    raise ValueError("Sheet limit")
                pages.append(
                    (
                        f"{sheet.title} row {i}",
                        "",
                        " | ".join(str(x) for x in row if x is not None),
                    )
                )
        book.close()
    elif ext == ".csv":
        with path.open(newline="", encoding="utf-8-sig") as f:
            pages = [
                (f"Row {i}", "", " | ".join(row))
                for i, row in enumerate(csv.reader(f), 1)
            ]
    elif ext == ".txt":
        text = path.read_text(encoding="utf-8-sig")
        if "\x00" in text:
            raise ValueError("Invalid text")
        pages = [(f"Line {i}", "", v) for i, v in enumerate(text.splitlines(), 1)]
    else:
        raise ValueError("Unsupported extension")
    return pages


def chunk_pages(pages, size=900, overlap=120):
    out = []
    for loc, section, text in pages:
        clean = text.strip()
        for start in range(0, max(len(clean), 1), max(size - overlap, 1)):
            piece = clean[start : start + size]
            if piece:
                out.append((loc, section or _section(piece), piece))
            if start + size >= len(clean):
                break
    return out


def _section(text):
    m = re.search(
        r"\b(?:section|specification|division)\s+([0-9][0-9 A-Za-z.-]*)", text, re.I
    )
    return m.group(0) if m else "Unclassified"


def ingest_file(
    project_id, filename, content, revision="Uploaded", vectors_enabled=True
):
    ext = Path(filename).suffix.lower()
    if ext not in ALLOWED:
        raise ValueError(f"Unsupported file type: {ext}")
    digest = hashlib.sha256(content).hexdigest()
    c = connect()
    duplicate = c.execute(
        "SELECT id,file_name FROM documents WHERE project_id=? AND content_hash=? AND revision=?",
        (project_id, digest, revision),
    ).fetchone()
    if duplicate:
        c.close()
        return {"id": duplicate[0], "status": "duplicate", "file_name": duplicate[1]}
    doc_id = __import__("uuid").uuid4().hex
    path = UPLOAD_DIR / f"{doc_id}{ext}"
    path.write_bytes(content)
    c.execute(
        "INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)",
        (
            doc_id,
            project_id,
            filename,
            str(path),
            ext[1:].upper(),
            revision,
            digest,
            "processing",
            None,
            now(),
        ),
    )
    c.commit()
    try:
        chunks = chunk_pages(extract(path))
        if not chunks or len(chunks) > 12000:
            raise ValueError("No text or chunk limit")
        vectors = [None] * len(chunks)
        provider = {"mode": "keyword"}
        if vectors_enabled:
            try:
                for start in range(0, len(chunks), 32):
                    batch = chunks[start : start + 32]
                    data, provider = embed([x[2] for x in batch])
                    if len(data) != len(batch):
                        raise InferenceError("Incomplete")
                    vectors[start : start + len(batch)] = data
            except Exception:
                vectors = [None] * len(chunks)
                provider = {"mode": "keyword"}
        for i, ((loc, section, text), vector) in enumerate(zip(chunks, vectors)):
            c.execute(
                "INSERT INTO chunks VALUES(?,?,?,?,?,?,?,?,?)",
                (
                    f"{doc_id}-{i}",
                    doc_id,
                    project_id,
                    i,
                    loc,
                    section,
                    text,
                    __import__("json").dumps(vector),
                    now(),
                ),
            )
        c.execute("UPDATE documents SET status=? WHERE id=?", ("indexed", doc_id))
        c.commit()
        result = {
            "id": doc_id,
            "status": "indexed",
            "chunks": len(chunks),
            "embedding": provider,
        }
    except Exception:
        c.rollback()
        e = "Cannot extract text. Check file format, OCR and size."
        c.execute(
            "UPDATE documents SET status=?,error=? WHERE id=?",
            ("failed", str(e), doc_id),
        )
        c.commit()
        result = {"id": doc_id, "status": "failed", "error": str(e)}
    c.close()
    return result
