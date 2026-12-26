import json, time
from pathlib import Path
from app.db import connect, now
from app.ingest import ingest_file

root=Path(__file__).resolve().parents[1]; records=json.loads((root/'evaluation/ground_truth/documents.json').read_text())['documents']; projects={}
c=connect()
c.execute("DELETE FROM chunks WHERE document_id IN (SELECT id FROM documents WHERE status='failed')")
c.execute("DELETE FROM documents WHERE status='failed'")
for r in records:
    pid='eval-'+str(r['project']).lower().replace(' ','-')
    projects[r['project']]=pid; c.execute('INSERT OR IGNORE INTO projects VALUES(?,?,?,?)',(pid,r['project'],None,now()))
c.commit(); c.close()
started=time.perf_counter(); results=[]
for i,r in enumerate(records,1):
    path=root/'evaluation/datasets/documents'/r['file']; results.append(ingest_file(projects[r['project']],path.name,path.read_bytes())); print(f'{i}/{len(records)} {path.name} {results[-1]["status"]}',flush=True)
elapsed=time.perf_counter()-started
(root/'evaluation/results/ingestion_eval.json').write_text(json.dumps({'documents':len(records),'elapsed_seconds':elapsed,'results':results,'projects':projects},indent=2))
print(json.dumps({'documents':len(records),'elapsed_seconds':round(elapsed,2),'indexed':sum(r['status']=='indexed' for r in results)}))
