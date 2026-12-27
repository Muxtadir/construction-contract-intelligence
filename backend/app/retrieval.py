import json, math, re, time
from .db import connect
from .inference import embed, InferenceError
from collections import Counter


def tokens(s):
    return re.findall(r"[a-z0-9]+", s.lower())


def cosine(a, b):
    dot = sum(x * y for x, y in zip(a, b))
    na = math.sqrt(sum(x * x for x in a))
    nb = math.sqrt(sum(x * x for x in b))
    return dot / (na * nb) if na and nb else 0.0


def rank(rows, query, limit=5, mode="keyword"):
    start = time.perf_counter()
    q = set(tokens(query)) - set(
        "what where who does how which are for the is of and a an to in at shall required".split()
    )
    words = [Counter(tokens(r["text"])) for r in rows]
    avg = sum(w.total() for w in words) / max(len(rows), 1) or 1
    df = {t: sum(t in w for w in words) for t in q}
    bm = [
        sum(
            math.log(1 + (len(rows) - df[t] + 0.5) / (df[t] + 0.5))
            * w[t]
            * 2.2
            / (w[t] + 1.2 * (0.25 + 0.75 * w.total() / avg))
            for t in q
            if w[t]
        )
        for w in words
    ]
    sem = {}
    provider = None
    if mode != "keyword" and any(r["embedding"] not in (None, "null") for r in rows):
        try:
            vectors, provider = embed([query])
            for i, r in enumerate(rows):
                vec = json.loads(r["embedding"] or "null")
                if vec and len(vec) == len(vectors[0]):
                    sem[i] = cosine(vectors[0], vec)
        except (InferenceError, ValueError, TypeError, IndexError):
            sem = {}
    if not sem:
        mode = "keyword"

    def rr(scores):
        return {
            i: 1 / (61 + j)
            for j, i in enumerate(sorted(scores, key=scores.get, reverse=True))
            if scores[i] > 0
        }

    lex = rr(dict(enumerate(bm)))
    vec = rr(sem)
    scores = {}
    for i, w in enumerate(words):
        overlap = len(q & w.keys()) / max(len(q), 1)
        if mode == "vector":
            score = sem.get(i, 0) if sem.get(i, 0) > 0.55 else 0
        elif not bm[i] and sem.get(i, 0) < 0.68:
            continue
        elif mode == "keyword":
            score = bm[i]
        else:
            score = (
                lex.get(i, 0)
                + vec.get(i, 0)
                + (0.015 * overlap if mode == "hybrid_rerank" else 0)
            )
        if score:
            scores[i] = score
    items = []
    seen = set()
    for i in sorted(scores, key=scores.get, reverse=True):
        if len(items) >= limit:
            break
        r = rows[i]
        key = (r["document_id"], r["revision"], " ".join(r["text"].split()))
        if key in seen:
            continue
        seen.add(key)
        items.append(
            dict(
                chunk_id=r["id"],
                document_id=r["document_id"],
                file_name=r["file_name"],
                revision=r["revision"],
                page_or_section=r["page_or_section"],
                section=r["section"],
                excerpt=r["text"],
                score=round(scores[i], 5),
                coverage=len(q & words[i].keys()) / max(1, len(q)),
            )
        )
    return items, dict(
        mode=mode,
        latency_ms=round((time.perf_counter() - start) * 1000, 3),
        embedding=provider,
        count=len(items),
    )


def search(project_id, query, limit=5, mode="hybrid", revision="", document=""):
    with connect() as c:
        rows = c.execute(
            """SELECT c.*,d.file_name,d.revision FROM chunks c JOIN documents d ON d.id=c.document_id AND d.project_id=c.project_id WHERE c.project_id=? AND d.status='indexed' AND (?='' OR d.revision=?) AND (?='' OR d.id=?)""",
            (project_id, revision, revision, document, document),
        ).fetchall()
    return rank(rows, query, limit, mode)
