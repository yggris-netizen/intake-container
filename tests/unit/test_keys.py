from intake.domain import keys


def test_source_key_stable() -> None:
    a = keys.source_key("https://example.com/a.pdf")
    b = keys.source_key("https://example.com/a.pdf")
    assert a == b
    assert a.startswith("src_")


def test_source_key_normalizes_trailing_slash() -> None:
    assert keys.source_key("https://example.com/a/") == keys.source_key("https://example.com/a")


def test_equipment_key_distinguishes_variant() -> None:
    a = keys.equipment_key("mfr_1", "AirSense 11", variant_code="37028")
    b = keys.equipment_key("mfr_1", "AirSense 11", variant_code="37029")
    assert a != b


def test_equipment_key_case_insensitive_model() -> None:
    a = keys.equipment_key("mfr_1", "AirSense 11")
    b = keys.equipment_key("mfr_1", "airsense 11")
    assert a == b


def test_evidence_key_changes_with_quote() -> None:
    a = keys.evidence_key("src_1", 3, "weight", "2.5 kg")
    b = keys.evidence_key("src_1", 3, "weight", "2.6 kg")
    assert a != b


def test_specification_key_changes_with_mode() -> None:
    a = keys.specification_key("eq_1", "pressure_range", "CPAP")
    b = keys.specification_key("eq_1", "pressure_range", "APAP")
    assert a != b