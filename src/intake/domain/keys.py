import hashlib

_SEP = "\x1f"


def _h(*parts: str) -> str:
    joined = _SEP.join((p or "").strip() for p in parts)
    return hashlib.sha256(joined.encode("utf-8")).hexdigest()[:16]


def source_key(url: str) -> str:
    return f"src_{_h(url.strip().rstrip('/'))}"


def source_snapshot_key(source: str, content_hash: str) -> str:
    return f"snap_{_h(source, content_hash)}"


def document_key(source: str, sha256: str) -> str:
    return f"doc_{_h(source, sha256)}"


def document_page_key(document: str, page_number: int) -> str:
    return f"page_{_h(document, str(page_number))}"


def document_chunk_key(document: str, page_from: int, page_to: int, checksum: str) -> str:
    return f"chunk_{_h(document, str(page_from), str(page_to), checksum)}"


def manufacturer_key(name_original: str) -> str:
    return f"mfr_{_h(name_original.lower())}"


def family_key(manufacturer: str, family_name_original: str) -> str:
    return f"fam_{_h(manufacturer, family_name_original.lower())}"


def equipment_key(
    manufacturer: str,
    model_name_original: str,
    variant_code: str = "",
    region_version: str = "",
) -> str:
    return f"eq_{_h(manufacturer, model_name_original.lower(), variant_code, region_version)}"


def specification_key(
    equipment: str,
    parameter_code: str,
    operating_mode_or_condition: str = "",
    variant_scope: str = "",
) -> str:
    return f"sp_{_h(equipment, parameter_code, operating_mode_or_condition, variant_scope)}"


def evidence_key(
    source: str,
    page_number: int | str,
    field_or_claim: str,
    quote_original: str,
) -> str:
    return f"ev_{_h(source, str(page_number), field_or_claim, quote_original)}"


def consumable_key(manufacturer: str, product_name_original: str, catalog_number: str = "") -> str:
    return f"cons_{_h(manufacturer, product_name_original.lower(), catalog_number)}"


def compatibility_key(equipment: str, consumable: str, scope: str = "") -> str:
    return f"comp_{_h(equipment, consumable, scope)}"


def media_key(entity_type: str, entity: str, sha256_or_url: str) -> str:
    return f"med_{_h(entity_type, entity, sha256_or_url)}"


def claim_key(subject_type: str, subject: str, predicate: str, value_text: str) -> str:
    return f"clm_{_h(subject_type, subject, predicate, value_text)}"


def run_key(scope: str, batch_label: str) -> str:
    return f"run_{_h(scope, batch_label)}"


def job_key(run: str, stage: str, object_type: str, payload: str) -> str:
    return f"job_{_h(run, stage, object_type, payload)}"


def review_key(reason_code: str, entity_type: str, entity: str) -> str:
    return f"rev_{_h(reason_code, entity_type, entity)}"