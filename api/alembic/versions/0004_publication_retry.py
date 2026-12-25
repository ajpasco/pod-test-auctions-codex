"""Persist retry deadlines independently of successful publications."""

import sqlalchemy as sa

from alembic import op

revision = "0004_publication_retry"
down_revision = "0003_local_invite_html"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column(
        "published_fingerprints", sa.Column("retry_at", sa.DateTime(timezone=True))
    )
    op.create_index(
        "ix_publication_pending",
        "published_fingerprints",
        ["retry_at"],
        postgresql_where=sa.text("commit_sha IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_publication_pending", table_name="published_fingerprints")
    op.drop_column("published_fingerprints", "retry_at")
