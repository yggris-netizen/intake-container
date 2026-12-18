from enum import StrEnum


class ResearchStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    NEEDS_REVIEW = "needs_review"
    REVIEWED = "reviewed"
    READY_FOR_IMPORT = "ready_for_import"


class ConfidenceStatus(StrEnum):
    VERIFIED_PRIMARY = "verified_primary"
    VERIFIED_MULTIPLE_SOURCES = "verified_multiple_sources"
    SECONDARY_ONLY = "secondary_only"
    CONFLICT = "conflict"
    UNKNOWN = "unknown"


class VerificationStatus(StrEnum):
    VERIFIED = "verified"
    SECONDARY = "secondary"
    CONFLICT = "conflict"
    UNKNOWN = "unknown"
    NOT_APPLICABLE = "not_applicable"


class CompatibilityStatus(StrEnum):
    MANUFACTURER_CONFIRMED = "manufacturer_confirmed"
    DOCUMENTED_COMPATIBLE = "documented_compatible"
    SELLER_CLAIMED = "seller_claimed"
    UNVERIFIED = "unverified"
    INCOMPATIBLE = "incompatible"


class PermittedUse(StrEnum):
    INTERNAL_RESEARCH_ONLY = "internal_research_only"
    LICENSED_INTERNAL_AND_PUBLIC = "licensed_internal_and_public"
    PUBLIC_DOMAIN = "public_domain"
    PERMISSION_REQUIRED = "permission_required"
    UNKNOWN = "unknown"


class ObjectType(StrEnum):
    DEVICES = "devices"
    CONSUMABLES = "consumables"
    COMPATIBILITY = "compatibility"


RESEARCH_STATUSES = frozenset(s.value for s in ResearchStatus)
CONFIDENCE_STATUSES = frozenset(s.value for s in ConfidenceStatus)
VERIFICATION_STATUSES = frozenset(s.value for s in VerificationStatus)
COMPATIBILITY_STATUSES = frozenset(s.value for s in CompatibilityStatus)
PERMITTED_USE = frozenset(s.value for s in PermittedUse)
OBJECT_TYPES = frozenset(s.value for s in ObjectType)