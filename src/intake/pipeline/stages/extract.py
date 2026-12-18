import fitz

from intake.domain.schemas import DocumentPage, DocumentText


def extract_pdf(path: str, document_key: str, sha256: str) -> DocumentText:
    doc = fitz.open(path)
    pages = [
        DocumentPage(page_number=i, text=page.get_text("text") or "")
        for i, page in enumerate(doc, start=1)
    ]
    doc.close()
    return DocumentText(document_key=document_key, sha256=sha256, pages=pages)