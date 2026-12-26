import time, uuid
from .inference import generate
from .retrieval import search

def answer(project_id, question, mode='hybrid'):
    workflow_id=f"wf-{uuid.uuid4().hex[:10]}"; started=time.perf_counter(); evidence,trace=search(project_id,question,3,mode)
    if not evidence or evidence[0]['score'] < .08:
        return {"workflow_id":workflow_id,"answer":"I cannot answer from the indexed project documents.","abstained":True,"evidence":[],"trace":trace}
    context='\n\n'.join(f"SOURCE {i+1}: {e['file_name']} | {e['page_or_section']} | {e['section']} | {e['excerpt']}" for i,e in enumerate(evidence))
    prompt=f'''You are a construction document review assistant. Use only the sources below. Do not decide which engineering requirement governs. Return ONLY valid JSON, with citation_numbers as an array of integer source numbers such as [1,2]. If evidence is insufficient, say so. Keys: answer, uncertainty, citation_numbers, missing_information.\nQuestion: {question}\nSources:\n{context}'''
    try: result,model=generate(prompt,schema=True); model['workflow_latency_ms']=round((time.perf_counter()-started)*1000)
    except Exception as exc: return {"workflow_id":workflow_id,"answer":"Live inference failed; review the cited passages manually.","abstained":True,"evidence":evidence,"trace":trace,"error":str(exc)}
    if not isinstance(result.get('answer'),str) or not isinstance(result.get('citation_numbers',[]),list) or any(not isinstance(i,int) for i in result.get('citation_numbers',[])):
        return {"workflow_id":workflow_id,"answer":"Model output failed schema validation; review the cited passages manually.","abstained":True,"evidence":evidence,"trace":{**trace,"model":model},"validation":"failed"}
    citations=[evidence[i-1] for i in result.get('citation_numbers',[]) if 1<=i<=len(evidence)]
    return {"workflow_id":workflow_id,"answer":result.get('answer',''),"uncertainty":result.get('uncertainty',''),"missing_information":result.get('missing_information',''),"abstained":False,"evidence":citations,"trace":{**trace,"model":model}}

def draft_rfi(project_id, conflict_text):
    evidence,trace=search(project_id,conflict_text,3,'hybrid'); context='\n'.join(f"SOURCE {i+1}: {e['file_name']} | {e['page_or_section']}: {e['excerpt']}" for i,e in enumerate(evidence))
    prompt=f'''Draft a construction RFI using only these sources. Do not choose a governing requirement or invent cost/schedule impacts. Return ONLY valid JSON. cited_numbers must be integer source numbers such as [1,2], never values or prose. Keys: subject, description, clarification_requested, specification_section, cited_numbers, cost_implication, schedule_implication. Sources:\n{context}\nConflict: {conflict_text}'''
    result,model=generate(prompt,schema=True)
    cited_numbers=result.get('cited_numbers',[]) if isinstance(result,dict) else []
    valid=isinstance(result,dict) and isinstance(result.get('subject'),str) and isinstance(result.get('description'),str) and isinstance(cited_numbers,list) and all(isinstance(i,int) for i in cited_numbers)
    cited=[evidence[i-1] for i in cited_numbers if 1<=i<=len(evidence)] if valid else []
    if not valid: result={**(result if isinstance(result,dict) else {}),"validation_error":"RFI structured output failed schema validation"}
    return {"rfi":result,"evidence":cited,"model":model,"trace":trace}
