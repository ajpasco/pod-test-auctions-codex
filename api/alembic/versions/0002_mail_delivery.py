"""Store durable mail destinations and bounded retry state."""

import sqlalchemy as sa

from alembic import op

revision = "0002_mail_delivery"
down_revision = "0001_features"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("notifications", sa.Column("target_id", sa.Uuid()))
    op.add_column(
        "notifications",
        sa.Column(
            "next_attempt_at",
            sa.DateTime(timezone=True),
            nullable=False,
            server_default=sa.func.now(),
        ),
    )
    op.add_column("notifications", sa.Column("alerted_at", sa.DateTime(timezone=True)))
    op.create_index(
        "ix_notifications_due",
        "notifications",
        ["next_attempt_at", "id"],
        postgresql_where=sa.text("cancelled_at IS NULL AND sent_at IS NULL"),
    )


def downgrade() -> None:
    op.drop_index("ix_notifications_due", table_name="notifications")
    op.drop_column("notifications", "alerted_at")
    op.drop_column("notifications", "next_attempt_at")
    op.drop_column("notifications", "target_id")
