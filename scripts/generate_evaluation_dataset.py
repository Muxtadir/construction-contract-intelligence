"""Create original synthetic construction documents and independent labels.
These are fictional portfolio fixtures, not customer or public-source documents."""
import json, shutil
from pathlib import Path
import fitz
from docx import Document

ROOT=Path(__file__).resolve().parents[1]; OUT=ROOT/'evaluation'/'datasets'/'documents'; LABELS=ROOT/'evaluation'/'ground_truth'
OUT.mkdir(parents=True,exist_ok=True); LABELS.mkdir(parents=True,exist_ok=True)
for p in OUT.iterdir():
    if p.is_file(): p.unlink()
projects=['Bayview Medical Center Expansion','Redwood Transit Hub','Harborview Student Housing']
topics=[
 ('concrete', 'Structural concrete for the parking structure columns shall have a minimum compressive strength of 4,000 psi at 28 days.'),
 ('concrete-alt', 'The structural drawing schedule identifies 5,000 psi concrete for parking structure columns at grid C5.'),
 ('electrical', 'Emergency generator feeders shall be copper conductors in raceway and tested before energization.'),
 ('material', 'Exterior curtainwall sealant shall be silicone, color selected by the architect.'),
 ('deadline', 'Level 2 rough-in must be complete by September 18, 2026.'),
 ('delivery', 'Air handling units shall arrive at the site no later than August 4, 2026.'),
 ('warranty', 'Roofing work carries a twenty-year manufacturer warranty.'),
 ('scope', 'The electrical subcontractor is responsible for branch circuit installation and labeling.'),
 ('quantity', 'Provide 126 linear feet of stainless steel handrail at Stair 3.'),
 ('change', 'Change Order 02 revises the substantial completion date to November 30, 2026.'),
]
records=[]
for i in range(30):
    project=projects[i%3]; topic,text=topics[i%len(topics)]; rev=f'Rev {i%3}'
    body=f"{project}\nDocument {i+1:02d}: {topic.title()} Requirement\nRevision: {rev}\nSection 03 30 00 / 26 05 00\n\n{text}\n\nThis original synthetic document is supplied for evaluation of SiteClause AI. It contains no customer data."
    ext=['.txt','.docx','.pdf'][i%3]; path=OUT/f'{project.lower().replace(" ","-")}-{i+1:02d}{ext}'
    if ext=='.txt': path.write_text(body)
    elif ext=='.docx':
        d=Document(); [d.add_paragraph(line) for line in body.split('\n')]; d.save(path)
    else:
        pdf=fitz.open(); page=pdf.new_page(); page.insert_text((54,72),body,fontsize=11); pdf.save(path); pdf.close()
    records.append({'id':path.stem,'project':project,'file':path.name,'topic':topic,'revision':rev,'expected_text':text})
(LABELS/'documents.json').write_text(json.dumps({'provenance':'Original synthetic documents generated locally; not customer data','documents':records},indent=2))
questions=[]
for r in records:
    questions.append({'question':f"What is the requirement for {r['topic']} in {r['project']}?",'project':r['project'],'expected_document':r['file'],'expected_phrase':r['expected_text'][:45]})
variants=['Which clause states','Find the source passage for','What does the latest indexed document say about','Identify the requirement covering']
base=list(questions)
for i in range(100-len(base)):
    r=records[i%len(records)]; questions.append({'question':f"{variants[i%len(variants)]} {r['topic']} in {r['project']}?",'project':r['project'],'expected_document':r['file'],'expected_phrase':r['expected_text'][:45]})
unanswerable=[{'question':f'What is the asbestos abatement budget for {p}?','project':p,'expected_documents':[]} for p in projects for _ in range(10)]
(LABELS/'retrieval_questions.json').write_text(json.dumps({'development':questions[:75],'held_out':questions[75:],'unanswerable':unanswerable},indent=2))
comparisons=[]
for i in range(100):
    family=lambda t: 'concrete' if t=='concrete-alt' else t
    pair=[(0,21),(10,1),(20,11)][i] if i<3 else (i%30,(i+1)%30)
    a=records[pair[0]]; b=records[pair[1]]
    same_scope=family(a['topic'])==family(b['topic']) and a['project']==b['project']; comparisons.append({'id':f'C-{i+1:03d}','left':a['file'],'right':b['file'],'same_scope':same_scope,'conflict':same_scope and a['expected_text']!=b['expected_text']})
(LABELS/'comparison_cases.json').write_text(json.dumps(comparisons,indent=2))
rfi=[{'id':f'RFI-{i+1:03d}','project':r['project'],'conflict':r['expected_text'],'expected_fields':['subject','description','clarification_requested','specification_section','cited_numbers']} for i,r in enumerate(records[:25])]
(LABELS/'rfi_cases.json').write_text(json.dumps(rfi,indent=2))
print(json.dumps({'documents':len(records),'projects':len(projects),'retrieval_questions':len(questions),'unanswerable':len(unanswerable),'comparison_cases':len(comparisons),'rfi_cases':len(rfi)}))
