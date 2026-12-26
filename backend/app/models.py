from typing import Literal
from pydantic import BaseModel, Field

class Evidence(BaseModel):
    document_id: str
    file_name: str
    revision: str
    page_or_section: str
    section: str
    excerpt: str
    score: float = 0

class Conflict(BaseModel):
    id: str
    category: str
    status: Literal["open", "in_review", "resolved"]
    title: str
    affected_scope: str
    explanation: str
    uncertainty: str
    suggested_clarification: str
    evidence: list[Evidence]
    linked_rfi: str | None = None

class RFI(BaseModel):
    id: str
    number: str
    subject: str
    status: Literal["draft", "in_review", "approved", "rejected", "changes_requested"]
    description: str
    clarification_requested: str
    specification_section: str
    evidence: list[Evidence]
    schedule_implication: str = "Not stated in source documents"
    cost_implication: str = "Not stated in source documents"
    version: int = 1

class Trace(BaseModel):
    workflow_id: str
    component: str
    input_summary: str
    output_summary: str
    duration_ms: int
    validation: Literal["passed", "warning", "failed"]

class RFIUpdate(BaseModel):
    status: Literal["in_review", "approved", "rejected", "changes_requested"]

