from pathlib import Path

from intake.config import get_settings
from intake.db.session import get_engine
from intake.domain import keys
from intake.domain.schemas import RunScope
from intake.pipeline import runs
from intake.pipeline.stages import extract, evidence, fetch, upsert
from intake.review import queue as review_queue


def _retryable(exc: BaseException) -> bool:
    import httpx

    from intake.adapters.llm.base import LLMError
    from intake.adapters.llm.budget import BudgetExceeded

    if isinstance(exc, BudgetExceeded):
        return True
    if isinstance(exc, LLMError):
        return exc.retryable
    if isinstance(exc, httpx.HTTPStatusError):
        code = exc.response.status_code
        return code == 429 or code >= 500
    if isinstance(exc, httpx.HTTPError):
        return True
    return False


def _process_url(engine, url: str, scope: RunScope, storage_dir: Path,
                 summary: dict) -> None:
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
        return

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
        upsert.upsert_document_chunk(
            engine, document_key=doc_key, page_from=page.page_number,
            page_to=page.page_number, text_original=page.text,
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


def run_research(scope: RunScope, storage_dir: Path, *,
                 batch_label: str = "adhoc",
                 resume_run_key: str | None = None,
                 token_budget: int | None = None,
                 translation_enabled: bool | None = None) -> dict:
    engine = get_engine()
    settings = get_settings()
    object_types = settings.object_types_list
    te = settings.translation_enabled if translation_enabled is None else translation_enabled

    if resume_run_key:
        run_key = resume_run_key
    else:
        run_key = runs.compute_run_key(scope.model_dump(), batch_label)
        runs.ensure_run(
            engine, run_key=run_key, batch_label=batch_label,
            scope=scope.model_dump(), object_types=object_types,
            translation_enabled=te, token_budget=token_budget,
        )

    for url in scope.source_urls:
        runs.ensure_job(engine, run_key=run_key, stage="pipeline",
                        object_type="devices", payload=url)

    runs.set_run_status(engine, run_key, "in_progress")
    summary = {"run_key": run_key, "sources": 0, "documents": 0,
               "specs": 0, "evidence": 0, "paused": False, "failed": 0}

    for job in runs.pending_jobs(engine, run_key):
        if int(job["attempts"]) >= int(job["max_attempts"]):
            runs.set_job_status(engine, job["job_key"], "failed",
                                error="max attempts reached")
            continue
        url = (job.get("payload") or {}).get("url")
        if not url:
            runs.set_job_status(engine, job["job_key"], "failed",
                                error="missing url in payload", inc_attempts=True)
            continue
        runs.set_job_status(engine, job["job_key"], "in_progress", inc_attempts=True)
        try:
            _process_url(engine, url, scope, storage_dir, summary)
        except Exception as exc:
            if _retryable(exc):
                runs.set_job_status(engine, job["job_key"], "paused", error=str(exc))
                runs.set_run_status(engine, run_key, "paused")
                summary["paused"] = True
                break
            runs.set_job_status(engine, job["job_key"], "failed", error=str(exc))
            summary["failed"] += 1
            continue
        runs.set_job_status(engine, job["job_key"], "completed")

    if not summary["paused"]:
        all_failed = (summary["failed"] > 0
                      and summary["sources"] == 0 and summary["documents"] == 0)
        runs.set_run_status(engine, run_key, "failed" if all_failed else "completed")

    review_queue.scan_missing_evidence(engine)
    return summary