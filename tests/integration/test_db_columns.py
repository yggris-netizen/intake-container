import pytest
from sqlalchemy import inspect, text

from intake.db.session import get_engine
from intake.domain import columns as C


def _db_columns(table: str) -> list[str]:
    eng = get_engine()
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"DB unavailable: {exc.__class__.__name__}")
    insp = inspect(eng)
    return [c["name"] for c in insp.get_columns(table, schema="intake")]


@pytest.mark.parametrize("table", sorted(C.MIRROR_TABLES))
def test_mirror_table_contains_all_template_columns(table: str) -> None:
    db_cols = set(_db_columns(table))
    missing = [c for c in C.MIRROR_TABLES[table] if c not in db_cols]
    assert not missing, f"{table}: missing {missing}"


@pytest.mark.parametrize("view", sorted(C.VIEWS))
def test_view_columns_match_template_order(view: str) -> None:
    eng = get_engine()
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"DB unavailable: {exc.__class__.__name__}")
    insp = inspect(eng)
    actual = [c["name"] for c in insp.get_columns(view, schema="intake")]
    expected = C.VIEWS[view][1]
    assert actual == expected, f"{view}: {actual} != {expected}"


def test_spec_requires_evidence() -> None:
    from sqlalchemy import inspect as sa_inspect

    eng = get_engine()
    try:
        with eng.connect() as conn:
            conn.execute(text("SELECT 1"))
    except Exception as exc:  # noqa: BLE001
        pytest.skip(f"DB unavailable: {exc.__class__.__name__}")
    cols = {c["name"]: c for c in sa_inspect(eng).get_columns("specification_value", schema="intake")}
    assert cols["source_key"]["nullable"] is False
    assert cols["evidence_key"]["nullable"] is False