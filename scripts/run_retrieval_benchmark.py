import json, math, statistics, time
from pathlib import Path
from app.retrieval import search

root=Path(__file__).resolve().parents[1]; data=json.loads((root/'evaluation/ground_truth/retrieval_questions.json').read_text()); questions=data['held_out']; ids={p:f"eval-{p.lower().replace(' ','-')}" for p in ['Bayview Medical Center Expansion','Redwood Transit Hub','Harborview Student Housing']}
def dcg(vals): return sum(v/math.log2(i+2) for i,v in enumerate(vals))
results={}
for mode in ['keyword','vector','hybrid','hybrid_rerank']:
    rows=[]; lat=[]; hits=[]
    for q in questions:
        started=time.perf_counter(); items,trace=search(ids[q['project']],q['question'],5,mode); lat.append((time.perf_counter()-started)*1000)
        docs=[x['file_name'] for x in items]; expected=q['expected_document']; rel=[1 if d==expected else 0 for d in docs]; rank=(docs.index(expected)+1 if expected in docs else None); hits.append(rank)
        rows.append({'question':q['question'],'expected_document':expected,'retrieved':items,'rank':rank})
    recall=sum(r is not None for r in hits)/len(hits); precision=sum(sum(1 for x in rows[i]['retrieved'] if x['file_name']==questions[i]['expected_document'])/5 for i in range(len(rows)))/len(rows)
    mrr=sum(1/r for r in hits if r)/len(hits); ndcg=sum(dcg([1 if x['file_name']==questions[i]['expected_document'] else 0 for x in rows[i]['retrieved']])/dcg([1]) for i in range(len(rows)))/len(rows)
    results[mode]={'sample_size':len(questions),'recall_at_5':recall,'precision_at_5':precision,'mrr':mrr,'ndcg_at_5':ndcg,'latency_p50_ms':statistics.median(lat),'latency_p95_ms':sorted(lat)[max(0,math.ceil(.95*len(lat))-1)],'predictions':rows}
(root/'evaluation/results/retrieval_benchmark.json').write_text(json.dumps({'provenance':'Real local Ollama embeddings over original synthetic held-out documents','results':results},indent=2))
for k,v in results.items(): print(k,{x:v[x] for x in ['sample_size','recall_at_5','mrr','latency_p50_ms','latency_p95_ms']})
