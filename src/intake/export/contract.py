from intake.domain import columns as C

EXPORT_FILES = {
    "v_equipment_models": "01_equipment_models.csv",
    "v_technical_specifications": "02_technical_specifications.csv",
    "v_consumables_accessories": "03_consumables_accessories.csv",
    "v_compatibility": "04_compatibility.csv",
    "v_sources": "05_sources.csv",
    "v_evidence": "06_evidence.csv",
    "v_media_index": "07_media_index.csv",
}

EXPECTED_HEADERS = {
    filename: C.VIEWS[view][1] for view, filename in EXPORT_FILES.items()
}