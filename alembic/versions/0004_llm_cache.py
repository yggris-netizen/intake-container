"""llm cache

Revision ID: 0004
Revises: 0003
Create Date: 2026-12-18
"""
from alembic import op

from intake.db.tables import llm_cache_table, metadata

revision = "0004"
down_revision = "0003"
branch_labels = None
depends_on = None


def upgrade() -> None:
    metadata.create_all(op.get_bind(), checkfirst=True)


def downgrade() -> None:
    llm_cache_table.drop(op.get_bind(), checkfirst=True)