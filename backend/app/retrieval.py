import json, math, re, time
from .db import connect
from .inference import embed, InferenceError
from .data import EVIDENCE

def tokens(s): return re.findall(r"[a-z0-9]+",s.lower())
def cosine(a,b):
    dot=sum(x*y for x,y in zip(a,b)); na=math.sqrt(sum(x*x for x in a)); nb=math.sqrt(sum(x*x for x in b))
    return dot/(na*nb) if na and nb else 0.0

def search(project_id, query, limit=5, mode="hybrid"):
    started=time.perf_counter(); c=connect(); rows=c.execute("SELECT c.*,d.file_name,d.revision FROM chunks c JOIN documents d ON d.id=c.document_id WHERE c.project_id=? AND d.status='indexed'",(project_id,)).fetchall(); c.close()
    if not rows and project_id == 'bayview':
        return _fallback_search(query,limit)
    if not rows: return [], {"mode":mode,"latency_ms":0,"count":0}
    qtokens=set(tokens(query)); semantic={}; provider=None
    if mode in ('vector','hybrid','hybrid_rerank'):
        try:
            vectors,provider=embed([query]); qv=vectors[0]
            semantic={r['id']:cosine(qv,json.loads(r['embedding'])) for r in rows}
        except InferenceError:
            mode='keyword_fallback'; provider={"provider":"none","mode":"fallback","reason":"embedding provider unavailable"}
    keyword={r['id']:sum(1 for t in qtokens if t in set(tokens(r['text'])))/(len(qtokens) or 1) for r in rows}
    ranked=[]
    for r in rows:
        if mode in ('keyword','keyword_fallback'): score=keyword[r['id']]
        elif mode=='vector': score=semantic[r['id']]
        else: score=.55*semantic[r['id']]+.45*keyword[r['id']]
        ranked.append((score,r))
    ranked.sort(key=lambda x:x[0], reverse=True)
    if mode=='hybrid_rerank':
        ranked.sort(key=lambda x:(.45*semantic.get(x[1]['id'],0)+.35*keyword[x[1]['id']]+.20*(len(qtokens & set(tokens(x[1]['text'])))/(len(qtokens) or 1))), reverse=True)
    results=[{"chunk_id":r['id'],"document_id":r['document_id'],"file_name":r['file_name'],"revision":r['revision'],"page_or_section":r['page_or_section'],"section":r['section'],"excerpt":r['text'],"score":round(score,5)} for score,r in ranked[:limit]]
    return results,{"mode":mode,"latency_ms":round((time.perf_counter()-started)*1000),"count":len(results),"embedding":provider}

def _fallback_search(query,limit):
    started=time.perf_counter(); q=set(tokens(query)); ranked=[]
    for i,e in enumerate(EVIDENCE):
        score=sum(1 for t in q if t in set(tokens(e.excerpt)))/(len(q) or 1)
        ranked.append((score,e,i))
    ranked.sort(key=lambda x:x[0],reverse=True)
    items=[{"chunk_id":f"demo-{i}","document_id":e.document_id,"file_name":e.file_name,"revision":e.revision,"page_or_section":e.page_or_section,"section":e.section,"excerpt":e.excerpt,"score":round(score,5)} for score,e,i in ranked[:limit] if score>0]
    return items,{"mode":"keyword_fallback","latency_ms":round((time.perf_counter()-started)*1000),"count":len(items),"embedding":{"provider":"none","mode":"fallback","reason":"temporary demo dataset"}}
