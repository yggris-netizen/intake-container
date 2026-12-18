import hashlib
import uuid
from pathlib import Path

import fitz
import pytest
from sqlalchemy import text

from intake.db.session import get_engine
from intake.domain.schemas import FetchResult, RunScope
from intake.pipeline.orchestrator import run_research


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_ready(), reason="DB unavailable")


def _make_pdf(path: Path, body: str) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), body)
    doc.save(path)
    doc.close()


def test_two_sources_one_spec_two_evidence(tmp_path: Path, monkeypatch) -> None:
    from intake.pipeline.stages import fetch as fetch_stage

    pdf_a = tmp_path / "a.pdf"
    pdf_b = tmp_path / "b.pdf"
    _make_pdf(pdf_a, "Weight: 2.5 kg")
    _make_pdf(pdf_b, "Weight: 2.5 kg")

    def fake_fetch(url: str, storage_dir: Path) -> FetchResult:
        storage_dir.mkdir(parents=True, exist_ok=True)
        src = pdf_a if "source-a" in url else pdf_b
        target = storage_dir / src.name
        target.write_bytes(src.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(src.read_bytes()).hexdigest(),
            filename=src.name, local_path=str(target),
        )

    monkeypatch.setattr(fetch_stage, "fetch_source", fake_fetch)

    batch = f"t-dedup-{uuid.uuid4().hex}"
    scope = RunScope(
        source_urls=[
            "https://example.invalid/source-a.pdf",
            "https://example.invalid/source-b.pdf",
        ],
        manufacturer_name_original="ResMed",
        model_name_original="AirSense 11",
    )
    summary = run_research(scope, tmp_path / "storage", batch_label=batch)
    assert summary["paused"] is False
    assert summary["sources"] == 2
    assert summary["documents"] == 2

    engine = get_engine()
    with engine.connect() as conn:
        spec_count = conn.execute(text(
            "SELECT count(*) FROM intake.specification_value "
            "WHERE parameter_code='weight' AND equipment_key IN "
            "(SELECT equipment_key FROM intake.equipment_model "
            " WHERE model_name_original='AirSense 11')"
        )).scalar_one()
        ev_count = conn.execute(text(
            "SELECT count(DISTINCT source_key) FROM intake.evidence "
            "WHERE field_or_claim='weight'"
        )).scalar_one()
    assert spec_count == 1
    assert ev_count >= 2