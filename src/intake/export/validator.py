import csv
from pathlib import Path

from intake.domain.enums import (
    COMPATIBILITY_STATUSES, CONFIDENCE_STATUSES, PERMITTED_USE,
    RESEARCH_STATUSES, VERIFICATION_STATUSES,
)
from intake.export.contract import EXPECTED_HEADERS

_STATUS_SETS = {
    "research_status": RESEARCH_STATUSES,
    "confidence_status": CONFIDENCE_STATUSES,
    "verification_status": VERIFICATION_STATUSES,
    "compatibility_status": COMPATIBILITY_STATUSES,
    "permitted_use": PERMITTED_USE,
    "media_verification_status": VERIFICATION_STATUSES,
}
_BOOL_COLUMNS = {"publication_allowed", "attribution_required"}
_REQUIRED_EVIDENCE = {
    "02_technical_specifications.csv": ("source_key", "evidence_key"),
    "04_compatibility.csv": ("source_key", "evidence_key"),
}


def _read(path: Path) -> tuple[list[str], list[list[str]]]:
    with path.open("r", encoding="utf-8-sig", newline="") as f:
        reader = csv.reader(f)
        header = next(reader, None)
        if header is None:
            raise ValueError(f"{path.name}: empty file")
        return header, list(reader)


def validate_package(out_dir: Path) -> None:
    out_dir = Path(out_dir)
    data: dict[str, list[dict[str, str]]] = {}

    for filename, expected in EXPECTED_HEADERS.items():
        path = out_dir / filename
        if not path.exists():
            raise ValueError(f"{filename}: missing")
        header, rows = _read(path)
        if header != expected:
            raise ValueError(
                f"{filename}: header mismatch; expected {expected}, got {header}"
            )
        if "translation_status" in header:
            raise ValueError(f"{filename}: translation_status must not be present")
        parsed: list[dict[str, str]] = []
        for i, row in enumerate(rows, start=2):
            if len(row) != len(header):
                raise ValueError(f"{filename}:{i}: wrong column count")
            rec = dict(zip(header, row))
            for col, allowed in _STATUS_SETS.items():
                if col in rec and rec[col] and rec[col] not in allowed:
                    raise ValueError(f"{filename}:{i}: invalid {col}={rec[col]!r}")
            for col in _BOOL_COLUMNS:
                if col in rec and rec[col] not in ("", "true", "false"):
                    raise ValueError(f"{filename}:{i}: invalid {col}={rec[col]!r}")
            for col in _REQUIRED_EVIDENCE.get(filename, ()):
                if not rec.get(col):
                    raise ValueError(f"{filename}:{i}: missing required {col}")
            parsed.append(rec)
        data[filename] = parsed

    sources = {r.get("source_key", "") for r in data["05_sources.csv"]}
    evidence = {r.get("evidence_key", "") for r in data["06_evidence.csv"]}
    equipment = {r.get("equipment_key", "") for r in data["01_equipment_models.csv"]}
    consumables = {r.get("consumable_key", "") for r in data["03_consumables_accessories.csv"]}

    for i, rec in enumerate(data["02_technical_specifications.csv"], start=2):
        if rec.get("equipment_key") not in equipment:
            raise ValueError(f"02_technical_specifications.csv:{i}: unknown equipment_key")
        if rec.get("source_key") not in sources:
            raise ValueError(f"02_technical_specifications.csv:{i}: unknown source_key")
        if rec.get("evidence_key") not in evidence:
            raise ValueError(f"02_technical_specifications.csv:{i}: unknown evidence_key")

    for i, rec in enumerate(data["04_compatibility.csv"], start=2):
        if rec.get("equipment_key") not in equipment:
            raise ValueError(f"04_compatibility.csv:{i}: unknown equipment_key")
        if rec.get("consumable_key") not in consumables:
            raise ValueError(f"04_compatibility.csv:{i}: unknown consumable_key")
        if rec.get("source_key") not in sources:
            raise ValueError(f"04_compatibility.csv:{i}: unknown source_key")
        if rec.get("evidence_key") not in evidence:
            raise ValueError(f"04_compatibility.csv:{i}: unknown evidence_key")

    for i, rec in enumerate(data["06_evidence.csv"], start=2):
        if rec.get("source_key") not in sources:
            raise ValueError(f"06_evidence.csv:{i}: unknown source_key")

    for i, rec in enumerate(data["07_media_index.csv"], start=2):
        sk = rec.get("source_key", "")
        if sk and sk not in sources:
            raise ValueError(f"07_media_index.csv:{i}: unknown source_key")