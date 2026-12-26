import json, sqlite3
from pathlib import Path
from app.config import DB_PATH
from app.comparison import compare_requirements
root=Path(__file__).resolve().parents[1]; cases=json.loads((root/'evaluation/ground_truth/comparison_cases.json').read_text()); c=sqlite3.connect(DB_PATH); c.row_factory=sqlite3.Row
def text(file):
 r=c.execute("SELECT c.text FROM chunks c JOIN documents d ON d.id=c.document_id WHERE d.file_name=? LIMIT 1",(file,)).fetchone(); return r['text'] if r else ''
pred=[]
for x in cases:
 out=compare_requirements(text(x['left']),text(x['right'])); pred.append({'id':x['id'],'expected':x['conflict'],'predicted':out['conflict'],'details':out})
tp=sum(x['expected'] and x['predicted'] for x in pred); fp=sum((not x['expected']) and x['predicted'] for x in pred); fn=sum(x['expected'] and not x['predicted'] for x in pred); tn=len(pred)-tp-fp-fn
precision=tp/(tp+fp) if tp+fp else 0; recall=tp/(tp+fn) if tp+fn else 0; f1=2*precision*recall/(precision+recall) if precision+recall else 0
out={'sample_size':len(pred),'accuracy':(tp+tn)/len(pred),'precision':precision,'recall':recall,'f1':f1,'false_positives':fp,'false_negatives':fn,'confusion_matrix':{'tp':tp,'tn':tn,'fp':fp,'fn':fn},'predictions':pred}
(root/'evaluation/results/conflict_benchmark.json').write_text(json.dumps(out,indent=2)); print(json.dumps({k:out[k] for k in ['sample_size','accuracy','precision','recall','f1','false_positives','false_negatives']}))
