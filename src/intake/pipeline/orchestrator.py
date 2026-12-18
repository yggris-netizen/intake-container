from pathlib import Path

from intake.db.session import get_engine
from intake.domain import keys
from intake.domain.schemas import RunScope
from intake.pipeline.stages import extract, evidence, fetch, upsert
from intake.review import queue as review_queue


def run_research(scope: RunScope, storage_dir: Path) -> dict[str, int]:
    engine = get_engine()
    summary = {"sources": 0, "documents": 0, "specs": 0, "evidence": 0}
    for url in scope.source_urls:
        fr = fetch.fetch_source(url, storage_dir)
        summary["sources"] += 1

        sk = upsert.upsert_source(
            engine, url=url, source_type="manufacturer_document",
            title=scope.source_title_original or url,
            content_sha256=fr.content_sha256, filename=fr.filename,
        )
        upsert.upsert_snapshot(
            engine, source_key=sk, url=url, status=fr.status,
            content_sha256=fr.content_sha256, content_type=fr.content_type,
            local_path=fr.local_path,
        )
        eq_key = upsert.upsert_equipment(
            engine, manufacturer_name=scope.manufacturer_name_original,
            model_name=scope.model_name_original, source_key=sk,
        )

        if fr.content_type != "application/pdf":
            continue

        doc_key = keys.document_key(sk, fr.content_sha256)
        upsert.upsert_document(
            engine, document_key=doc_key, source_key=sk, sha256=fr.content_sha256,
            filename=fr.filename, mime=fr.content_type, local_path=fr.local_path,
        )
        dt = extract.extract_pdf(fr.local_path, doc_key, fr.content_sha256)
        summary["documents"] += 1
        for page in dt.pages:
            upsert.upsert_document_page(
                engine, document_key=doc_key, page_number=page.page_number, text=page.text,
            )

        for sc in evidence.extract_specs(dt.pages):
            ev_key = upsert.upsert_evidence(
                engine, entity_type="equipment_model", entity_key=eq_key,
                field_or_claim=sc.parameter_code, claimed_value=sc.value_text_original,
                quote_original=sc.quote_original, source_key=sk,
                page_number=sc.page_number,
            )
            summary["evidence"] += 1
            upsert.upsert_specification(
                engine, equipment_key=eq_key, parameter_code=sc.parameter_code,
                parameter_name_original=sc.parameter_name_original,
                value_text_original=sc.value_text_original,
                source_key=sk, evidence_key=ev_key, document_page=sc.page_number,
            )
            summary["specs"] += 1
    review_queue.scan_missing_evidence(engine)
    return summary