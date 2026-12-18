from intake.domain import columns as C


EXPECTED_COUNTS = {
    "equipment_model": 50,
    "specification_value": 18,
    "consumable_accessory": 23,
    "compatibility": 12,
    "source": 17,
    "evidence": 15,
    "media_asset": 21,
}


def test_column_counts() -> None:
    for table, cols in C.MIRROR_TABLES.items():
        assert len(cols) == EXPECTED_COUNTS[table], f"{table}: {len(cols)}"
        assert len(set(cols)) == len(cols), f"{table}: duplicate columns"


def test_no_translation_status_in_mirrors() -> None:
    for table, cols in C.MIRROR_TABLES.items():
        assert "translation_status" not in cols, table


def test_views_reference_mirror_tables() -> None:
    assert set(C.VIEWS) == {
        "v_equipment_models", "v_technical_specifications",
        "v_consumables_accessories", "v_compatibility",
        "v_sources", "v_evidence", "v_media_index",
    }
    for view, (table, cols) in C.VIEWS.items():
        assert C.MIRROR_TABLES[table] == cols, view