"""Mirror column lists from INTAKE_TECHNICAL_SPEC.md §6.

These must match the architect CSV templates 01_..07_*.csv character-for-character.
Contract test against templates is deferred until the files are added to templates/.
"""

EQUIPMENT_MODEL_COLUMNS = [
    "equipment_key", "manufacturer_key", "family_key", "product_type", "equipment_class",
    "manufacturer_name_original", "manufacturer_name_en", "manufacturer_name_ru",
    "manufacturer_country", "brand_name",
    "family_name_original", "family_name_en", "family_name_ru",
    "series_name_original", "series_name_en", "series_name_ru",
    "model_name_original", "model_name_en", "model_name_ru", "model_code",
    "variant_name", "variant_code", "hardware_revision", "firmware_revision",
    "release_year", "discontinuation_year", "device_generation", "market_status",
    "intended_use_original", "intended_use_en", "intended_use_ru", "patient_group",
    "therapy_modes_original", "therapy_modes_en", "therapy_modes_ru",
    "technology_terms_original", "technology_terms_en", "technology_terms_ru",
    "region_version", "power_supply", "dimensions_original", "weight_original",
    "noise_level_original", "official_product_url", "official_manual_url",
    "official_brochure_url", "research_status", "confidence_status",
    "last_verified_date", "research_notes",
]

SPECIFICATION_VALUE_COLUMNS = [
    "specification_key", "equipment_key", "parameter_code",
    "parameter_name_original", "parameter_name_en", "parameter_name_ru",
    "value_text_original", "value_numeric", "value_min", "value_max",
    "value_unit_code", "operating_mode_or_condition", "variant_scope",
    "source_key", "evidence_key", "document_page", "verification_status", "notes",
]

CONSUMABLE_ACCESSORY_COLUMNS = [
    "consumable_key", "manufacturer_key",
    "manufacturer_name_original", "manufacturer_name_en", "manufacturer_name_ru",
    "brand_name", "product_name_original", "product_name_en", "product_name_ru",
    "catalog_number", "gtin_or_upc", "consumable_category", "consumable_type",
    "intended_use_original", "intended_use_en", "intended_use_ru",
    "reusable_or_disposable", "package_quantity", "replacement_interval_original",
    "official_product_url", "research_status", "confidence_status", "research_notes",
]

COMPATIBILITY_COLUMNS = [
    "compatibility_key", "equipment_key", "consumable_key", "compatibility_status",
    "compatibility_scope", "manufacturer_confirmed", "exact_variant_required",
    "connection_or_interface", "evidence_key", "source_key",
    "verification_status", "notes",
]

SOURCE_COLUMNS = [
    "source_key", "source_type", "source_title_original", "source_title_en", "source_title_ru",
    "issuing_organization", "manufacturer_or_seller", "source_url", "document_number",
    "publication_date", "revision_date", "accessed_date", "source_language", "source_level",
    "local_filename", "file_sha256", "source_notes",
]

EVIDENCE_COLUMNS = [
    "evidence_key", "entity_type", "entity_key", "field_or_claim", "claimed_value",
    "quote_original", "quote_en", "quote_ru", "source_key", "page_number",
    "section_heading", "table_or_figure", "verification_status",
    "reviewer_notes", "verified_date",
]

MEDIA_ASSET_COLUMNS = [
    "media_key", "entity_type", "entity_key", "media_type", "filename", "relative_path",
    "source_url", "source_key", "creator", "copyright_holder", "license_type",
    "permitted_use", "attribution_required", "publication_allowed", "sha256",
    "view_angle_or_media_role", "caption_original", "caption_en", "caption_ru",
    "media_verification_status", "notes",
]

MIRROR_TABLES = {
    "equipment_model": EQUIPMENT_MODEL_COLUMNS,
    "specification_value": SPECIFICATION_VALUE_COLUMNS,
    "consumable_accessory": CONSUMABLE_ACCESSORY_COLUMNS,
    "compatibility": COMPATIBILITY_COLUMNS,
    "source": SOURCE_COLUMNS,
    "evidence": EVIDENCE_COLUMNS,
    "media_asset": MEDIA_ASSET_COLUMNS,
}

VIEWS = {
    "v_equipment_models": ("equipment_model", EQUIPMENT_MODEL_COLUMNS),
    "v_technical_specifications": ("specification_value", SPECIFICATION_VALUE_COLUMNS),
    "v_consumables_accessories": ("consumable_accessory", CONSUMABLE_ACCESSORY_COLUMNS),
    "v_compatibility": ("compatibility", COMPATIBILITY_COLUMNS),
    "v_sources": ("source", SOURCE_COLUMNS),
    "v_evidence": ("evidence", EVIDENCE_COLUMNS),
    "v_media_index": ("media_asset", MEDIA_ASSET_COLUMNS),
}