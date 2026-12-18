from intake.domain import columns as C
from intake.export.contract import EXPECTED_HEADERS, EXPORT_FILES


def test_headers_match_view_columns() -> None:
    for view, filename in EXPORT_FILES.items():
        assert EXPECTED_HEADERS[filename] == C.VIEWS[view][1], filename


def test_no_translation_status_in_headers() -> None:
    for filename, header in EXPECTED_HEADERS.items():
        assert "translation_status" not in header, filename