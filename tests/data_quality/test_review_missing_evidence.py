from sqlalchemy import text

from intake.db.session import get_engine
from intake.review.queue import scan_missing_evidence


def _db_ready() -> bool:
    try:
        with get_engine().connect() as conn:
            conn.execute(text("SELECT 1"))
        return True
    except Exception:
        return False


def test_spec_with_empty_evidence_creates_review_item() -> None:
    if not _db_ready():
        import pytest
        pytest.skip("DB unavailable")
    engine = get_engine()
    spec_key = "sp_test_empty_evidence_001"
    eq_key = "eq_test_review_001"
    try:
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO intake.specification_value "
                "(specification_key, equipment_key, parameter_code, source_key, evidence_key) "
                "VALUES (:sk, :eq, 'weight', '', '') "
                "ON CONFLICT (specification_key) DO NOTHING"
            ), {"sk": spec_key, "eq": eq_key})
        created = scan_missing_evidence(engine)
        assert created >= 1
        with engine.connect() as conn:
            row = conn.execute(text(
                "SELECT reason_code, entity_type, entity_key, status "
                "FROM intake.review_item WHERE entity_key = :sk"
            ), {"sk": spec_key}).one_or_none()
        assert row is not None
        assert row[0] == "missing_evidence"
        assert row[1] == "specification_value"
        assert row[3] == "open"
    finally:
        with engine.begin() as conn:
            conn.execute(text(
                "DELETE FROM intake.review_item WHERE entity_key = :sk"
            ), {"sk": spec_key})
            conn.execute(text(
                "DELETE FROM intake.specification_value WHERE specification_key = :sk"
            ), {"sk": spec_key})


def test_spec_without_evidence_key_is_rejected() -> None:
    if not _db_ready():
        import pytest
        pytest.skip("DB unavailable")
    engine = get_engine()
    import pytest
    from sqlalchemy.exc import IntegrityError
    with pytest.raises(IntegrityError):
        with engine.begin() as conn:
            conn.execute(text(
                "INSERT INTO intake.specification_value "
                "(specification_key, equipment_key, parameter_code, source_key, evidence_key) "
                "VALUES ('sp_test_null_evidence', 'eq_test_null', 'weight', 'src_x', NULL)"
            ))