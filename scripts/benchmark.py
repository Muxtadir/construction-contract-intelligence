"""Frozen lexical lookup probes. Labels derive from source location, never classifier output."""

from app.retrieval import rank
from app.comparison import compare_requirements
from app.workflow import draft_rfi
from pathlib import Path
import random, re, json, time, statistics, math

root = Path(__file__).resolve().parents[1]
raw = root / "evaluation/results/release.json"
rows = []
for i, line in enumerate((root / "datasets/public/chunks.jsonl").open()):
    d, l, s, t = json.loads(line)
    rows.append(
        dict(
            id=i,
            document_id=d,
            page_or_section=l,
            file_name=d,
            revision="source",
            section=s,
            text=t,
            embedding=None,
        )
    )
rng = random.Random(932)
pool = [x for x in rows if len(x["text"]) > 550 and "shall" in x["text"].lower()]
rng.shuffle(pool)
items = []
for x in pool:
    terms = list(dict.fromkeys(re.findall("[a-z]{6,}", x["text"].lower())))
    if len(terms) < 8:
        continue
    items.append((x, "Which passage addresses " + " ".join(rng.sample(terms, 5)) + "?"))
    if len(items) == 125:
        break


def run(x, q):
    start = time.perf_counter()
    hits, _ = rank(rows, q)
    elapsed = (time.perf_counter() - start) * 1000
    ids = [e["chunk_id"] for e in hits]
    return dict(
        id=x["id"],
        question=q,
        top=ids,
        rank=ids.index(x["id"]) + 1 if x["id"] in ids else 0,
        doc=hits[0]["document_id"] == x["document_id"],
        page=(hits[0]["document_id"], hits[0]["page_or_section"])
        == (x["document_id"], x["page_or_section"]),
        ms=elapsed,
    )


dev = [run(*x) for x in items[:25]]
test = [run(*x) for x in items[25:]]
mean = statistics.mean


def summary(test):
    ranks = [x["rank"] for x in test]
    times = sorted(x["ms"] for x in test)
    return {
        **{f"Recall@{k}": mean(0 < r <= k for r in ranks) for k in [1, 3, 5]},
        "Precision@5": mean(bool(r) for r in ranks) / 5,
        "MRR@5": mean(1 / r if r else 0 for r in ranks),
        "nDCG@5": mean(1 / math.log2(1 + r) if r else 0 for r in ranks),
        "Document@1": mean(x["doc"] for x in test),
        "Page@1": mean(x["page"] for x in test),
        "P50 ms": statistics.median(times),
        "P95 ms": times[94],
    }


results = summary(test)
cases = []
for i, component in enumerate(
    "column beam slab wall footing girder lintel pier pile deck".split()
):
    a = 3500 + i * 100
    b = a + 500
    prefix = f"North {component} concrete strength "
    for group, left, right, label in [
        ("fixed", f"{a} psi", f"{b} psi", "Potential discrepancy"),
        ("limits", f"minimum {b} psi", f"maximum {a} psi", "Potential discrepancy"),
        ("range", f"{a} to {a + 50} psi", f"{b} psi", "Potential discrepancy"),
        ("minima", f"at least {a} psi", f"at least {b} psi", "Compatible requirements"),
        ("age", f"{a} psi at 7 days", f"{b} psi at 28 days", "Different scope"),
        ("units", f"{a} psi", f"{a / 1000} ksi", "Compatible requirements"),
        ("ambiguous", f"about {a} psi", f"{b} psi", "Ambiguous requirement"),
        ("missing", "pending", f"{b} psi", "Missing information"),
        ("revision", f"superseded {a} psi", f"{b} psi", "Superseded requirement"),
        ("revision current", f"{a} psi", f"{b} psi (Rev B)", "Potential discrepancy"),
        ("postfix", f"{b} psi or greater", f"{a} psi maximum", "Potential discrepancy"),
        ("location", f"{a} psi", f"{b} psi", "Different scope"),
    ]:
        l = prefix + left
        r = (
            prefix.replace("North", "South") if group == "location" else prefix
        ) + right
        out = compare_requirements(l, r)
        cases.append(
            dict(
                category=group,
                left=l,
                right=r,
                label=label,
                prediction=out["classification"],
                actual=label == "Potential discrepancy",
                flag=out["conflict"],
            )
        )
tp, fp, fn, tn = [
    sum((x["actual"], x["flag"]) == pair for x in cases)
    for pair in [(1, 1), (0, 1), (1, 0), (0, 0)]
]
results.update(
    TP=tp,
    FP=fp,
    FN=fn,
    TN=tn,
    precision=tp / (tp + fp),
    recall=tp / (tp + fn),
    F1=2 * tp / (2 * tp + fp + fn),
    accuracy=(tp + tn) / len(cases),
    FPR=fp / (fp + tn),
    FNR=fn / (fn + tp),
    escalated=mean(
        x["prediction"]
        in ("Missing information", "Ambiguous requirement", "Human review required")
        for x in cases
    ),
)
rfis = [
    draft_rfi([dict(file_name=f"{i}-{k}", excerpt=x[k]) for k in ("left", "right")])
    for i, x in enumerate([x for x in cases if x["actual"]][:25])
]
results["RFI templates complete"] = sum(
    bool(r["subject"] and r["question"] and len(r["evidence"]) == 2) for r in rfis
)
neg = [
    len(rank(rows, "Where is the Zylophon" + str(i) + " fluxcoupler?", 5)[0])
    for i in range(30)
]
results["Absent term empty searches"] = neg.count(0)
raw.write_text(
    json.dumps(
        dict(results=results, dev=dev, test=test, cases=cases, rfis=rfis, negative=neg),
        indent=2,
    )
)
(root / "backend/app/metrics.json").write_text(json.dumps(results, indent=2))
print(results)
