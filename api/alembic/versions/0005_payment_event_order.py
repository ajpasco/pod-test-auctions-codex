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
    # Take the DROP COLUMN lock before checking so no new receipt can slip in.
    op.execute("LOCK TABLE payment_events IN ACCESS EXCLUSIVE MODE")
    op.execute("""
        DO $$
        BEGIN
            IF EXISTS (
                SELECT 1 FROM payment_events
                WHERE processed_at IS NULL AND order_id IS NOT NULL
            ) THEN
                RAISE EXCEPTION 'Cannot drop order references for pending payments'
                    USING HINT = 'Let the worker reconcile pending payments before retrying the downgrade.';
            END IF;
        END;
        $$
    """)
    op.drop_column("payment_events", "order_id")
