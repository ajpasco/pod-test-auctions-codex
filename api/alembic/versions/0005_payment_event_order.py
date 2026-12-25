"""Keep the signed order reference while Checkout lookup is unavailable."""

import sqlalchemy as sa

from alembic import op

revision = "0005_payment_event_order"
down_revision = "0004_publication_retry"
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Older writers save the Checkout reference instead.
    op.add_column(
        "payment_events",
        sa.Column("order_id", sa.Uuid, sa.ForeignKey("orders.id")),
    )


def downgrade() -> None:
    op.drop_column("payment_events", "order_id")
