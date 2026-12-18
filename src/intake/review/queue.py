import json

from sqlalchemy import text
from sqlalchemy.engine import Engine

from intake.domain import keys

_ALLOWED_DECISIONS = {"accept", "reject", "edit"}


def _enqueue(conn, *, reason_code: str, entity_type: str, entity_key: str,
             payload: dict | None = None, severity: str = "medium") -> str:
    rk = keys.review_key(reason_code, entity_type, entity_key)
    conn.execute(
        text(
            "INSERT INTO intake.review_item "
            "(review_key, reason_code, severity, entity_type, entity_key, payload) "
            "VALUES (:review_key, :reason_code, :severity, :entity_type, :entity_key, "
            "CAST(:payload AS jsonb)) "
            "ON CONFLICT (review_key) DO NOTHING"
        ),
        {
            "review_key": rk,
            "reason_code": reason_code,
            "severity": severity,
            "entity_type": entity_type,
            "entity_key": entity_key,
            "payload": json.dumps(payload or {}, ensure_ascii=False),
        },
    )
    return rk


def enqueue_review(engine: Engine, *, reason_code: str, entity_type: str,
                   entity_key: str, payload: dict | None = None,
                   severity: str = "medium") -> str:
    with engine.begin() as conn:
        return _enqueue(
            conn, reason_code=reason_code, entity_type=entity_type,
            entity_key=entity_key, payload=payload, severity=severity,
        )


def list_open(engine: Engine, status: str = "open") -> list[dict]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT review_key, reason_code, severity, entity_type, entity_key, "
                "payload, status, decision, notes, created_at "
                "FROM intake.review_item WHERE status = :status ORDER BY created_at"
            ),
            {"status": status},
        ).mappings().all()
    return [dict(r) for r in rows]


def resolve_review(engine: Engine, review_key: str, decision: str,
                   notes: str = "") -> bool:
    if decision not in _ALLOWED_DECISIONS:
        raise ValueError(f"decision must be one of {sorted(_ALLOWED_DECISIONS)}")
    with engine.begin() as conn:
        res = conn.execute(
            text(
                "UPDATE intake.review_item SET status='resolved', decision=:decision, "
                "notes=:notes, updated_at=now() "
                "WHERE review_key=:review_key AND status='open'"
            ),
            {"decision": decision, "notes": notes, "review_key": review_key},
        )
        return res.rowcount > 0


def scan_missing_evidence(engine: Engine) -> int:
    """Enqueue review items for specs/compat rows lacking source/evidence keys."""
    created = 0
    with engine.begin() as conn:
        specs = conn.execute(
            text(
                "SELECT specification_key, equipment_key FROM intake.specification_value "
                "WHERE evidence_key IS NULL OR evidence_key = '' "
                "OR source_key IS NULL OR source_key = ''"
            )
        ).all()
        for spec_key, eq_key in specs:
            _enqueue(
                conn, reason_code="missing_evidence", entity_type="specification_value",
                entity_key=spec_key, payload={"equipment_key": eq_key},
            )
            created += 1
        compat = conn.execute(
            text(
                "SELECT compatibility_key, equipment_key, consumable_key "
                "FROM intake.compatibility "
                "WHERE evidence_key IS NULL OR evidence_key = '' "
                "OR source_key IS NULL OR source_key = ''"
            )
        ).all()
        for comp_key, eq_key, cons_key in compat:
            _enqueue(
                conn, reason_code="missing_evidence", entity_type="compatibility",
                entity_key=comp_key,
                payload={"equipment_key": eq_key, "consumable_key": cons_key},
            )
            created += 1
    return created