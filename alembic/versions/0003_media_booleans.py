"""media booleans

Revision ID: 0003
Revises: 0002
Create Date: 2026-12-18
"""
from alembic import op

from intake.domain.columns import MEDIA_ASSET_COLUMNS

revision = "0003"
down_revision = "0002"
branch_labels = None
depends_on = None

_VIEW = "v_media_index"
_COLS = ", ".join(MEDIA_ASSET_COLUMNS)


def upgrade() -> None:
    op.execute(f"DROP VIEW IF EXISTS intake.{_VIEW}")
    op.execute("ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed DROP DEFAULT")
    op.execute(
        "ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed "
        "TYPE boolean USING (publication_allowed::boolean)"
    )
    op.execute("ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed SET DEFAULT false")
    op.execute(
        "ALTER TABLE intake.media_asset ALTER COLUMN attribution_required "
        "TYPE boolean USING (attribution_required::boolean)"
    )
    op.execute(
        f"CREATE OR REPLACE VIEW intake.{_VIEW} AS "
        f"SELECT {_COLS} FROM intake.media_asset"
    )


def downgrade() -> None:
    op.execute(f"DROP VIEW IF EXISTS intake.{_VIEW}")
    op.execute(
        "ALTER TABLE intake.media_asset ALTER COLUMN attribution_required "
        "TYPE text USING (attribution_required::text)"
    )
    op.execute("ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed DROP DEFAULT")
    op.execute(
        "ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed "
        "TYPE text USING (publication_allowed::text)"
    )
    op.execute("ALTER TABLE intake.media_asset ALTER COLUMN publication_allowed SET DEFAULT 'false'")
    op.execute(
        f"CREATE OR REPLACE VIEW intake.{_VIEW} AS "
        f"SELECT {_COLS} FROM intake.media_asset"
    )