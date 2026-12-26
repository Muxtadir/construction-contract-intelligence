import csv, hashlib, re
from pathlib import Path
from docx import Document as DocxDocument
import fitz
from .db import connect, now
from .inference import embed, InferenceError
from .config import UPLOAD_DIR

ALLOWED={".pdf",".docx",".txt",".csv"}

def extract(path: Path):
    ext=path.suffix.lower(); pages=[]
    if ext=='.pdf':
        doc=fitz.open(path)
        for i,p in enumerate(doc): pages.append((f"p. {i+1}", "", p.get_text("text")))
    elif ext=='.docx':
        doc=DocxDocument(path); text='\n'.join(p.text for p in doc.paragraphs); pages=[("paragraphs", "", text)]
    elif ext=='.csv':
        with path.open(newline='', encoding='utf-8-sig', errors='ignore') as f: text='\n'.join(' | '.join(row) for row in csv.reader(f))
        pages=[("CSV", "", text)]
    else: pages=[("text", "", path.read_text(encoding='utf-8-sig', errors='ignore'))]
    return pages

def chunk_pages(pages, size=900, overlap=120):
    out=[]
    for loc, section, text in pages:
        clean=re.sub(r'\s+',' ',text).strip()
        for start in range(0, max(len(clean),1), max(size-overlap,1)):
            piece=clean[start:start+size]
            if piece: out.append((loc, section or _section(piece), piece))
            if start+size>=len(clean): break
    return out

def _section(text):
    m=re.search(r'\b(?:section|specification|division)\s+([0-9][0-9 A-Za-z.-]*)',text,re.I)
    return m.group(0) if m else "Unclassified"

def ingest_file(project_id, filename, content):
    ext=Path(filename).suffix.lower()
    if ext not in ALLOWED: raise ValueError(f"Unsupported file type: {ext}")
    digest=hashlib.sha256(content).hexdigest(); c=connect()
    duplicate=c.execute("SELECT id,file_name FROM documents WHERE project_id=? AND content_hash=?",(project_id,digest)).fetchone()
    if duplicate: c.close(); return {"id":duplicate[0],"status":"duplicate","file_name":duplicate[1]}
    doc_id=hashlib.sha1((project_id+digest).encode()).hexdigest()[:16]; path=UPLOAD_DIR / f"{doc_id}{ext}"; path.write_bytes(content)
    c.execute("INSERT INTO documents VALUES(?,?,?,?,?,?,?,?,?,?)",(doc_id,project_id,filename,str(path),ext[1:].upper(),"Uploaded",digest,"processing",None,now())); c.commit()
    try:
        chunks=chunk_pages(extract(path)); vectors, provider=embed([x[2] for x in chunks])
        for i,((loc,section,text),vector) in enumerate(zip(chunks,vectors)):
            c.execute("INSERT INTO chunks VALUES(?,?,?,?,?,?,?,?,?)",(f"{doc_id}-{i}",doc_id,project_id,i,loc,section,text,__import__('json').dumps(vector),now()))
        c.execute("UPDATE documents SET status=? WHERE id=?",("indexed",doc_id)); c.commit()
        result={"id":doc_id,"status":"indexed","chunks":len(chunks),"embedding":provider}
    except Exception as e:
        c.execute("UPDATE documents SET status=?,error=? WHERE id=?",("failed",str(e),doc_id)); c.commit(); result={"id":doc_id,"status":"failed","error":str(e)}
    c.close(); return result
