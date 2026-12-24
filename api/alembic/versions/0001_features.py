"""features

Revision ID: 0001_features
Revises: 0000_baseline
"""

from collections.abc import Sequence
from pathlib import Path

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

from alembic import op

revision: str = "0001_features"
down_revision: str | Sequence[str] | None = "0000_baseline"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "admin_actions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("actor_ref", sa.Uuid(), nullable=False),
        sa.Column("target_ref", sa.Uuid(), nullable=False),
        sa.Column("action", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_table(
        "payment_events",
        sa.Column("provider_event_id", sa.String(length=255), nullable=False),
        sa.Column("kind", sa.String(length=80), nullable=False),
        sa.Column("provider_payment_id", sa.String(length=255), nullable=True),
        sa.Column("provider_session_id", sa.String(length=255), nullable=True),
        sa.Column("amount_cents", sa.BigInteger(), nullable=True),
        sa.Column("currency", sa.String(length=3), nullable=True),
        sa.Column("provider_created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column(
            "received_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.PrimaryKeyConstraint("provider_event_id"),
    )
    op.create_index(
        op.f("ix_payment_events_provider_payment_id"),
        "payment_events",
        ["provider_payment_id"],
        unique=False,
    )
    op.create_table(
        "rate_limits",
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("key", sa.String(length=128), nullable=False),
        sa.Column("window_start", sa.DateTime(timezone=True), nullable=False),
        sa.Column("count", sa.Integer(), nullable=False),
        sa.CheckConstraint("count >= 0", name="ck_rate_limits_count"),
        sa.PrimaryKeyConstraint("kind", "key", "window_start"),
    )
    op.create_index(
        op.f("ix_rate_limits_window_start"),
        "rate_limits",
        ["window_start"],
        unique=False,
    )
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=True),
        sa.Column("display_name", sa.String(length=80), nullable=True),
        sa.Column("password_hash", sa.Text(), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("suspended_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("deletion_requested_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "is_admin", sa.Boolean(), server_default=sa.text("false"), nullable=False
        ),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "uq_users_display_name",
        "users",
        [sa.literal_column("lower(btrim(display_name))")],
        unique=True,
    )
    op.create_index(
        "uq_users_email",
        "users",
        [sa.literal_column("lower(btrim(email))")],
        unique=True,
    )
    op.create_table(
        "admin_action_private",
        sa.Column("action_id", sa.Uuid(), nullable=False),
        sa.Column("actor_id", sa.Uuid(), nullable=True),
        sa.Column("target_user_id", sa.Uuid(), nullable=True),
        sa.Column("reason", sa.String(length=500), nullable=True),
        sa.ForeignKeyConstraint(
            ["action_id"],
            ["admin_actions.id"],
        ),
        sa.ForeignKeyConstraint(["actor_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["target_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("action_id"),
    )
    op.create_index(
        op.f("ix_admin_action_private_actor_id"),
        "admin_action_private",
        ["actor_id"],
        unique=False,
    )
    op.create_index(
        op.f("ix_admin_action_private_target_user_id"),
        "admin_action_private",
        ["target_user_id"],
        unique=False,
    )
    op.create_table(
        "confirmation_tokens",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_confirmation_tokens_expires_at"),
        "confirmation_tokens",
        ["expires_at"],
        unique=False,
    )
    op.create_index(
        op.f("ix_confirmation_tokens_user_id"),
        "confirmation_tokens",
        ["user_id"],
        unique=False,
    )
    op.create_table(
        "deletion_handoffs",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "requested_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("next_attempt_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id"),
    )
    op.create_index(
        op.f("ix_deletion_handoffs_next_attempt_at"),
        "deletion_handoffs",
        ["next_attempt_at"],
        unique=False,
    )
    op.create_table(
        "invites",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("email", sa.String(length=254), nullable=False),
        sa.Column("invited_by", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["invited_by"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_invites_expires_at"), "invites", ["expires_at"], unique=False
    )
    op.create_index(
        op.f("ix_invites_invited_by"), "invites", ["invited_by"], unique=False
    )
    op.create_table(
        "listings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("seller_id", sa.Uuid(), nullable=True),
        sa.Column("title", sa.String(length=120), nullable=False),
        sa.Column("description", sa.Text(), nullable=False),
        sa.Column("category", sa.String(length=80), nullable=False),
        sa.Column("location", sa.String(length=120), nullable=False),
        sa.Column("condition", sa.String(length=80), nullable=False),
        sa.Column("start_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("duration_seconds", sa.Integer(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column(
            "search_vector",
            postgresql.TSVECTOR(),
            sa.Computed(
                "to_tsvector('english'::regconfig, title || ' ' || description || ' ' || category || ' ' || location)",
                persisted=True,
            ),
            nullable=True,
        ),
        sa.CheckConstraint("start_price_cents >= 0", name="ck_listings_start_price"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
    )
    op.create_index(
        "ix_listings_search",
        "listings",
        ["search_vector"],
        unique=False,
        postgresql_using="gin",
    )
    op.create_index(
        "ix_listings_seller_status", "listings", ["seller_id", "status"], unique=False
    )
    op.create_table(
        "notifications",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("event_key", sa.String(length=160), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("claimed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("sent_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("cancelled_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("provider_message_id", sa.String(length=255), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("provider_message_id"),
        sa.UniqueConstraint(
            "user_id", "kind", "event_key", name="uq_notifications_event"
        ),
    )
    op.create_index(
        "ix_notifications_dispatch",
        "notifications",
        ["created_at"],
        unique=False,
        postgresql_where=sa.text(
            "claimed_at IS NULL AND cancelled_at IS NULL AND sent_at IS NULL"
        ),
    )
    op.create_table(
        "payment_handoffs",
        sa.Column("payment_event_id", sa.String(length=255), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["payment_event_id"],
            ["payment_events.provider_event_id"],
        ),
        sa.PrimaryKeyConstraint("payment_event_id"),
    )
    op.create_index(
        op.f("ix_payment_handoffs_processed_at"),
        "payment_handoffs",
        ["processed_at"],
        unique=False,
    )
    op.create_table(
        "preferences",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("enabled", sa.Boolean(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "kind"),
    )
    op.create_table(
        "reset_tokens",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("used_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_reset_tokens_expires_at"), "reset_tokens", ["expires_at"], unique=False
    )
    op.create_index(
        op.f("ix_reset_tokens_user_id"), "reset_tokens", ["user_id"], unique=False
    )
    op.create_table(
        "sessions",
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("device", sa.String(length=160), nullable=True),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("token_hash"),
    )
    op.create_index(
        op.f("ix_sessions_expires_at"), "sessions", ["expires_at"], unique=False
    )
    op.create_index(op.f("ix_sessions_user_id"), "sessions", ["user_id"], unique=False)
    op.create_table(
        "auctions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("listing_id", sa.Uuid(), nullable=False),
        sa.Column(
            "lot_number", sa.BigInteger(), sa.Identity(always=False), nullable=False
        ),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ends_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("current_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("seller_number", sa.Integer(), nullable=False),
        sa.Column("bid_count", sa.Integer(), server_default="0", nullable=False),
        sa.Column("leader_number", sa.Integer(), nullable=True),
        sa.Column("revision", sa.BigInteger(), server_default="0", nullable=False),
        sa.Column("closed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "bid_count >= 0 AND current_price_cents >= 0", name="ck_auctions_totals"
        ),
        sa.CheckConstraint("starts_at < ends_at", name="ck_auctions_window"),
        sa.ForeignKeyConstraint(
            ["listing_id"],
            ["listings.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("listing_id"),
        sa.UniqueConstraint("lot_number"),
    )
    op.create_index(
        "ix_auctions_price_lot", "auctions", ["current_price_cents", "id"], unique=False
    )
    op.create_index(
        "ix_auctions_status_end", "auctions", ["status", "ends_at"], unique=False
    )
    op.create_index(
        "ix_auctions_status_start", "auctions", ["status", "starts_at"], unique=False
    )
    op.create_table(
        "listing_photos",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("listing_id", sa.Uuid(), nullable=False),
        sa.Column("position", sa.Integer(), nullable=False),
        sa.Column("state", sa.String(length=24), nullable=False),
        sa.Column("original_key", sa.Text(), nullable=True),
        sa.Column("public_key", sa.Text(), nullable=True),
        sa.CheckConstraint("position >= 0", name="ck_listing_photos_position"),
        sa.ForeignKeyConstraint(["listing_id"], ["listings.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "listing_id", "position", name="uq_listing_photos_position"
        ),
        sa.UniqueConstraint("original_key"),
        sa.UniqueConstraint("public_key"),
    )
    op.create_table(
        "auction_bidders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column("bidder_number", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "auction_id", "bidder_number", name="uq_auction_bidders_number"
        ),
        sa.UniqueConstraint("auction_id", "user_id", name="uq_auction_bidders_user"),
    )
    op.create_index(
        "ix_auction_bidders_user",
        "auction_bidders",
        ["user_id", "auction_id"],
        unique=False,
    )
    op.create_table(
        "auction_handoffs",
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.Column("processed_at", sa.DateTime(timezone=True), nullable=True),
        sa.CheckConstraint(
            "kind IN ('close', 'cancel')", name="ck_auction_handoffs_kind"
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.PrimaryKeyConstraint("auction_id"),
    )
    op.create_index(
        op.f("ix_auction_handoffs_processed_at"),
        "auction_handoffs",
        ["processed_at"],
        unique=False,
    )
    op.create_table(
        "log_entries",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("occurred_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("kind", sa.String(length=40), nullable=False),
        sa.Column("payload", postgresql.JSONB(astext_type=sa.Text()), nullable=False),
        sa.Column("previous_fingerprint", sa.String(length=64), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.CheckConstraint("sequence > 0", name="ck_log_entries_sequence"),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("auction_id", "sequence", name="uq_log_entries_sequence"),
    )
    op.create_table(
        "orders",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("buyer_id", sa.Uuid(), nullable=True),
        sa.Column("seller_id", sa.Uuid(), nullable=True),
        sa.Column("final_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("fee_cents", sa.BigInteger(), nullable=False),
        sa.Column("seller_amount_cents", sa.BigInteger(), nullable=False),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("available_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("due_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("paid_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "available_at = date_trunc('second', available_at) AND due_at = available_at + interval '48 hours'",
            name="ck_orders_window",
        ),
        sa.CheckConstraint(
            "final_price_cents >= 0 AND fee_cents >= 0 AND seller_amount_cents >= 0 AND final_price_cents = fee_cents + seller_amount_cents",
            name="ck_orders_amounts",
        ),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.ForeignKeyConstraint(["buyer_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["seller_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("auction_id"),
    )
    op.create_index(
        "ix_orders_buyer_status", "orders", ["buyer_id", "status"], unique=False
    )
    op.create_index(
        "ix_orders_seller_status", "orders", ["seller_id", "status"], unique=False
    )
    op.create_index(
        "ix_orders_status_due", "orders", ["status", "due_at"], unique=False
    )
    op.create_table(
        "published_fingerprints",
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("fingerprint", sa.String(length=64), nullable=False),
        sa.Column("commit_sha", sa.String(length=64), nullable=True),
        sa.Column("published_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["auction_id"],
            ["auctions.id"],
        ),
        sa.PrimaryKeyConstraint("auction_id"),
    )
    op.create_table(
        "watches",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(["auction_id"], ["auctions.id"], ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "auction_id"),
    )
    op.create_index(
        op.f("ix_watches_auction_id"), "watches", ["auction_id"], unique=False
    )
    op.create_table(
        "auction_standings",
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("bidder_number", sa.Integer(), nullable=False),
        sa.Column("maximum_cents", sa.BigInteger(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["auction_id", "bidder_number"],
            ["auction_bidders.auction_id", "auction_bidders.bidder_number"],
            name="fk_auction_standings_bidder",
        ),
        sa.PrimaryKeyConstraint("auction_id", "bidder_number"),
    )
    op.create_index(
        "ix_auction_standings_rank",
        "auction_standings",
        ["auction_id", sa.literal_column("maximum_cents DESC"), "sequence"],
        unique=False,
    )
    op.create_table(
        "bids",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("auction_id", sa.Uuid(), nullable=False),
        sa.Column("bidder_number", sa.Integer(), nullable=False),
        sa.Column("sequence", sa.BigInteger(), nullable=False),
        sa.Column("client_token", sa.Uuid(), nullable=False),
        sa.Column("maximum_cents", sa.BigInteger(), nullable=False),
        sa.Column("accepted_price_cents", sa.BigInteger(), nullable=False),
        sa.Column("accepted_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("end_at_acceptance", sa.DateTime(timezone=True), nullable=False),
        sa.Column("lead_at_acceptance", sa.Boolean(), nullable=False),
        sa.CheckConstraint(
            "sequence > 0 AND maximum_cents BETWEEN 1 AND 100000000",
            name="ck_bids_input",
        ),
        sa.ForeignKeyConstraint(
            ["auction_id", "bidder_number"],
            ["auction_bidders.auction_id", "auction_bidders.bidder_number"],
            name="fk_bids_auction_bidder",
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "auction_id", "bidder_number", "client_token", name="uq_bids_retry"
        ),
        sa.UniqueConstraint("auction_id", "sequence", name="uq_bids_sequence"),
    )
    op.create_table(
        "checkout_sessions",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("attempt", sa.Integer(), nullable=False),
        sa.Column("idempotency_key", sa.Uuid(), nullable=False),
        sa.Column("provider_session_id", sa.String(length=255), nullable=True),
        sa.Column("provider_payment_id", sa.String(length=255), nullable=True),
        sa.Column("status", sa.String(length=24), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("idempotency_key"),
        sa.UniqueConstraint("order_id", "attempt", name="uq_checkout_sessions_attempt"),
        sa.UniqueConstraint("provider_payment_id"),
        sa.UniqueConstraint("provider_session_id"),
    )
    op.create_index(
        "uq_checkout_sessions_active",
        "checkout_sessions",
        ["order_id"],
        unique=True,
        postgresql_where=sa.text("status IN ('creating', 'open', 'uncertain')"),
    )
    op.create_table(
        "ratings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("rater_role", sa.String(length=8), nullable=False),
        sa.Column("rater_id", sa.Uuid(), nullable=True),
        sa.Column("rated_user_id", sa.Uuid(), nullable=True),
        sa.Column("stars", sa.SmallInteger(), nullable=False),
        sa.Column("comment", sa.String(length=500), nullable=True),
        sa.Column("removed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.CheckConstraint(
            "rater_role IN ('buyer', 'seller') AND stars BETWEEN 1 AND 5",
            name="ck_ratings_input",
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
        ),
        sa.ForeignKeyConstraint(["rated_user_id"], ["users.id"], ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["rater_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("order_id", "rater_role", name="uq_ratings_party"),
    )
    op.create_index(
        "ix_ratings_profile_recent",
        "ratings",
        ["rated_user_id", "removed_at", "created_at"],
        unique=False,
    )
    op.create_index(op.f("ix_ratings_rater_id"), "ratings", ["rater_id"], unique=False)
    op.create_table(
        "settlements",
        sa.Column("order_id", sa.Uuid(), nullable=False),
        sa.Column("provider_event_id", sa.String(length=255), nullable=False),
        sa.Column("provider_payment_id", sa.String(length=255), nullable=False),
        sa.Column(
            "settled_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["order_id"],
            ["orders.id"],
        ),
        sa.ForeignKeyConstraint(
            ["provider_event_id"],
            ["payment_events.provider_event_id"],
        ),
        sa.PrimaryKeyConstraint("order_id"),
        sa.UniqueConstraint("provider_event_id"),
        sa.UniqueConstraint("provider_payment_id"),
    )
    op.create_table(
        "bid_seals",
        sa.Column("bid_id", sa.Uuid(), nullable=False),
        sa.Column("commitment", sa.String(length=64), nullable=False),
        sa.Column("encrypted_salt", sa.LargeBinary(), nullable=False),
        sa.Column("revealed_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(
            ["bid_id"],
            ["bids.id"],
        ),
        sa.PrimaryKeyConstraint("bid_id"),
    )
    op.create_table(
        "receipts",
        sa.Column("bid_id", sa.Uuid(), nullable=False),
        sa.Column("code", sa.String(length=48), nullable=False),
        sa.Column("user_id", sa.Uuid(), nullable=True),
        sa.Column(
            "created_at",
            sa.DateTime(timezone=True),
            server_default=sa.text("now()"),
            nullable=False,
        ),
        sa.ForeignKeyConstraint(
            ["bid_id"],
            ["bids.id"],
        ),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("bid_id"),
    )
    op.create_index(op.f("ix_receipts_code"), "receipts", ["code"], unique=False)
    op.create_index(
        "ix_receipts_user_created", "receipts", ["user_id", "created_at"], unique=False
    )

    for table in ("bids", "log_entries", "admin_actions"):
        op.execute(
            f"CREATE TRIGGER refuse_mutation BEFORE UPDATE OR DELETE OR TRUNCATE ON {table} "
            "FOR EACH STATEMENT EXECUTE FUNCTION refuse_append_only_mutation()"
        )

    # Freeze the queue DDL so a dependency upgrade cannot change an applied revision.
    op.execute(
        Path(__file__).with_name("0001_procrastinate.sql").read_text(encoding="utf-8")
    )


def downgrade() -> None:
    op.execute(
        "DROP TABLE procrastinate_periodic_defers, procrastinate_events, procrastinate_jobs, procrastinate_workers CASCADE"
    )
    for function in (
        "defer_jobs_v1",
        "defer_periodic_job_v2",
        "fetch_job_v2",
        "finish_job_v1",
        "cancel_job_v1",
        "retry_job_v1",
        "retry_job_v2",
        "notify_queue_job_inserted_v1",
        "notify_queue_abort_job_v1",
        "trigger_function_status_events_insert_v1",
        "trigger_function_status_events_update_v1",
        "trigger_function_scheduled_events_v1",
        "trigger_abort_requested_events_procedure_v1",
        "unlink_periodic_defers_v1",
        "register_worker_v1",
        "unregister_worker_v1",
        "update_heartbeat_v1",
        "prune_stalled_workers_v1",
    ):
        op.execute(f"DROP FUNCTION IF EXISTS procrastinate_{function}")
    op.execute(
        "DROP TYPE procrastinate_job_to_defer_v1, procrastinate_job_event_type, procrastinate_job_status"
    )

    op.drop_index("ix_receipts_user_created", table_name="receipts")
    op.drop_index(op.f("ix_receipts_code"), table_name="receipts")
    op.drop_table("receipts")
    op.drop_table("bid_seals")
    op.drop_table("settlements")
    op.drop_index(op.f("ix_ratings_rater_id"), table_name="ratings")
    op.drop_index("ix_ratings_profile_recent", table_name="ratings")
    op.drop_table("ratings")
    op.drop_index(
        "uq_checkout_sessions_active",
        table_name="checkout_sessions",
        postgresql_where=sa.text("status IN ('creating', 'open', 'uncertain')"),
    )
    op.drop_table("checkout_sessions")
    op.drop_table("bids")
    op.drop_index("ix_auction_standings_rank", table_name="auction_standings")
    op.drop_table("auction_standings")
    op.drop_index(op.f("ix_watches_auction_id"), table_name="watches")
    op.drop_table("watches")
    op.drop_table("published_fingerprints")
    op.drop_index("ix_orders_status_due", table_name="orders")
    op.drop_index("ix_orders_seller_status", table_name="orders")
    op.drop_index("ix_orders_buyer_status", table_name="orders")
    op.drop_table("orders")
    op.drop_table("log_entries")
    op.drop_index(
        op.f("ix_auction_handoffs_processed_at"), table_name="auction_handoffs"
    )
    op.drop_table("auction_handoffs")
    op.drop_index("ix_auction_bidders_user", table_name="auction_bidders")
    op.drop_table("auction_bidders")
    op.drop_table("listing_photos")
    op.drop_index("ix_auctions_status_start", table_name="auctions")
    op.drop_index("ix_auctions_status_end", table_name="auctions")
    op.drop_index("ix_auctions_price_lot", table_name="auctions")
    op.drop_table("auctions")
    op.drop_index(op.f("ix_sessions_user_id"), table_name="sessions")
    op.drop_index(op.f("ix_sessions_expires_at"), table_name="sessions")
    op.drop_table("sessions")
    op.drop_index(op.f("ix_reset_tokens_user_id"), table_name="reset_tokens")
    op.drop_index(op.f("ix_reset_tokens_expires_at"), table_name="reset_tokens")
    op.drop_table("reset_tokens")
    op.drop_table("preferences")
    op.drop_index(
        op.f("ix_payment_handoffs_processed_at"), table_name="payment_handoffs"
    )
    op.drop_table("payment_handoffs")
    op.drop_index(
        "ix_notifications_dispatch",
        table_name="notifications",
        postgresql_where=sa.text(
            "claimed_at IS NULL AND cancelled_at IS NULL AND sent_at IS NULL"
        ),
    )
    op.drop_table("notifications")
    op.drop_index("ix_listings_seller_status", table_name="listings")
    op.drop_index("ix_listings_search", table_name="listings", postgresql_using="gin")
    op.drop_table("listings")
    op.drop_index(op.f("ix_invites_invited_by"), table_name="invites")
    op.drop_index(op.f("ix_invites_expires_at"), table_name="invites")
    op.drop_table("invites")
    op.drop_index(
        op.f("ix_deletion_handoffs_next_attempt_at"), table_name="deletion_handoffs"
    )
    op.drop_table("deletion_handoffs")
    op.drop_index(
        op.f("ix_confirmation_tokens_user_id"), table_name="confirmation_tokens"
    )
    op.drop_index(
        op.f("ix_confirmation_tokens_expires_at"), table_name="confirmation_tokens"
    )
    op.drop_table("confirmation_tokens")
    op.drop_index(
        op.f("ix_admin_action_private_target_user_id"),
        table_name="admin_action_private",
    )
    op.drop_index(
        op.f("ix_admin_action_private_actor_id"), table_name="admin_action_private"
    )
    op.drop_table("admin_action_private")
    op.drop_index("uq_users_email", table_name="users")
    op.drop_index("uq_users_display_name", table_name="users")
    op.drop_table("users")
    op.drop_index(op.f("ix_rate_limits_window_start"), table_name="rate_limits")
    op.drop_table("rate_limits")
    op.drop_index(
        op.f("ix_payment_events_provider_payment_id"), table_name="payment_events"
    )
    op.drop_table("payment_events")
    op.drop_table("admin_actions")
