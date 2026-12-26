from pydantic import BaseModel


class Evidence(BaseModel):
    document_id: str
    file_name: str
    revision: str
    page_or_section: str
    section: str
    excerpt: str
    score: float = 0
