"""fts index on document_chunk

Revision ID: 0005
Revises: 0004
Create Date: 2026-12-18
"""
from alembic import op

revision = "0005"
down_revision = "0004"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.execute(
        "ALTER TABLE intake.document_chunk ADD COLUMN IF NOT EXISTS search_tsv "
        "tsvector GENERATED ALWAYS AS "
        "(to_tsvector('simple', coalesce(text_original, ''))) STORED"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_document_chunk_search_tsv "
        "ON intake.document_chunk USING GIN (search_tsv)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS intake.ix_document_chunk_search_tsv")
    op.execute("ALTER TABLE intake.document_chunk DROP COLUMN IF EXISTS search_tsv")