"""Bounded, opt-in inference for evidence-linked RFIs."""

import hashlib, json, math, os, subprocess, sys, time, uuid
from collections import Counter, deque
from pathlib import Path
from threading import Lock
from typing import Literal
from pydantic import BaseModel, ConfigDict, Field
from .inference import network
from .comparison import Requirement

MODEL = "SmolLM2-135M-Instruct Q4_K_M"


class Strict(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_min_length=1)


class Choice(Strict):
    question: str = Field(max_length=180)


class Citation(Strict):
    document_id: str
    revision: str
    page_or_section: str
    quote: str
    requirement: Requirement
    scope: str


class Finding(Strict):
    finding_id: str
    citations: list[Citation] = Field(min_length=2, max_length=2)
    explanation: str
    classification: str
    missing_information: list[str]
    clarification: str
    human_review: Literal[True]


def options(pair):
    a, b = pair["requirements"]
    if (
        not a["component"]
        or a["component"] != b["component"]
        or not a["unit"]
        or a["unit"] != b["unit"]
        or pair["classification"]
        not in {
            "Compatible requirements",
            "Potential discrepancy",
            "Human review required",
        }
        or any(
            not x.get(k)
            for x in pair["evidence"]
            for k in ["document_id", "revision", "page_or_section", "excerpt"]
        )
    ):
        return []
    topics = {
        "mm": ["dimension and tolerance", "measurement reference point"],
        "psi": ["strength and test age", "test method and acceptance criteria"],
        "days": ["duration and start date", "time allowance"],
        "months": ["duration and effective date", "coverage period"],
    }.get(a["unit"], ["acceptance criteria", "measurement method"])
    return [
        f"{verb} the {topic} for the {a['component']} and identify the applicable revision?"
        for topic in topics
        for verb in ["Could you confirm", "Can you clarify"]
    ]


def grounded(pair, question):
    if question not in options(pair):
        raise ValueError("unsupported question")
    refs = [
        Citation(
            document_id=e["document_id"],
            revision=e["revision"],
            page_or_section=e["page_or_section"],
            quote=e["excerpt"],
            requirement=r,
            scope=" ".join(filter(None, [r["location"], r["component"]])),
        )
        for e, r in zip(pair["evidence"], pair["requirements"], strict=True)
    ]
    if any(
        x.quote != x.requirement.source
        or x.revision != x.requirement.revision
        or x.page_or_section != x.requirement.locator
        for x in refs
    ):
        raise ValueError("citation mismatch")
    return Finding(
        finding_id=hashlib.sha256(
            json.dumps(pair["evidence"], sort_keys=True).encode()
        ).hexdigest()[:20],
        citations=refs,
        classification=pair["classification"],
        explanation=pair["uncertainty"],
        missing_information=pair["scope_differences"] + ["document authority"],
        clarification=question,
        human_review=True,
    )


def verify(pair, stored):
    finding = Finding.model_validate(stored)
    if grounded(pair, finding.clarification) != finding:
        raise ValueError("evidence changed")


def ready():
    return (
        os.getenv("SITECLAUSE_DRAFTING", "1") == "1"
        and Path(os.getenv("SITECLAUSE_MODEL", "")).is_file()
    )


def run(payload, cancel):
    with subprocess.Popen(
        [
            sys.executable,
            str(Path(__file__).with_name("worker.py")),
            os.environ["SITECLAUSE_MODEL"],
        ],
        stdin=subprocess.PIPE,
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        env={
            k: v
            for k, v in os.environ.items()
            if k in {"HOME", "PATH", "TMPDIR", "LANG"}
        }
        | {"OPENBLAS_NUM_THREADS": "1", "OMP_NUM_THREADS": "1"},
    ) as process:
        deadline = time.monotonic() + 35
        data = json.dumps(payload).encode()
        try:
            while time.monotonic() < deadline:
                try:
                    raw, _ = process.communicate(data, timeout=0.4)
                    if process.returncode:
                        raise OSError("worker failed")
                    return json.loads(raw)
                except subprocess.TimeoutExpired:
                    data = None
                    if cancel():
                        raise InterruptedError()
            raise TimeoutError()
        finally:
            if process.poll() is None:
                process.kill()
                process.wait()


class Engine:
    def __init__(self):
        self.lock = Lock()
        self.active = False
        self.recent = deque()
        self.cache = {}
        self.failed = 0
        self.until = 0
        self.count = Counter()
        self.times = {
            k: deque(maxlen=256) for k in ("retrieval_ms", "generation_ms", "total_ms")
        }

    def metrics(self):
        with self.lock:
            n = max(self.count["requests"], 1)
            return dict(
                adapter_retries=network["retries"],
                counts=dict(self.count),
                rates={
                    k: self.count[k] / n for k in ("cached", "fallback", "abstained")
                },
                latency={
                    k: {
                        f"p{p}": sorted(v)[math.ceil(p * len(v) / 100) - 1]
                        for p in (50, 90, 95, 99)
                    }
                    for k, v in self.times.items()
                    if v
                },
                window=256,
                model=MODEL,
            )

    def draft(self, pair, tenant, start, cancel=lambda: False):
        now = time.monotonic()
        trace = dict(
            request_id=uuid.uuid4().hex,
            mode="fallback",
            reason="unavailable",
            retrieval_ms=round((now - start) * 1000, 2),
        )
        acquired = False
        try:
            allowed = options(pair)
            if not allowed:
                trace.update(
                    mode="abstained", reason="insufficient comparable evidence"
                )
                return None, trace
            if not ready():
                return None, trace
            key = hashlib.sha256(
                json.dumps([tenant, pair], sort_keys=True).encode()
            ).digest()
            with self.lock:
                self.cache = {k: v for k, v in self.cache.items() if v[0] > now}
                if key in self.cache:
                    trace.update(
                        mode="cached", model=MODEL, reason="reused validated question"
                    )
                    return grounded(pair, self.cache[key][1]), trace
                while self.recent and now - self.recent[0][0] >= 60:
                    self.recent.popleft()
                if (
                    self.active
                    or now < self.until
                    or len(self.recent) >= 8
                    or sum(u == tenant[0] for _, u in self.recent) >= 3
                ):
                    trace["reason"] = "busy or limited"
                    return None, trace
                self.active = acquired = True
                self.recent.append((now, tenant[0]))
            payload = dict(
                context=dict(
                    quotes=[e["excerpt"][:280] for e in pair["evidence"]],
                    classification=pair["classification"],
                    check=pair["scope_differences"],
                ),
                options=allowed,
            )
            reply = run(payload, cancel)
            usage = reply["usage"]
            trace.update(
                input_tokens=int(usage["prompt_tokens"]),
                output_tokens=int(usage["completion_tokens"]),
            )
            q = Choice.model_validate_json(reply["raw"]).question
            finding = grounded(pair, q)
            with self.lock:
                self.failed = 0
                self.cache[key] = (time.monotonic() + 300, q)
            trace.update(
                mode="live", reason="grammar-constrained question", model=MODEL
            )
            return finding, trace
        except InterruptedError:
            trace.update(mode="cancelled", reason="disconnected")
            raise
        except (OSError, ValueError, KeyError, TypeError) as err:
            reason = (
                "timeout"
                if isinstance(err, TimeoutError)
                else "provider_error"
                if isinstance(err, OSError)
                else "citation_error"
                if type(err) is ValueError
                else "schema_error"
            )
            trace["reason"] = reason
            with self.lock:
                self.failed += 1
                if self.failed >= 3:
                    self.until = time.monotonic() + 60
            return None, trace
        finally:
            end = time.monotonic()
            trace["total_ms"] = round((end - start) * 1000, 2)
            with self.lock:
                if acquired:
                    self.active = False
                    trace["generation_ms"] = round((end - now) * 1000, 2)
                    self.count["attempts"] += 1
                    if trace["mode"] != "live":
                        self.count["failed"] += 1
                self.count["requests"] += 1
                self.count[trace["mode"]] += 1
                if trace["mode"] == "fallback":
                    self.count[trace["reason"]] += 1
                for k in ("input_tokens", "output_tokens"):
                    self.count[k] += trace.get(k, 0)
                for k, v in self.times.items():
                    if k in trace:
                        v.append(trace[k])


engine = Engine()
