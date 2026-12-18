import csv
from pathlib import Path

import pytest

from intake.export.contract import EXPECTED_HEADERS
from intake.export.validator import validate_package


def _write_pkg(out: Path, mutate_header: str | None = None,
               row_override: dict[str, str] | None = None) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for filename, header in EXPECTED_HEADERS.items():
        h = list(header)
        if mutate_header == filename:
            h.append("translation_status")
        with (out / filename).open("w", encoding="utf-8-sig", newline="") as f:
            w = csv.writer(f, lineterminator="\n")
            w.writerow(h)
            if row_override and filename == "01_equipment_models.csv":
                row = [""] * len(h)
                for k, v in row_override.items():
                    if k in h:
                        row[h.index(k)] = v
                w.writerow(row)


def test_valid_empty_package(tmp_path: Path) -> None:
    _write_pkg(tmp_path)
    validate_package(tmp_path)


def test_translation_status_forbidden(tmp_path: Path) -> None:
    _write_pkg(tmp_path, mutate_header="01_equipment_models.csv")
    with pytest.raises(ValueError, match="translation_status"):
        validate_package(tmp_path)


def test_invalid_status_rejected(tmp_path: Path) -> None:
    _write_pkg(tmp_path, row_override={"research_status": "bogus"})
    with pytest.raises(ValueError, match="invalid research_status"):
        validate_package(tmp_path)