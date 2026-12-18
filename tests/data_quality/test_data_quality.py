from pathlib import Path

import pytest
from sqlalchemy import text

from intake.db.session import get_engine
from intake.export.csv_export import export_csv
from intake.export.contract import EXPECTED_HEADERS


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


pytestmark = pytest.mark.skipif(not _db_ready(), reason="DB unavailable")


def test_no_spec_without_evidence() -> None:
    with get_engine().connect() as conn:
        n = conn.execute(text(
            "SELECT count(*) FROM intake.specification_value "
            "WHERE evidence_key IS NULL OR evidence_key = ''"
        )).scalar_one()
    assert n == 0


def test_no_compat_without_evidence() -> None:
    with get_engine().connect() as conn:
        n = conn.execute(text(
            "SELECT count(*) FROM intake.compatibility "
            "WHERE evidence_key IS NULL OR evidence_key = ''"
        )).scalar_one()
    assert n == 0


def test_media_publication_default_false() -> None:
    with get_engine().connect() as conn:
        default = conn.execute(text(
            "SELECT column_default FROM information_schema.columns "
            "WHERE table_schema='intake' AND table_name='media_asset' "
            "AND column_name='publication_allowed'"
        )).scalar_one()
    assert default is not None and "false" in default.lower()


def test_claim_default_unverified() -> None:
    with get_engine().connect() as conn:
        default = conn.execute(text(
            "SELECT column_default FROM information_schema.columns "
            "WHERE table_schema='intake' AND table_name='claim' "
            "AND column_name='status'"
        )).scalar_one()
    assert default is not None and "unverified" in default


def test_export_package_validates(tmp_path: Path) -> None:
    counts = export_csv(tmp_path)
    for filename, header in EXPECTED_HEADERS.items():
        assert (tmp_path / filename).exists(), filename
        assert "translation_status" not in header
    assert counts["03_consumables_accessories.csv"] >= 0
    assert counts["04_compatibility.csv"] >= 0