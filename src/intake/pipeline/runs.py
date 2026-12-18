import json
from typing import Any

from sqlalchemy import text
from sqlalchemy.engine import Engine

from intake.domain import keys

ACTIVE_STATUSES = ("pending", "paused", "in_progress")


def compute_run_key(scope_json: dict, batch_label: str) -> str:
    canonical = json.dumps(scope_json, sort_keys=True, ensure_ascii=False)
    return keys.run_key(canonical, batch_label)


def ensure_run(engine: Engine, *, run_key: str, batch_label: str, scope: dict,
               object_types: list[str], translation_enabled: bool,
               token_budget: int | None = None) -> None:
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO intake.run (run_key, scope, batch_label, status, "
                "object_types, translation_enabled, token_budget) "
                "VALUES (:rk, CAST(:scope AS jsonb), :bl, 'pending', "
                "CAST(:ot AS jsonb), :te, :tb) "
                "ON CONFLICT (run_key) DO NOTHING"
            ),
            {
                "rk": run_key,
                "scope": json.dumps(scope, ensure_ascii=False),
                "bl": batch_label,
                "ot": json.dumps(object_types),
                "te": translation_enabled,
                "tb": token_budget,
            },
        )


def set_run_status(engine: Engine, run_key: str, status: str) -> None:
    with engine.begin() as conn:
        conn.execute(
            text("UPDATE intake.run SET status=:s, updated_at=now() WHERE run_key=:rk"),
            {"s": status, "rk": run_key},
        )


def get_run(engine: Engine, run_key: str) -> dict[str, Any] | None:
    with engine.connect() as conn:
        row = conn.execute(
            text(
                "SELECT run_key, status, batch_label, scope, object_types, "
                "translation_enabled, token_budget, tokens_used "
                "FROM intake.run WHERE run_key=:rk"
            ),
            {"rk": run_key},
        ).mappings().one_or_none()
    return dict(row) if row else None


def ensure_job(engine: Engine, *, run_key: str, stage: str, object_type: str,
               payload: str) -> str:
    jk = keys.job_key(run_key, stage, object_type, payload)
    with engine.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO intake.job (job_key, run_key, stage, object_type, payload) "
                "VALUES (:jk, :rk, :st, :ot, CAST(:pl AS jsonb)) "
                "ON CONFLICT (job_key) DO NOTHING"
            ),
            {"jk": jk, "rk": run_key, "st": stage, "ot": object_type,
             "pl": json.dumps({"url": payload})},
        )
    return jk


def list_jobs(engine: Engine, run_key: str) -> list[dict]:
    with engine.connect() as conn:
        rows = conn.execute(
            text(
                "SELECT job_key, stage, object_type, payload, status, attempts, "
                "max_attempts, last_error FROM intake.job WHERE run_key=:rk "
                "ORDER BY created_at"
            ),
            {"rk": run_key},
        ).mappings().all()
    return [dict(r) for r in rows]


def pending_jobs(engine: Engine, run_key: str) -> list[dict]:
    return [j for j in list_jobs(engine, run_key) if j["status"] in ACTIVE_STATUSES]


def set_job_status(engine: Engine, job_key: str, status: str,
                   error: str | None = None, inc_attempts: bool = False) -> None:
    sets = ["status=:s", "last_error=:e", "updated_at=now()"]
    if inc_attempts:
        sets.append("attempts = attempts + 1")
    with engine.begin() as conn:
        conn.execute(
            text(f"UPDATE intake.job SET {', '.join(sets)} WHERE job_key=:jk"),
            {"s": status, "e": error, "jk": job_key},
        )