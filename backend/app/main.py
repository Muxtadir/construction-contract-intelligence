import json, secrets, time, sqlite3, os
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4
from collections import defaultdict, deque
from threading import Lock
from itertools import combinations
from fastapi import (
    FastAPI,
    HTTPException,
    Header,
    UploadFile,
    Depends,
    Request,
    Response,
)
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from .config import ROOT, MAX_UPLOAD_BYTES, UPLOAD_DIR, PUBLIC_ORIGIN
from .db import connect, now, password_hash, verify_password
from .ingest import ingest_file, ALLOWED
from .comparison import compare_requirements
from .workflow import answer, draft_rfi
from .data import PROJECT, EVIDENCE
import fitz
from anyio import from_thread
from . import drafting

app = FastAPI(title="SiteClause AI", version="2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[PUBLIC_ORIGIN]
    if PUBLIC_ORIGIN
    else [
        "http://localhost:5174",
        "http://localhost:5173",
        PUBLIC_ORIGIN or "http://localhost:8001",
    ],
    allow_methods=["*"],
    allow_headers=["*"],
)
cloud = bool(os.getenv("RENDER") or PUBLIC_ORIGIN or os.getenv("SITECLAUSE_HOSTED"))
requests = defaultdict(deque)
mutex = Lock()


@app.middleware("http")
async def limits(request: Request, call_next):
    if request.method not in ["GET", "HEAD"]:
        if int(request.headers.get("content-length") or 0) > MAX_UPLOAD_BYTES + 65536:
            return JSONResponse({"detail": "File too large"}, 413)
        route = request.url.path.split("/")[-1]
        key = (
            request.client.host,
            route
            if route in {"login", "register", "upload", "ask", "demo", "rfis"}
            else "other",
        )
        t = time.monotonic()
        if len(requests) >= 2048:
            for old in list(requests):
                if not requests[old] or requests[old][-1] < t - 60:
                    del requests[old]
            if len(requests) >= 2048 and key not in requests:
                return JSONResponse({"detail": "Busy"}, 429)
        q = requests[key]
        while q and q[0] < t - 60:
            q.popleft()
        if len(q) >= (
            10 if key[1] in ("login", "register", "upload", "ask", "demo") else 90
        ):
            return JSONResponse({"detail": "Try again in a minute"}, 429)
        q.append(t)
    request.state.start = time.monotonic()
    return await call_next(request)


def uid():
    return uuid4().hex


def db():
    c = connect()
    try:
        with c:
            yield c
    finally:
        c.close()


def one(c, sql, *args):
    r = c.execute(sql, args).fetchone()
    if not r:
        raise HTTPException(404, "Record unavailable")
    return dict(r)


def session(c, user):
    token = secrets.token_urlsafe(32)
    c.execute("INSERT INTO sessions VALUES(?,?,?)", (token, user, now()))
    return {"token": token}


def member(authorization: str = Header(""), c=Depends(db)):
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=12)).isoformat()
    row = c.execute(
        "SELECT u.id,u.role FROM users u JOIN sessions s ON u.id=s.user_id WHERE s.token=? AND s.created_at>?",
        (authorization.removeprefix("Bearer "), cutoff),
    ).fetchone()
    if not row:
        raise HTTPException(401, "Session expired. Please sign in.")
    return row


def access(project_id: str, request: Request, c=Depends(db), user=Depends(member)):
    p = one(
        c,
        "SELECT p.*,m.role FROM projects p JOIN project_members m ON p.id=m.project_id WHERE p.id=? AND m.user_id=?",
        project_id,
        user["id"],
    )
    if (
        p["role"] == "Demo Viewer"
        and request.method != "GET"
        and not request.url.path.endswith("/ask")
    ):
        raise HTTPException(403, "View only")
    return p


class Credentials(BaseModel):
    email: str = Field(pattern=r"^\S+@\S+\.\S+$", max_length=200)
    password: str = Field(min_length=10, max_length=200)


@app.post("/api/auth/register")
def register(body: Credentials, c=Depends(db)):
    u = uid()
    try:
        c.execute(
            "INSERT INTO users VALUES(?,?,?,?,?)",
            (
                u,
                body.email.lower(),
                password_hash(body.password),
                "Project Engineer",
                now(),
            ),
        )
    except sqlite3.IntegrityError:
        raise HTTPException(409, "Account unavailable")
    return session(c, u)


@app.post("/api/auth/login")
def login(body: Credentials, c=Depends(db)):
    row = c.execute(
        "SELECT * FROM users WHERE email=?", (body.email.lower(),)
    ).fetchone()
    if (
        not row
        or row["role"] == "Guest"
        or not verify_password(body.password, row["password_hash"])
    ):
        raise HTTPException(401, "Invalid login")
    return session(c, row["id"])


@app.post("/api/auth/logout")
def logout(authorization: str = Header(), c=Depends(db)):
    c.execute(
        "DELETE FROM sessions WHERE token=?", (authorization.removeprefix("Bearer "),)
    )


def project(c, user, name):
    p = uid()
    c.execute("INSERT INTO projects VALUES(?,?,?,?)", (p, name, user, now()))
    c.execute("INSERT INTO project_members VALUES(?,?,?)", (p, user, "Project Manager"))
    return p


@app.post("/api/demo")
def demo(c=Depends(db)):
    u = uid()
    c.execute("INSERT INTO users VALUES(?,?,?,?,?)", (u, u, "disabled", "Guest", now()))
    p = project(c, u, PROJECT["name"])
    for e in EVIDENCE:
        d = uid()
        c.execute(
            "INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)",
            (
                d,
                p,
                e.file_name,
                "",
                "Fictional excerpt",
                e.revision,
                d,
                "indexed",
                None,
                now(),
            ),
        )
        c.execute(
            "INSERT INTO chunks VALUES(?,?,?,?,?,?,?,?,?)",
            (uid(), d, p, 0, e.page_or_section, e.section, e.excerpt, None, now()),
        )
    return {**session(c, u), "project": p}


@app.get("/health")
def health(c=Depends(db)):
    c.execute("SELECT count(*) FROM projects")
    return {
        "status": "ok",
        "commit": os.getenv("RENDER_GIT_COMMIT", "local"),
        "temporary": cloud,
        "draft_model_configured": drafting.ready(),
    }


@app.get("/api/catalog")
def catalog():
    return json.loads(Path(__file__).with_name("catalog.json").read_text())


@app.get("/api/evaluation")
def evaluation():
    path = Path(__file__).with_name("metrics.json")
    return json.loads(path.read_text()) if path.exists() else {}


@app.get("/api/integrations/procore")
def integration():
    return dict(
        connected=False,
        mode="Mock only",
        entities=["projects", "documents", "rfis", "change orders", "submittals"],
    )


@app.get("/api/projects")
def projects(c=Depends(db), user=Depends(member)):
    return [
        dict(r)
        for r in c.execute(
            "SELECT p.id,p.name,m.role FROM projects p JOIN project_members m ON p.id=m.project_id WHERE m.user_id=? ORDER BY p.created_at DESC",
            (user["id"],),
        )
    ]


class Name(BaseModel):
    name: str = Field(min_length=1, max_length=120)


@app.post("/api/projects")
def create(body: Name, c=Depends(db), user=Depends(member)):
    return {"id": project(c, user["id"], body.name)}


base = "/api/projects/{project_id}"


def log(c, req, p, user, action, target):
    item = dict(
        workflow=uid(),
        role=p["role"],
        duration_ms=round((time.monotonic() - req.state.start) * 1000, 2),
    )
    c.execute(
        "INSERT INTO audit(project_id,actor,action,target,payload,created_at) VALUES(?,?,?,?,?,?)",
        (p["id"], user["id"], action, target, json.dumps(item), now()),
    )


def require_editor(p):
    if p["role"] not in ("Project Engineer", "Project Manager", "Administrator"):
        raise HTTPException(403, "Editor permission required")


@app.post(base + "/upload")
def upload(
    request: Request,
    file: UploadFile,
    revision: str = "Unspecified",
    c=Depends(db),
    p=Depends(access),
    user=Depends(member),
):
    require_editor(p)
    if cloud:
        raise HTTPException(403, "Uploads disabled on public preview")
    name = Path(file.filename or "").name
    if (
        Path(name).suffix.lower() not in ALLOWED
        or len(name) > 180
        or len(revision) > 60
    ):
        raise HTTPException(415, "Check format or revision")
    content = file.file.read(MAX_UPLOAD_BYTES + 1)
    if not content or len(content) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Empty or oversized file")
    with mutex:
        result = ingest_file(
            p["id"],
            name,
            content,
            revision,
            os.getenv("SITECLAUSE_VECTORS", "1") == "1",
        )
    log(c, request, p, user, result["status"], result["id"])
    return result


@app.delete(base + "/documents/{doc}")
def remove(
    doc: str, request: Request, c=Depends(db), p=Depends(access), user=Depends(member)
):
    require_editor(p)
    d = one(c, "SELECT * FROM documents WHERE project_id=? AND id=?", p["id"], doc)
    c.execute("DELETE FROM chunks WHERE document_id=?", (doc,))
    c.execute("DELETE FROM documents WHERE id=?", (doc,))
    log(c, request, p, user, "Removed index", doc)
    if d["file_path"] and Path(d["file_path"]).resolve().parent == UPLOAD_DIR.resolve():
        Path(d["file_path"]).unlink(missing_ok=True)


sql = """SELECT c.id AS chunk_id,c.document_id,c.text AS excerpt,c.page_or_section,c.section,d.revision,d.file_name FROM chunks c JOIN documents d ON c.document_id=d.id AND c.project_id=d.project_id WHERE c.project_id=? AND d.status='indexed' """


@app.get(base + "/documents/{doc}")
def source(doc: str, c=Depends(db), p=Depends(access)):
    return [
        dict(r)
        for r in c.execute(sql + "AND d.id=? ORDER BY c.ordinal", (p["id"], doc))
    ]


def pair(c, p, ids):
    if len(ids) != 2 or ids[0] == ids[1]:
        raise HTTPException(422, "Select two sources")
    a, b = [one(c, sql + "AND c.id=?", p["id"], i) for i in ids]
    return dict(
        evidence=[a, b],
        **compare_requirements(
            a["excerpt"],
            b["excerpt"],
            *[
                dict(
                    project=p["id"],
                    revision=x["revision"],
                    locator=x["page_or_section"],
                )
                for x in (a, b)
            ],
        ),
    )


@app.get(base + "/compare")
def compare(left: str, right: str, c=Depends(db), p=Depends(access)):
    return pair(c, p, [left, right])


@app.get(base + "/summary")
def summary(c=Depends(db), p=Depends(access)):
    docs = [
        dict(r)
        for r in c.execute(
            "SELECT id,file_name,revision,status,doc_type,error FROM documents WHERE project_id=?",
            (p["id"],),
        )
    ]
    rows = [dict(r) for r in c.execute(sql + "ORDER BY c.ordinal LIMIT 40", (p["id"],))]
    findings = []
    for a, b in combinations(rows, 2):
        if a["document_id"] == b["document_id"]:
            continue
        result = compare_requirements(a["excerpt"], b["excerpt"])
        if result["classification"] in (
            "Potential discrepancy",
            "Human review required",
            "Compatible requirements",
        ) and all(x["unit"] for x in result["requirements"]):
            findings.append(dict(evidence=[a, b], **result))
        if len(findings) >= 20:
            break
    rfis = [
        dict(json.loads(r["payload"]), id=r["id"], status=r["status"])
        for r in c.execute(
            "SELECT * FROM rfis WHERE project_id=? ORDER BY updated_at DESC", (p["id"],)
        )
    ]
    events = [
        dict(r)
        for r in c.execute(
            "SELECT * FROM audit WHERE project_id=? ORDER BY id DESC LIMIT 100",
            (p["id"],),
        )
    ]
    return dict(
        project=p,
        documents=docs,
        findings=findings,
        rfis=rfis,
        events=events,
        passages=c.execute(
            "SELECT count(*) FROM chunks WHERE project_id=?", (p["id"],)
        ).fetchone()[0],
        temporary=cloud,
    )


class Query(BaseModel):
    question: str = Field(min_length=1, max_length=1200)
    mode: str = "hybrid_rerank"
    revision: str = ""
    document: str = ""
    live: bool = False


@app.post(base + "/ask")
def ask(
    body: Query,
    request: Request,
    c=Depends(db),
    p=Depends(access),
    user=Depends(member),
):
    result = answer(
        p["id"],
        body.question,
        "keyword" if cloud else body.mode,
        body.revision,
        body.document,
        body.live and not cloud,
    )
    log(c, request, p, user, result["provider"], result["workflow_id"])
    return result


@app.get("/api/inference/metrics")
def metrics(authorization: str = Header("")):
    key = os.getenv("SITECLAUSE_METRICS_TOKEN", "")
    if not key or not secrets.compare_digest(
        authorization.encode(), ("Bearer " + key).encode()
    ):
        raise HTTPException(404, "Unavailable")
    return drafting.engine.metrics()


class Draft(BaseModel):
    sources: list[str] = Field(default_factory=list, max_length=2)
    subject: str = Field(default="", max_length=200)
    description: str = Field(default="", max_length=3000)
    question: str = Field(default="", max_length=1500)
    reviewer: str = Field(default="Project Manager", max_length=120)
    cost: str = Field(default="Requires assessment", max_length=300)
    schedule: str = Field(default="Requires assessment", max_length=300)


class CreateDraft(Draft):
    assisted: bool = False


class Change(Draft):
    status: str
    version: int


def save(c, request, p, user, r, status, number):
    t = now()
    r["history"].append(
        dict(
            time=t,
            status=status,
            actor=user["id"],
            snapshot={k: v for k, v in r.items() if k not in ("history", "evidence")},
        )
    )
    r["version"] = len(r["history"])
    c.execute(
        "INSERT INTO rfis VALUES(?,?,?,?,?,?,?) ON CONFLICT(id) DO UPDATE SET payload=excluded.payload,status=excluded.status,subject=excluded.subject,updated_at=excluded.updated_at",
        (number, p["id"], r["subject"], status, json.dumps(r), r["date"], t),
    )
    log(c, request, p, user, status, number)
    return dict(r, id=number, status=status)


@app.post(base + "/rfis")
def create_rfi(
    body: CreateDraft,
    request: Request,
    c=Depends(db),
    p=Depends(access),
    user=Depends(member),
):
    require_editor(p)
    r = dict(body.model_dump(exclude={"assisted"}), date=now(), history=[], evidence=[])
    if body.assisted and not body.sources:
        raise HTTPException(422, "Select two sources")
    if body.sources:
        start = time.monotonic()
        result = pair(c, p, body.sources)
        r.update(draft_rfi(result["evidence"]))
        r["description"] = result["classification"] + ". " + r["description"]
        r["generation"] = {"mode": "template"}
        if body.assisted:
            try:
                finding, trace = drafting.engine.draft(
                    result,
                    (user["id"], p["id"]),
                    start,
                    lambda: from_thread.run(request.is_disconnected),
                )
            except InterruptedError:
                raise HTTPException(499, "Request cancelled")
            r["generation"] = trace
            if finding:
                r["finding"] = finding.model_dump()
                r["question"] = finding.clarification
                r["subject"] = "Clarify " + finding.citations[0].scope + " requirements"
    return save(c, request, p, user, r, "Draft", "RFI-" + uid()[:12].upper())


@app.patch(base + "/rfis/{number}")
def change(
    number: str,
    body: Change,
    request: Request,
    c=Depends(db),
    p=Depends(access),
    user=Depends(member),
):
    c.execute("BEGIN IMMEDIATE")
    row = one(c, "SELECT * FROM rfis WHERE project_id=? AND id=?", p["id"], number)
    r = json.loads(row["payload"])
    if body.version != r["version"]:
        raise HTTPException(409, "Reload to see newer changes")
    if row["status"] == "Review":
        if p["role"] not in ("Administrator", "Project Manager", "Reviewer"):
            raise HTTPException(403, "Reviewer required")
        if body.status not in ("Approved", "Rejected", "Changes requested"):
            raise HTTPException(409, "Invalid review decision")
    elif row["status"] in ("Draft", "Changes requested") and body.status in (
        "Draft",
        "Review",
    ):
        require_editor(p)
        r.update(
            body.model_dump(
                exclude_unset=True, exclude={"sources", "version", "status"}
            )
        )
        if body.status == "Review" and not all(
            r[k].strip() for k in ["subject", "description", "question", "reviewer"]
        ):
            raise HTTPException(
                422, "Complete subject, description, question and reviewer"
            )
    else:
        raise HTTPException(409, "Invalid transition")
    if r.get("finding") and body.status in ("Review", "Approved"):
        try:
            drafting.verify(pair(c, p, r["sources"]), r["finding"])
        except (ValueError, HTTPException):
            raise HTTPException(409, "Evidence changed. Create a new draft.")
    return save(c, request, p, user, r, body.status, number)


@app.get(base + "/rfis/{number}/export.pdf")
def export(number: str, p=Depends(access), c=Depends(db)):
    row = one(c, "SELECT * FROM rfis WHERE project_id=? AND id=?", p["id"], number)
    r = json.loads(row["payload"])
    lines = [p["name"], number + " | " + row["status"], r["date"][:10]] + [
        k.upper() + "\n" + r[k]
        for k in ["subject", "reviewer", "description", "question", "cost", "schedule"]
    ]
    lines += [
        "SOURCE   "
        + e["file_name"]
        + " / "
        + e["revision"]
        + " / "
        + e["page_or_section"]
        + " / "
        + e["section"]
        + "\n"
        + e["excerpt"]
        for e in r["evidence"]
    ]
    lines += ["REVIEW HISTORY"] + [
        x["time"][:19] + "   " + x["status"] + "   " + x["actor"][:10]
        for x in r["history"]
    ]
    import textwrap

    wrapped = [
        part
        for line in "\n\n".join(lines).splitlines()
        for part in textwrap.wrap(line, 76) or [""]
    ]
    with fitz.open() as pdf:
        for i in range(0, len(wrapped), 43):
            page = pdf.new_page()
            page.insert_text(
                (44, 48),
                "SITECLAUSE    /    REQUEST FOR INFORMATION",
                fontsize=14,
                color=(0.08, 0.17, 0.27),
            )
            page.insert_text(
                (44, 85),
                "\n".join(wrapped[i : i + 43]),
                fontname="cour",
                fontsize=10,
                lineheight=1.5,
            )
            page.insert_text(
                (44, 790),
                f"Internal review   /   {number}     {i // 43 + 1}",
                fontsize=9,
            )
        return Response(
            pdf.tobytes(),
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{number}.pdf"'},
        )


dist = ROOT / "frontend/dist"
if dist.exists():
    app.mount("/", StaticFiles(directory=dist, html=True))
