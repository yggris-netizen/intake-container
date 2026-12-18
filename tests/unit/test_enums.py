from intake.domain import enums


def test_status_sets_match_readme_gemini_ru() -> None:
    assert enums.RESEARCH_STATUSES == {
        "new", "in_progress", "needs_review", "reviewed", "ready_for_import",
    }
    assert enums.CONFIDENCE_STATUSES == {
        "verified_primary", "verified_multiple_sources", "secondary_only",
        "conflict", "unknown",
    }
    assert enums.VERIFICATION_STATUSES == {
        "verified", "secondary", "conflict", "unknown", "not_applicable",
    }
    assert enums.COMPATIBILITY_STATUSES == {
        "manufacturer_confirmed", "documented_compatible", "seller_claimed",
        "unverified", "incompatible",
    }
    assert enums.PERMITTED_USE == {
        "internal_research_only", "licensed_internal_and_public",
        "public_domain", "permission_required", "unknown",
    }
    assert enums.OBJECT_TYPES == {"devices", "consumables", "compatibility"}


def test_translation_status_not_a_status() -> None:
    all_sets = [
        enums.RESEARCH_STATUSES, enums.CONFIDENCE_STATUSES,
        enums.VERIFICATION_STATUSES, enums.COMPATIBILITY_STATUSES,
        enums.PERMITTED_USE, enums.OBJECT_TYPES,
    ]
    for s in all_sets:
        assert "translation_status" not in s