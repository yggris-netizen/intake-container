from intake.domain.schemas import DocumentPage
from intake.pipeline.stages.evidence import extract_specs


def test_extract_weight_with_unit() -> None:
    pages = [DocumentPage(page_number=1, text="Weight: 2.5 kg")]
    specs = extract_specs(pages)
    assert len(specs) == 1
    s = specs[0]
    assert s.parameter_code == "weight"
    assert s.value_numeric == 2.5
    assert s.value_unit_code == "kg"
    assert s.page_number == 1


def test_extract_multiple_parameters() -> None:
    pages = [DocumentPage(
        page_number=2,
        text="Weight: 2.5 kg\nNoise level: 27 dBA\nPressure range: 4-20 cm H2O\n",
    )]
    codes = {s.parameter_code for s in extract_specs(pages)}
    assert codes == {"weight", "noise_level", "pressure_range"}


def test_no_match_returns_empty() -> None:
    pages = [DocumentPage(page_number=1, text="This is marketing copy.")]
    assert extract_specs(pages) == []


def test_duplicate_in_same_page_deduped() -> None:
    pages = [DocumentPage(
        page_number=1,
        text="Weight: 2.5 kg\nWeight: 3.0 kg",
    )]
    specs = extract_specs(pages)
    weights = [s for s in specs if s.parameter_code == "weight"]
    assert len(weights) == 1