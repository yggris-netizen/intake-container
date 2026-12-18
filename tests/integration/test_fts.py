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


def test_fts_search_finds_chunk(tmp_path: Path, monkeypatch) -> None:
    from intake.pipeline.stages import fetch as fetch_stage

    pdf = tmp_path / "fts.pdf"
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), "Weight: 2.5 kg\nNoise level: 27 dBA")
    doc.save(pdf)
    doc.close()

    def fake_fetch(url: str, storage_dir: Path) -> FetchResult:
        storage_dir.mkdir(parents=True, exist_ok=True)
        target = storage_dir / "fts.pdf"
        target.write_bytes(pdf.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
            filename="fts.pdf", local_path=str(target),
        )

    monkeypatch.setattr(fetch_stage, "fetch_source", fake_fetch)

    batch = f"t-fts-{uuid.uuid4().hex}"
    scope = RunScope(
        source_urls=["https://example.invalid/fts.pdf"],
        manufacturer_name_original="ResMed",
        model_name_original="AirSense 11",
    )
    run_research(scope, tmp_path / "storage", batch_label=batch)

    engine = get_engine()
    with engine.connect() as conn:
        rows = conn.execute(text(
            "SELECT chunk_key, page_from, page_to FROM intake.document_chunk "
            "WHERE search_tsv @@ plainto_tsquery('simple', 'Weight') LIMIT 5"
        )).all()
    assert len(rows) >= 1
    assert rows[0][1] == 1 and rows[0][2] == 1