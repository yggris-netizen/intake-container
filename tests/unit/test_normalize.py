from intake.pipeline.stages.normalize import parse_measurement


def test_comma_decimal() -> None:
    assert parse_measurement("2,5 kg") == (2.5, "kg")


def test_case_insensitive_unit_alias() -> None:
    assert parse_measurement("27 dBA") == (27.0, "dBA")
    assert parse_measurement("27 dba") == (27.0, "dBA")


def test_no_number() -> None:
    assert parse_measurement("unknown") == (None, None)


def test_power_supply_range_unit() -> None:
    num, unit = parse_measurement("100-240 V")
    assert num == 100.0
    assert unit == "V"


def test_pressure_range_returns_min_and_unit() -> None:
    num, unit = parse_measurement("4-20 cm H2O")
    assert num == 4.0
    assert unit == "cm"