import hashlib
import uuid
from pathlib import Path

import fitz
import httpx
import pytest
from sqlalchemy import text

from intake.db.session import get_engine
from intake.domain.schemas import FetchResult, RunScope
from intake.pipeline import runs
from intake.pipeline.orchestrator import run_research


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_ready(), reason="DB unavailable")


def _make_pdf(path: Path) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Weight: 2.5 kg\nNoise level: 27 dBA")
    doc.save(path)
    doc.close()


def test_pause_on_429_and_resume(tmp_path: Path, monkeypatch) -> None:
    from intake.pipeline.stages import fetch as fetch_stage

    pdf = tmp_path / "r.pdf"
    _make_pdf(pdf)
    state = {"fail": True}

    def fake_fetch(url: str, storage_dir: Path) -> FetchResult:
        if state["fail"]:
            state["fail"] = False
            req = httpx.Request("GET", url)
            resp = httpx.Response(429, request=req)
            raise httpx.HTTPStatusError("429", request=req, response=resp)
        storage_dir.mkdir(parents=True, exist_ok=True)
        target = storage_dir / "r.pdf"
        target.write_bytes(pdf.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
            filename="r.pdf", local_path=str(target),
        )

    monkeypatch.setattr(fetch_stage, "fetch_source", fake_fetch)

    batch = f"t-resume-{uuid.uuid4().hex}"
    scope = RunScope(
        source_urls=["https://example.invalid/resume.pdf"],
        manufacturer_name_original="ResMed",
        model_name_original="AirSense 11",
    )
    s1 = run_research(scope, tmp_path / "storage", batch_label=batch)
    assert s1["paused"] is True
    rk = s1["run_key"]
    run = runs.get_run(get_engine(), rk)
    assert run is not None and run["status"] == "paused"
    jobs = runs.list_jobs(get_engine(), rk)
    assert len(jobs) == 1 and jobs[0]["status"] == "paused"
    assert jobs[0]["attempts"] == 1

    s2 = run_research(scope, tmp_path / "storage",
                      batch_label=batch, resume_run_key=rk)
    assert s2["paused"] is False
    assert s2["sources"] == 1
    assert s2["specs"] >= 2
    run2 = runs.get_run(get_engine(), rk)
    assert run2 is not None and run2["status"] == "completed"
    jobs2 = runs.list_jobs(get_engine(), rk)
    assert jobs2[0]["status"] == "completed"

    s3 = run_research(scope, tmp_path / "storage",
                      batch_label=batch, resume_run_key=rk)
    assert s3["sources"] == 0
    assert s3["paused"] is False