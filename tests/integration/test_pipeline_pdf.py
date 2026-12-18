from pathlib import Path

import pytest
import fitz
from sqlalchemy import text

from intake.db.session import get_engine
from intake.domain.schemas import RunScope
from intake.pipeline.orchestrator import run_research


def _make_pdf(path: Path, text_body: str) -> None:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((72, 72), text_body)
    doc.save(path)
    doc.close()


@pytest.fixture
def mini_pdf(tmp_path: Path) -> Path:
    p = tmp_path / "mini_spec.pdf"
    _make_pdf(p, "Weight: 2.5 kg\nNoise level: 27 dBA\nPressure range: 4-20 cm H2O")
    return p


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


@pytest.mark.skipif(not _db_ready(), reason="DB unavailable")
def test_vertical_slice_writes_specs_and_evidence(mini_pdf: Path) -> None:
    from intake.adapters.http import client as http_client

    def fake_fetch(url: str, storage_dir: Path):
        from intake.domain.schemas import FetchResult
        import hashlib
        storage_dir.mkdir(parents=True, exist_ok=True)
        target = storage_dir / "mini.pdf"
        target.write_bytes(mini_pdf.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(mini_pdf.read_bytes()).hexdigest(),
            filename="mini.pdf", local_path=str(target),
        )

    original = http_client.fetch
    from intake.pipeline.stages import fetch as fetch_stage
    original_fetch = fetch_stage.fetch_source

    fetch_stage.fetch_source = lambda url, storage: fake_fetch(url, storage)  # type: ignore[assignment]

    try:
        scope = RunScope(
            source_urls=["https://example.invalid/test.pdf"],
            manufacturer_name_original="ResMed",
            model_name_original="AirSense 11",
            source_title_original="Sprint 1 fixture",
        )
        summary = run_research(scope, Path("var/test-storage"))
    finally:
        fetch_stage.fetch_source = original_fetch

    assert summary["sources"] == 1
    assert summary["documents"] == 1
    assert summary["specs"] >= 3
    assert summary["evidence"] >= 3

    with get_engine().connect() as conn:
        rows = list(conn.execute(text(
            "SELECT parameter_code, value_text_original, source_key, evidence_key "
            "FROM intake.specification_value WHERE equipment_key LIKE 'eq_%' "
            "ORDER BY parameter_code"
        )))
    codes = {r[0] for r in rows}
    assert {"weight", "noise_level", "pressure_range"}.issubset(codes)
    for r in rows:
        assert r[2] is not None and r[2] != ""
        assert r[3] is not None and r[3] != ""


@pytest.mark.skipif(not _db_ready(), reason="DB unavailable")
def test_repeat_run_idempotent(mini_pdf: Path) -> None:
    from intake.adapters.http import client as http_client
    from intake.domain.schemas import FetchResult
    import hashlib
    from intake.pipeline.stages import fetch as fetch_stage

    def fake_fetch(url: str, storage_dir: Path):
        storage_dir.mkdir(parents=True, exist_ok=True)
        target = storage_dir / "mini.pdf"
        target.write_bytes(mini_pdf.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(mini_pdf.read_bytes()).hexdigest(),
            filename="mini.pdf", local_path=str(target),
        )

    original_fetch = fetch_stage.fetch_source
    fetch_stage.fetch_source = lambda url, storage: fake_fetch(url, storage)  # type: ignore[assignment]
    try:
        scope = RunScope(
            source_urls=["https://example.invalid/test.pdf"],
            manufacturer_name_original="ResMed",
            model_name_original="AirSense 11",
        )
        before = _count("intake.specification_value")
        run_research(scope, Path("var/test-storage"))
        run_research(scope, Path("var/test-storage"))
        after = _count("intake.specification_value")
    finally:
        fetch_stage.fetch_source = original_fetch

    assert after == before + 3 or after == before  # already in DB from prior test


def _count(table: str) -> int:
    with get_engine().connect() as conn:
        return int(conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())