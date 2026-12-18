import hashlib
import uuid
from pathlib import Path

import fitz
import pytest
from sqlalchemy import text

from intake.db.session import get_engine
from intake.domain.schemas import FetchResult, RunScope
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


def _fake_fetch(pdf: Path):
    def _f(url: str, storage_dir: Path) -> FetchResult:
        storage_dir.mkdir(parents=True, exist_ok=True)
        target = storage_dir / "mini.pdf"
        target.write_bytes(pdf.read_bytes())
        return FetchResult(
            url=url, status=200, content_type="application/pdf",
            content_sha256=hashlib.sha256(pdf.read_bytes()).hexdigest(),
            filename="mini.pdf", local_path=str(target),
        )
    return _f


def _scope() -> RunScope:
    return RunScope(
        source_urls=["https://example.invalid/test.pdf"],
        manufacturer_name_original="ResMed",
        model_name_original="AirSense 11",
        source_title_original="Sprint 1 fixture",
    )


@pytest.mark.skipif(not _db_ready(), reason="DB unavailable")
def test_vertical_slice_writes_specs_and_evidence(mini_pdf: Path, monkeypatch) -> None:
    from intake.pipeline.stages import fetch as fetch_stage

    monkeypatch.setattr(fetch_stage, "fetch_source", _fake_fetch(mini_pdf))
    batch = f"t-slice-{uuid.uuid4().hex}"
    summary = run_research(_scope(), Path("var/test-storage"), batch_label=batch)

    assert summary["paused"] is False
    assert summary["sources"] == 1
    assert summary["documents"] == 1
    assert summary["specs"] >= 3
    assert summary["evidence"] >= 3

    with get_engine().connect() as conn:
        rows = list(conn.execute(text(
            "SELECT parameter_code, source_key, evidence_key "
            "FROM intake.specification_value "
            "WHERE equipment_key LIKE 'eq_%' ORDER BY parameter_code"
        )))
    codes = {r[0] for r in rows}
    assert {"weight", "noise_level", "pressure_range"}.issubset(codes)
    for r in rows:
        assert r[1] and r[2]


def _count(table: str) -> int:
    with get_engine().connect() as conn:
        return int(conn.execute(text(f"SELECT count(*) FROM {table}")).scalar_one())


@pytest.mark.skipif(not _db_ready(), reason="DB unavailable")
def test_repeat_run_idempotent(mini_pdf: Path, monkeypatch) -> None:
    from intake.pipeline.stages import fetch as fetch_stage

    monkeypatch.setattr(fetch_stage, "fetch_source", _fake_fetch(mini_pdf))
    batch = f"t-idem-{uuid.uuid4().hex}"
    scope = _scope()

    run_research(scope, Path("var/test-storage"), batch_label=batch)
    mid = _count("intake.specification_value")
    s2 = run_research(scope, Path("var/test-storage"), batch_label=batch)
    after = _count("intake.specification_value")

    assert after == mid
    assert s2["sources"] == 0