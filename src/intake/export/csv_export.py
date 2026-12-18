import csv
from pathlib import Path

from sqlalchemy import text

from intake.db.session import get_engine
from intake.export.contract import EXPECTED_HEADERS, EXPORT_FILES
from intake.export.validator import validate_package


def _fmt(value) -> str:
    if value is None:
        return ""
    if isinstance(value, bool):
        return "true" if value else "false"
    if hasattr(value, "isoformat"):
        return value.isoformat()[:10]
    return str(value)


def export_csv(out_dir: Path, run_key: str | None = None) -> dict[str, int]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    engine = get_engine()
    counts: dict[str, int] = {}
    with engine.connect() as conn:
        for view, filename in EXPORT_FILES.items():
            cols = EXPECTED_HEADERS[filename]
            rows = conn.execute(
                text(f"SELECT {', '.join(cols)} FROM intake.{view}")
            ).mappings().all()
            path = out_dir / filename
            with path.open("w", encoding="utf-8-sig", newline="") as f:
                writer = csv.writer(
                    f, delimiter=",", quotechar='"',
                    quoting=csv.QUOTE_MINIMAL, lineterminator="\n",
                )
                writer.writerow(cols)
                for row in rows:
                    writer.writerow([_fmt(row[c]) for c in cols])
            counts[filename] = len(rows)
    validate_package(out_dir)
    return counts