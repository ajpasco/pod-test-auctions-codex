"""Baseline tables and the shared append-only trigger function."""

import sqlalchemy as sa

from alembic import op

revision = "0000_baseline"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "baseline_accounts",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column("email", sa.String(254), nullable=False, unique=True),
        sa.Column("is_admin", sa.Boolean(), nullable=False),
    )
    op.create_table(
        "baseline_records",
        sa.Column("id", sa.Uuid(), primary_key=True),
        sa.Column(
            "owner_id",
            sa.Uuid(),
            sa.ForeignKey("baseline_accounts.id"),
            nullable=False,
            unique=True,
        ),
        sa.Column("title", sa.String(120), nullable=False),
    )
    op.create_table(
        "baseline_sessions",
        sa.Column("token_hash", sa.String(64), primary_key=True),
        sa.Column(
            "account_id",
            sa.Uuid(),
            sa.ForeignKey("baseline_accounts.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.create_table(
        "baseline_mail",
        sa.Column("id", sa.String(64), primary_key=True),
        sa.Column("recipient", sa.String(254), nullable=False),
        sa.Column("subject", sa.String(120), nullable=False),
        sa.Column("body", sa.Text(), nullable=False),
    )
    op.create_table(
        "worker_heartbeats",
        sa.Column("worker", sa.String(64), primary_key=True),
        sa.Column("seen_at", sa.DateTime(timezone=True), nullable=False),
    )
    op.execute("""
        CREATE FUNCTION refuse_append_only_mutation() RETURNS trigger
        LANGUAGE plpgsql AS $$
        BEGIN
            RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
        END;
        $$
    """)


def downgrade() -> None:
    op.execute("DROP FUNCTION refuse_append_only_mutation()")
    op.drop_table("worker_heartbeats")
    op.drop_table("baseline_mail")
    op.drop_table("baseline_sessions")
    op.drop_table("baseline_records")
    op.drop_table("baseline_accounts")
