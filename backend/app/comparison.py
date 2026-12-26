"""Bounded comparisons. Absence of scope is never evidence of agreement."""

import re
from pydantic import BaseModel


class Requirement(BaseModel):
    project: str = ""
    discipline: str = ""
    component: str = ""
    location: str = ""
    material: str = ""
    attribute: str = ""
    unit: str = ""
    comparator: str = "fixed"
    low: float | None = None
    high: float | None = None
    condition: str = ""
    age: str = ""
    date: str = ""
    revision: str = ""
    status: str = "unknown"
    source: str
    locator: str = ""


units = {
    "psi": ("psi", 1),
    "mpa": ("psi", 145.0377),
    "ksi": ("psi", 1000),
    "mm": ("mm", 1),
    "cm": ("mm", 10),
    "inches": ("mm", 25.4),
    "inch": ("mm", 25.4),
    "in": ("mm", 25.4),
    "feet": ("mm", 304.8),
    "ft": ("mm", 304.8),
    "m": ("mm", 1000),
    "days": ("days", 1),
    "day": ("days", 1),
    "hours": ("days", 1 / 24),
    "months": ("months", 1),
    "years": ("months", 12),
    "year": ("months", 12),
    "%": ("%", 1),
}


def extract(text, **meta):
    t = text.lower().replace(",", "")

    def find(pattern):
        m = re.search(pattern, t)
        return m[0] if m else ""

    age = find(r"\b\d+[- ]days?\b") if re.search("psi|mpa|ksi", t) else ""
    r = Requirement(source=text, age=age.replace("-", " "), **meta)
    r.component = r.component or find(
        r"\b(?:column|beam|slab|wall|deck|footing|roof|pipe|door|window|pump|panel|duct|tile|foundation|pavement|anchor|bolt|floor|valve|girder|pile|joist|curb|conduit|membrane|tank|stair|railing|partition|lintel|truss|pier)s?\b"
    ).rstrip("s")
    r.location = r.location or find(
        r"\b(?:north|south|east|west|parking structure|tower \w+|level \w+|zone \w+|building \w+|grid \w+)\b"
    )
    r.material = r.material or find(
        r"\b(?:concrete|steel|timber|wood|glass|copper|pvc|aluminum|masonry)\b"
    )
    r.attribute = r.attribute or find(
        r"\b(?:thickness|width|depth|height|warranty|diameter|length|spacing|cover|delivery|tensile|compressive|pressure|strength|curing|density|clearance)\b"
    )
    r.condition = r.condition or find(
        r"\b(?:if |when |unless |where )[^.;]+|\b(?:exterior|interior|wet|dry|temporary|permanent)\b"
    )
    if find(r"\bsuperseded\b|\bwithdrawn\b"):
        r.status = "superseded"
    elif find(
        r"\b(?:approx\w*|about|alternat\w*|option\w*|or|typical|nominal|either)\b|\[|~|±"
    ):
        r.status = "ambiguous"
    v = re.findall(
        r"(\d+(?:\.\d+)?)\s*(?:(?:to|[-–])\s*(\d+(?:\.\d+)?)\s*)?("
        + "|".join(units)
        + r")(?!\w)",
        t.replace(age, "") if age else t,
    )
    if len(v) != 1:
        if v:
            r.status = "ambiguous"
        return r
    a, b, u = v[0]
    r.unit, k = units[u]
    r.low = float(a) * k
    r.high = float(b or a) * k
    if b:
        r.comparator = "range"
    elif find(r"\b(?:min(?:imum)?|at least|no less than|not less than)\b|>=|≥"):
        r.comparator = "minimum"
        r.high = None
    elif find(
        r"\b(?:max(?:imum)?|at most|no more than|not more than|not exceed)\b|<=|≤"
    ):
        r.comparator = "maximum"
        r.low = None
    elif find("less than|greater than|more than|below|above|[<>]"):
        r.status = "ambiguous"
    return r


def compare_requirements(left, right, lmeta=None, rmeta=None):
    a, b = extract(left, **(lmeta or {})), extract(right, **(rmeta or {}))
    mismatch = [
        k
        for k in [
            "project",
            "discipline",
            "component",
            "location",
            "material",
            "attribute",
            "condition",
            "age",
        ]
        if getattr(a, k) != getattr(b, k)
    ]
    if "superseded" in (a.status, b.status):
        label = "Superseded requirement"
    elif any(getattr(a, k) and getattr(b, k) for k in mismatch):
        label = "Different scope"
    elif "ambiguous" in (a.status, b.status):
        label = "Ambiguous requirement"
    elif not a.unit or not b.unit or not a.component:
        label = "Missing information"
    elif mismatch or a.unit != b.unit:
        label = "Human review required"
    else:
        lo = max(x.low if x.low is not None else -float("inf") for x in [a, b])
        hi = min(x.high if x.high is not None else float("inf") for x in [a, b])
        label = (
            "Potential discrepancy"
            if lo > hi + abs(hi) * 0.0001
            else "Compatible requirements"
        )
    return dict(
        classification=label,
        conflict=label == "Potential discrepancy",
        same_scope=not mismatch,
        scope_differences=mismatch,
        requirements=[a.model_dump(), b.model_dump()],
        uncertainty="Human review required. Verify scope, conditions and document authority before acting.",
    )
