import hashlib

from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.engine import Engine

from intake.db import tables as T
from intake.domain import keys
from intake.domain.enums import ConfidenceStatus, ResearchStatus, VerificationStatus


def upsert_source(engine: Engine, *, url: str, source_type: str, title: str,
                  content_sha256: str, filename: str) -> str:
    sk = keys.source_key(url)
    url_hash = hashlib.sha256(url.encode("utf-8")).hexdigest()
    with engine.begin() as conn:
        stmt = pg_insert(T.source_table).values(
            source_key=sk,
            source_type=source_type,
            source_title_original=title,
            source_url=url,
            local_filename=filename,
            file_sha256=content_sha256,
            url_hash=url_hash,
        ).on_conflict_do_nothing(index_elements=["source_key"])
        conn.execute(stmt)
    return sk


def upsert_snapshot(engine: Engine, *, source_key: str, url: str, status: int,
                    content_sha256: str, content_type: str, local_path: str) -> str:
    snap = keys.source_snapshot_key(source_key, content_sha256)
    with engine.begin() as conn:
        stmt = pg_insert(T.source_snapshot_table).values(
            snapshot_key=snap,
            source_key=source_key,
            url=url,
            http_status=status,
            content_hash=content_sha256,
            content_type=content_type,
            local_path=local_path,
        ).on_conflict_do_nothing(index_elements=["snapshot_key"])
        conn.execute(stmt)
    return snap


def upsert_document(engine: Engine, *, document_key: str, source_key: str, sha256: str,
                    filename: str, mime: str, local_path: str) -> str:
    import sqlalchemy as sa
    with engine.begin() as conn:
        existing = conn.execute(
            sa.select(T.document_table.c.document_key).where(T.document_table.c.sha256 == sha256)
        ).scalar_one_or_none()
        if existing is not None:
            return existing
        stmt = pg_insert(T.document_table).values(
            document_key=document_key,
            source_key=source_key,
            sha256=sha256,
            filename=filename,
            mime=mime,
            local_path=local_path,
            processing_status="extracted",
        ).on_conflict_do_nothing(index_elements=["document_key"])
        conn.execute(stmt)
    return document_key


def upsert_document_page(engine: Engine, *, document_key: str, page_number: int, text: str) -> str:
    pk = keys.document_page_key(document_key, page_number)
    with engine.begin() as conn:
        stmt = pg_insert(T.document_page_table).values(
            page_key=pk,
            document_key=document_key,
            page_number=page_number,
            text=text,
        ).on_conflict_do_nothing(index_elements=["page_key"])
        conn.execute(stmt)
    return pk


def upsert_equipment(engine: Engine, *, manufacturer_name: str, model_name: str,
                     source_key: str) -> str:
    mfr_key = keys.manufacturer_key(manufacturer_name)
    fam_key = keys.family_key(mfr_key, model_name)
    eq_key = keys.equipment_key(mfr_key, model_name)
    with engine.begin() as conn:
        stmt = pg_insert(T.equipment_model_table).values(
            equipment_key=eq_key,
            manufacturer_key=mfr_key,
            family_key=fam_key,
            manufacturer_name_original=manufacturer_name,
            family_name_original=model_name,
            model_name_original=model_name,
            research_status=ResearchStatus.NEW.value,
            confidence_status=ConfidenceStatus.UNKNOWN.value,
            primary_source_key=source_key,
        ).on_conflict_do_nothing(index_elements=["equipment_key"])
        conn.execute(stmt)
    return eq_key


def upsert_evidence(engine: Engine, *, entity_type: str, entity_key: str,
                    field_or_claim: str, claimed_value: str, quote_original: str,
                    source_key: str, page_number: int) -> str:
    ek = keys.evidence_key(source_key, page_number, field_or_claim, quote_original)
    with engine.begin() as conn:
        stmt = pg_insert(T.evidence_table).values(
            evidence_key=ek,
            entity_type=entity_type,
            entity_key=entity_key,
            field_or_claim=field_or_claim,
            claimed_value=claimed_value,
            quote_original=quote_original,
            source_key=source_key,
            page_number=str(page_number),
            verification_status=VerificationStatus.UNKNOWN.value,
        ).on_conflict_do_nothing(index_elements=["evidence_key"])
        conn.execute(stmt)
    return ek


def upsert_specification(engine: Engine, *, equipment_key: str, parameter_code: str,
                         parameter_name_original: str, value_text_original: str,
                         source_key: str, evidence_key: str, document_page: int) -> str:
    spk = keys.specification_key(equipment_key, parameter_code)
    with engine.begin() as conn:
        stmt = pg_insert(T.specification_value_table).values(
            specification_key=spk,
            equipment_key=equipment_key,
            parameter_code=parameter_code,
            parameter_name_original=parameter_name_original,
            value_text_original=value_text_original,
            source_key=source_key,
            evidence_key=evidence_key,
            document_page=str(document_page),
            verification_status=VerificationStatus.UNKNOWN.value,
        ).on_conflict_do_nothing(index_elements=["specification_key"])
        conn.execute(stmt)
    return spk

def upsert_document_chunk(engine: Engine, *, document_key: str, page_from: int,
                          page_to: int, text_original: str,
                          section_heading: str | None = None) -> str:
    import hashlib
    checksum = hashlib.sha256((text_original or "").encode("utf-8")).hexdigest()[:16]
    ck = keys.document_chunk_key(document_key, page_from, page_to, checksum)
    with engine.begin() as conn:
        stmt = pg_insert(T.document_chunk_table).values(
            chunk_key=ck,
            document_key=document_key,
            page_from=page_from,
            page_to=page_to,
            section_heading=section_heading,
            chunk_type="page",
            text_original=text_original,
            checksum=checksum,
        ).on_conflict_do_nothing(index_elements=["chunk_key"])
        conn.execute(stmt)
    return ck