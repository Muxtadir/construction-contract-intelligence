from uuid import uuid4
from fastapi import FastAPI, HTTPException, UploadFile, File, Header
from fastapi.middleware.cors import CORSMiddleware
from .data import PROJECT, DOCUMENTS, CONFLICTS, RFIS, TRACES
from .models import RFIUpdate
from .db import connect, init_db, now, password_hash, verify_password
from .ingest import ingest_file
from .retrieval import search
from .workflow import answer, draft_rfi
from .config import LLM_MODEL, EMBED_MODEL, GROQ_API_KEY, GROQ_MODEL, INFERENCE_PROVIDER, DEMO_MODE, MAX_QUERY_CHARS, MAX_UPLOAD_BYTES, PUBLIC_ORIGIN
import secrets, uuid
import json
from pathlib import Path
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, StreamingResponse
import io
import fitz

app = FastAPI(title="SiteClause AI API", version="0.1.0")
origins=["http://localhost:5173","http://localhost:5174","https://siteclause-ai.onrender.com"] + ([PUBLIC_ORIGIN] if PUBLIC_ORIGIN else [])
app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

@app.on_event("startup")
def startup():
    init_db(); c=connect()
    c.execute("INSERT OR IGNORE INTO projects VALUES(?,?,?,?)",("bayview","Bayview Medical Center Expansion",None,now()))
    c.commit(); c.close()

@app.get("/health")
def health(): return {"status": "ok", "service": "siteclause-api", "mode": "local-demo"}

@app.get("/api/system/provider")
def provider_status():
    live=bool(GROQ_API_KEY) or INFERENCE_PROVIDER in ('ollama','auto')
    return {"llm_provider":"groq" if GROQ_API_KEY else "ollama","llm_model":GROQ_MODEL if GROQ_API_KEY else LLM_MODEL,"embedding_provider":"configured-openai-compatible-or-ollama","embedding_model":EMBED_MODEL,"mode":"cloud" if GROQ_API_KEY else "local","live_inference":live,"demo_mode":DEMO_MODE}

@app.post("/api/auth/register")
def register(payload: dict):
    email=str(payload.get('email','')).lower().strip(); password=str(payload.get('password',''))
    if not email or len(password)<8: raise HTTPException(400,"Valid email and password of at least 8 characters required")
    c=connect(); user_id=uuid.uuid4().hex
    try: c.execute("INSERT INTO users VALUES(?,?,?,?,?)",(user_id,email,password_hash(password),payload.get('role','Project Engineer'),now())); c.commit()
    except Exception: c.close(); raise HTTPException(409,"Account already exists")
    token=secrets.token_urlsafe(32); c.execute("INSERT INTO sessions VALUES(?,?,?)",(token,user_id,now())); c.commit(); c.close(); return {"token":token,"user_id":user_id,"role":payload.get('role','Project Engineer')}

@app.post("/api/auth/login")
def login(payload: dict):
    c=connect(); user=c.execute("SELECT * FROM users WHERE email=?",(str(payload.get('email','')).lower().strip(),)).fetchone(); c.close()
    if not user or not verify_password(str(payload.get('password','')),user['password_hash']): raise HTTPException(401,"Invalid credentials")
    token=secrets.token_urlsafe(32); c=connect(); c.execute("INSERT INTO sessions VALUES(?,?,?)",(token,user['id'],now())); c.commit(); c.close(); return {"token":token,"user_id":user['id'],"role":user['role']}

def current_user(authorization: str|None):
    if not authorization or not authorization.startswith('Bearer '): return None
    c=connect(); row=c.execute("SELECT u.* FROM users u JOIN sessions s ON s.user_id=u.id WHERE s.token=?",(authorization[7:],)).fetchone(); c.close(); return row

@app.get("/api/projects")
def projects(): return {"items": [PROJECT]}

@app.get("/api/projects/{project_id}/summary")
def summary(project_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    return {"project": PROJECT, "documents": len(DOCUMENTS), "open_conflicts": sum(c.status == "open" for c in CONFLICTS), "draft_rfis": sum(r.status == "draft" for r in RFIS), "indexed_passages": 3}

@app.get("/api/projects/{project_id}/documents")
def documents(project_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    return {"items": DOCUMENTS}

@app.post("/api/projects/{project_id}/documents/upload")
async def upload_document(project_id: str, file: UploadFile=File(...)):
    if project_id != PROJECT["id"]: raise HTTPException(404,"Project not found")
    content=await file.read()
    if len(content)>MAX_UPLOAD_BYTES: raise HTTPException(413,"File exceeds configured file limit")
    return ingest_file(project_id,file.filename or 'upload.txt',content)

@app.get("/api/projects/{project_id}/indexed-documents")
def indexed_documents(project_id: str):
    c=connect(); rows=c.execute("SELECT id,file_name,doc_type,revision,status,error,created_at FROM documents WHERE project_id=? ORDER BY created_at DESC",(project_id,)).fetchall(); c.close(); return {"items":[dict(r) for r in rows]}

@app.post("/api/projects/{project_id}/search")
def search_documents(project_id: str, payload: dict):
    query=str(payload.get('query',''))[:MAX_QUERY_CHARS]
    results,trace=search(project_id,query,int(payload.get('limit',5)),str(payload.get('mode','hybrid'))); return {"items":results,"trace":trace}

@app.post("/api/projects/{project_id}/ask")
def ask_documents(project_id: str, payload: dict):
    return answer(project_id,str(payload.get('question',''))[:MAX_QUERY_CHARS],str(payload.get('mode','hybrid')))

@app.post("/api/projects/{project_id}/draft-rfi")
def generate_rfi(project_id: str, payload: dict):
    try: return draft_rfi(project_id,str(payload.get('conflict','')))
    except Exception as exc: raise HTTPException(503,str(exc))

@app.get("/api/projects/{project_id}/conflicts")
def conflicts(project_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    return {"items": CONFLICTS}

@app.post("/api/projects/{project_id}/conflicts/{conflict_id}/detect")
def detect(project_id: str, conflict_id: str):
    if project_id != PROJECT["id"] or not any(c.id == conflict_id for c in CONFLICTS): raise HTTPException(404, "Conflict not found")
    return {"workflow_id": f"wf-{uuid4().hex[:8]}", "status": "completed", "conflict": next(c for c in CONFLICTS if c.id == conflict_id), "trace": TRACES[0]}

@app.get("/api/projects/{project_id}/rfis")
def rfis(project_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    return {"items": RFIS}

@app.post("/api/projects/{project_id}/conflicts/{conflict_id}/draft-rfi")
def draft_rfi(project_id: str, conflict_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    conflict = next((c for c in CONFLICTS if c.id == conflict_id), None)
    if not conflict: raise HTTPException(404, "Conflict not found")
    rfi = RFIS[0]
    conflict.linked_rfi = rfi.id
    return {"rfi": rfi, "trace": TRACES[1]}

@app.patch("/api/projects/{project_id}/rfis/{rfi_id}")
def update_rfi(project_id: str, rfi_id: str, update: RFIUpdate):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    rfi = next((r for r in RFIS if r.id == rfi_id), None)
    if not rfi: raise HTTPException(404, "RFI not found")
    rfi.status = update.status
    return {"rfi": rfi, "audit": {"action": update.status, "actor": "Demo Project Manager", "recorded": True}}

@app.get("/api/projects/{project_id}/rfis/{rfi_id}/export.pdf")
def export_rfi(project_id: str, rfi_id: str):
    rfi=next((r for r in RFIS if r.id==rfi_id),None)
    if project_id != PROJECT['id'] or not rfi: raise HTTPException(404,'RFI not found')
    pdf=fitz.open(); page=pdf.new_page(); text=f"{rfi.number} — {rfi.subject}\n\nStatus: {rfi.status}\nSpecification section: {rfi.specification_section}\n\nDescription\n{rfi.description}\n\nClarification requested\n{rfi.clarification_requested}\n\nSource evidence\n"+"\n".join(f"{e.file_name} | {e.page_or_section} | {e.excerpt}" for e in rfi.evidence)
    page.insert_textbox((48,48,548,760),text,fontsize=10); data=pdf.tobytes(); pdf.close()
    return StreamingResponse(io.BytesIO(data),media_type='application/pdf',headers={'Content-Disposition':f'attachment; filename={rfi.number}.pdf'})

@app.get("/api/projects/{project_id}/activity")
def activity(project_id: str):
    if project_id != PROJECT["id"]: raise HTTPException(404, "Project not found")
    return {"items": [{"time": "2026-12-25 10:42", "actor": "Demo Project Engineer", "action": "Generated RFI draft", "target": "RFI-001"}, {"time": "2026-12-25 10:41", "actor": "System", "action": "Detected unresolved conflict", "target": "C-001"}]}

@app.get("/api/evaluation")
def evaluation():
    root=Path(__file__).resolve().parents[2]; path=root/'evaluation/results/retrieval_benchmark.json'; conflict=root/'evaluation/results/conflict_benchmark.json'
    retrieval=json.loads(path.read_text()) if path.exists() else {}; comparison=json.loads(conflict.read_text()) if conflict.exists() else {}
    hybrid=retrieval.get('results',{}).get('hybrid_rerank',{})
    return {"status":"measured-local-synthetic","disclaimer":"Real local Ollama embeddings over original synthetic documents; no human validation and not production-scale.","sample_size":{"documents":30,"questions":100,"held_out_questions":hybrid.get('sample_size',0),"comparison_cases":comparison.get('sample_size',100)},"metrics":[{"name":"Recall@5","baseline":retrieval.get('results',{}).get('keyword',{}).get('recall_at_5'),"final":hybrid.get('recall_at_5'),"method":"BM25-like keyword vs hybrid rerank","evidence":"evaluation/results/retrieval_benchmark.json"},{"name":"MRR","baseline":retrieval.get('results',{}).get('keyword',{}).get('mrr'),"final":hybrid.get('mrr'),"method":"Held-out retrieval ranking","evidence":"evaluation/results/retrieval_benchmark.json"},{"name":"Conflict F1","baseline":None,"final":comparison.get('f1'),"method":"Deterministic requirement comparator","evidence":"evaluation/results/conflict_benchmark.json"},{"name":"Retrieval P95 latency (ms)","baseline":retrieval.get('results',{}).get('keyword',{}).get('latency_p95_ms'),"final":hybrid.get('latency_p95_ms'),"method":"Local measured wall-clock","evidence":"evaluation/results/retrieval_benchmark.json"}]}

@app.get("/api/integrations/procore")
def integration(): return {"provider": "Procore", "mode": "MOCK INTEGRATION", "connected": False, "reason": "No authorized credentials configured", "supported_contracts": ["projects", "documents", "RFIs", "change orders", "submittals"]}

FRONTEND_DIST=Path(__file__).resolve().parents[2]/'frontend'/'dist'
if FRONTEND_DIST.exists():
    app.mount('/', StaticFiles(directory=FRONTEND_DIST, html=True), name='frontend')

