from pydantic import BaseModel, Field


class RunScope(BaseModel):
    source_urls: list[str] = Field(min_length=1)
    manufacturer_name_original: str
    model_name_original: str
    source_title_original: str = ""


class FetchResult(BaseModel):
    url: str
    status: int
    content_type: str
    content_sha256: str
    filename: str
    local_path: str


class DocumentPage(BaseModel):
    page_number: int
    text: str


class DocumentText(BaseModel):
    document_key: str
    sha256: str
    pages: list[DocumentPage]


class EvidenceCandidate(BaseModel):
    field_or_claim: str
    claimed_value: str
    quote_original: str
    page_number: int


class SpecCandidate(BaseModel):
    parameter_code: str
    parameter_name_original: str
    value_text_original: str
    value_numeric: float | None = None
    value_unit_code: str | None = None
    quote_original: str
    page_number: int