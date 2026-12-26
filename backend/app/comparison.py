import re

STOP={'the','for','shall','be','at','and','of','in','to','a','an','this','document','revision','section','original','synthetic','contains','no','customer','data'}
def _words(text): return {w for w in re.findall(r'[a-z]{3,}',text.lower()) if w not in STOP}
def _values(text): return set(re.findall(r'\b\d[\d,]*(?:\.\d+)?\s*(?:psi|feet|years?|days?|%|linear feet)\b|\b(?:january|february|march|april|may|june|july|august|september|october|november|december)\s+\d{1,2},?\s+\d{4}\b',text.lower()))
def compare_requirements(left, right):
    lw,rw=_words(left),_words(right); overlap=len(lw&rw)/max(1,len(lw|rw)); lv,rv=_values(left),_values(right)
    same_scope=overlap>=.35; conflict=same_scope and bool(lv and rv and lv!=rv)
    return {'same_scope':same_scope,'conflict':conflict,'scope_similarity':round(overlap,4),'left_values':sorted(lv),'right_values':sorted(rv),'uncertainty':'Human review required; the comparator does not choose a governing requirement.'}
