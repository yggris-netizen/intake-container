import sqlalchemy as sa
from sqlalchemy import (
    Boolean, Column, Date, DateTime, ForeignKey, Index, Integer, MetaData,
    Table, Text, UniqueConstraint, func, text,
)
from sqlalchemy.dialects.postgresql import JSONB, UUID

from intake.domain import columns as C

metadata = MetaData(schema="intake")


def _pk() -> Column:
    return Column("id", UUID(as_uuid=True), primary_key=True,
                  server_default=text("gen_random_uuid()"))


def _ts() -> list[Column]:
    return [
        Column("created_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
        Column("updated_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    ]


def _mirror(name: str, cols: list[str], extra: list[Column] | None = None, bool_cols: frozenset[str] = frozenset()) -> Table:
    key_col = cols[0]
    return Table(
        name,
        metadata,
        _pk(),
        *[Column(c, Boolean if c in bool_cols else Text) for c in cols],
        *(extra or []),
        *_ts(),
        UniqueConstraint(key_col, name=f"uq_{name}_{key_col}"),
    )


# ---------- orchestration ----------

run_table = Table(
    "run", metadata,
    _pk(),
    Column("run_key", Text, nullable=False, unique=True),
    Column("scope", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    Column("batch_label", Text),
    Column("status", Text, nullable=False, server_default=text("'pending'")),
    Column("token_budget", Integer),
    Column("tokens_used", Integer, nullable=False, server_default=text("0")),
    Column("object_types", JSONB, nullable=False, server_default=text("'[\"devices\"]'::jsonb")),
    Column("translation_enabled", Boolean, nullable=False, server_default=text("false")),
    *_ts(),
    Column("started_at", DateTime(timezone=True)),
    Column("finished_at", DateTime(timezone=True)),
)

job_table = Table(
    "job", metadata,
    _pk(),
    Column("job_key", Text, nullable=False, unique=True),
    Column("run_key", Text, ForeignKey("intake.run.run_key"), nullable=False),
    Column("stage", Text, nullable=False),
    Column("object_type", Text),
    Column("payload", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    Column("status", Text, nullable=False, server_default=text("'pending'")),
    Column("attempts", Integer, nullable=False, server_default=text("0")),
    Column("max_attempts", Integer, nullable=False, server_default=text("3")),
    Column("last_error", Text),
    *_ts(),
    Index("ix_job_run_key", "run_key"),
)

llm_call_table = Table(
    "llm_call", metadata,
    _pk(),
    Column("call_key", Text, nullable=False, unique=True),
    Column("run_key", Text),
    Column("job_key", Text),
    Column("provider", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("prompt_hash", Text),
    Column("content_hash", Text),
    Column("tokens_in", Integer, nullable=False, server_default=text("0")),
    Column("tokens_out", Integer, nullable=False, server_default=text("0")),
    Column("latency_ms", Integer),
    Column("status", Text, nullable=False, server_default=text("'ok'")),
    Column("error", Text),
    *_ts(),
)

# ---------- sources & documents ----------

source_table = _mirror(
    "source", C.SOURCE_COLUMNS,
    extra=[
        Column("url_hash", Text, unique=True),
        Column("trust_level", Text),
    ],
)

source_snapshot_table = Table(
    "source_snapshot", metadata,
    _pk(),
    Column("snapshot_key", Text, nullable=False, unique=True),
    Column("source_key", Text, ForeignKey("intake.source.source_key"), nullable=False),
    Column("url", Text, nullable=False),
    Column("retrieved_at", DateTime(timezone=True), nullable=False, server_default=func.now()),
    Column("http_status", Integer),
    Column("content_hash", Text),
    Column("content_type", Text),
    Column("local_path", Text),
    *_ts(),
)

document_table = Table(
    "document", metadata,
    _pk(),
    Column("document_key", Text, nullable=False, unique=True),
    Column("source_key", Text, ForeignKey("intake.source.source_key"), nullable=False),
    Column("sha256", Text, nullable=False, unique=True),
    Column("filename", Text),
    Column("mime", Text),
    Column("language", Text),
    Column("doc_type", Text),
    Column("version", Text),
    Column("release_date", Date),
    Column("processing_status", Text, nullable=False, server_default=text("'pending'")),
    Column("local_path", Text),
    *_ts(),
)

document_page_table = Table(
    "document_page", metadata,
    _pk(),
    Column("page_key", Text, nullable=False, unique=True),
    Column("document_key", Text, ForeignKey("intake.document.document_key"), nullable=False),
    Column("page_number", Integer, nullable=False),
    Column("text", Text),
    Column("extraction_quality", Text),
    *_ts(),
    UniqueConstraint("document_key", "page_number", name="uq_document_page_doc_num"),
)

document_chunk_table = Table(
    "document_chunk", metadata,
    _pk(),
    Column("chunk_key", Text, nullable=False, unique=True),
    Column("document_key", Text, ForeignKey("intake.document.document_key"), nullable=False),
    Column("page_from", Integer, nullable=False),
    Column("page_to", Integer, nullable=False),
    Column("section_heading", Text),
    Column("chunk_type", Text),
    Column("text_original", Text),
    Column("text_en", Text),
    Column("text_ru", Text),
    Column("checksum", Text),
    *_ts(),
)

# ---------- mirrors ----------

equipment_model_table = _mirror(
    "equipment_model", C.EQUIPMENT_MODEL_COLUMNS,
    extra=[Column("primary_source_key", Text)],
)

specification_value_table = _mirror(
    "specification_value", C.SPECIFICATION_VALUE_COLUMNS,
    extra=[],
)

# Enforce NOT NULL / defaults required by spec on mirror columns.
for _c in specification_value_table.columns:
    if _c.name in ("specification_key", "equipment_key", "parameter_code", "source_key", "evidence_key"):
        _c.nullable = False
    if _c.name == "verification_status":
        _c.server_default = text("'unverified'")

consumable_accessory_table = _mirror("consumable_accessory", C.CONSUMABLE_ACCESSORY_COLUMNS)
compatibility_table = _mirror("compatibility", C.COMPATIBILITY_COLUMNS)
evidence_table = _mirror("evidence", C.EVIDENCE_COLUMNS)

for _c in evidence_table.columns:
    if _c.name in ("evidence_key", "entity_type", "entity_key", "field_or_claim", "source_key"):
        _c.nullable = False
    if _c.name == "verification_status":
        _c.server_default = text("'unverified'")

media_asset_table = _mirror("media_asset", C.MEDIA_ASSET_COLUMNS, bool_cols=frozenset({"attribution_required", "publication_allowed"}))

# Spec-required defaults on mirror columns.
for _c in media_asset_table.columns:
    if _c.name == "permitted_use":
        _c.server_default = text("'internal_research_only'")
    if _c.name == "publication_allowed":
        _c.server_default = text("false")

# ---------- claims ----------

claim_table = Table(
    "claim", metadata,
    _pk(),
    Column("claim_key", Text, nullable=False, unique=True),
    Column("subject_type", Text, nullable=False),
    Column("subject_key", Text, nullable=False),
    Column("predicate", Text, nullable=False),
    Column("value_text", Text),
    Column("value_json", JSONB),
    Column("claim_type", Text, nullable=False, server_default=text("'fact'")),
    Column("status", Text, nullable=False, server_default=text("'unverified'")),
    Column("valid_from", Date),
    Column("valid_to", Date),
    Column("extraction_confidence", Text),
    *_ts(),
)

claim_evidence_table = Table(
    "claim_evidence", metadata,
    _pk(),
    Column("claim_key", Text, ForeignKey("intake.claim.claim_key"), nullable=False),
    Column("evidence_key", Text, ForeignKey("intake.evidence.evidence_key"), nullable=False),
    *_ts(),
    UniqueConstraint("claim_key", "evidence_key", name="uq_claim_evidence"),
)

# ---------- review ----------

review_item_table = Table(
    "review_item", metadata,
    _pk(),
    Column("review_key", Text, nullable=False, unique=True),
    Column("reason_code", Text, nullable=False),
    Column("severity", Text),
    Column("entity_type", Text, nullable=False),
    Column("entity_key", Text, nullable=False),
    Column("payload", JSONB, nullable=False, server_default=text("'{}'::jsonb")),
    Column("status", Text, nullable=False, server_default=text("'open'")),
    Column("assigned_to", Text),
    Column("decision", Text),
    Column("notes", Text),
    *_ts(),
)


llm_cache_table = Table(
    "llm_cache", metadata,
    _pk(),
    Column("cache_key", Text, nullable=False, unique=True),
    Column("prompt_hash", Text, nullable=False),
    Column("content_hash", Text, nullable=False),
    Column("model", Text, nullable=False),
    Column("provider", Text, nullable=False),
    Column("response_json", JSONB, nullable=False),
    *_ts(),
)
