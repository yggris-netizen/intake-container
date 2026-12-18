from sqlalchemy import create_engine, text
from sqlalchemy.engine import Engine

from intake.config import get_settings

_engine: Engine | None = None


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        _engine = create_engine(get_settings().database_url, pool_pre_ping=True)
    return _engine


def check_health() -> None:
    with get_engine().connect() as conn:
        conn.execute(text("SELECT 1"))