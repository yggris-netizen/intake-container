"""core tables

Revision ID: 0002
Revises: 0001
Create Date: 2026-12-18
"""
from alembic import op

from intake.db.tables import metadata
from intake.domain.columns import VIEWS

revision = "0002"
down_revision = "0001"
branch_labels = None
depends_on = None


def upgrade() -> None:
    bind = op.get_bind()
    metadata.create_all(bind)
    for view, (table, cols) in VIEWS.items():
        op.execute(
            f'CREATE OR REPLACE VIEW intake.{view} AS '
            f'SELECT {", ".join(cols)} FROM intake.{table}'
        )


def downgrade() -> None:
    for view in VIEWS:
        op.execute(f"DROP VIEW IF EXISTS intake.{view}")
    metadata.drop_all(op.get_bind())