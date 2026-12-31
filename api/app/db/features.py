"""Durable feature tables. Public evidence refers to lot-scoped bidder numbers."""

from datetime import datetime
from typing import Any

import sqlalchemy as sa
from sqlalchemy.dialects import postgresql as pg

from app.db.models import Base

metadata = Base.metadata
timestamp = sa.DateTime(timezone=True)


def identifier() -> sa.Column[object]:
    return sa.Column("id", sa.Uuid, primary_key=True)


def required[Value](
    name: str,
    kind: sa.types.TypeEngine[Value] | type[sa.types.TypeEngine[Value]],
    *,
    index: bool = False,
    unique: bool = False,
    server_default: str | sa.sql.elements.ColumnElement[bool] | None = None,
) -> sa.Column[Value]:
    return sa.Column(
        name,
        kind,
        nullable=False,
        index=index,
        unique=unique,
        server_default=server_default,
    )


def created(name: str = "created_at") -> sa.Column[datetime]:
    return sa.Column(name, timestamp, nullable=False, server_default=sa.func.now())


def link(
    name: str,
    target: str,
    *,
    primary: bool = False,
    delete: str | None = None,
    index: bool = False,
    unique: bool = False,
) -> sa.Column[object]:
    return sa.Column(
        name,
        sa.ForeignKey(target, ondelete=delete),
        primary_key=primary,
        index=index,
        unique=unique,
        nullable=delete == "SET NULL",
    )


users = sa.Table(
    "users",
    metadata,
    identifier(),
    sa.Column("email", sa.String(254)),
    sa.Column("display_name", sa.String(80)),
    sa.Column("password_hash", sa.Text),
    sa.Column("confirmed_at", timestamp),
    sa.Column("suspended_at", timestamp),
    sa.Column("deletion_requested_at", timestamp),
    created(),
    required("is_admin", sa.Boolean, server_default=sa.false()),
)
sa.Index("uq_users_email", sa.func.lower(sa.func.btrim(users.c.email)), unique=True)
sa.Index(
    "uq_users_display_name",
    sa.func.lower(sa.func.btrim(users.c.display_name)),
    unique=True,
)


def token_table(name: str, *columns: sa.Column[Any]) -> sa.Table:
    return sa.Table(
        name,
        metadata,
        sa.Column("token_hash", sa.String(64), primary_key=True),
        *columns,
        created(),
        required("expires_at", timestamp, index=True),
        sa.Column("used_at", timestamp),
    )


invites = token_table(
    "invites",
    required("email", sa.String(254)),
    link("invited_by", "users.id", delete="SET NULL", index=True),
)
confirmation_tokens = token_table(
    "confirmation_tokens", link("user_id", "users.id", delete="CASCADE", index=True)
)
reset_tokens = token_table(
    "reset_tokens", link("user_id", "users.id", delete="CASCADE", index=True)
)
sessions = sa.Table(
    "sessions",
    metadata,
    sa.Column("token_hash", sa.String(64), primary_key=True),
    link("user_id", "users.id", delete="CASCADE", index=True),
    created(),
    required("expires_at", timestamp, index=True),
    sa.Column("device", sa.String(160)),
    sa.Column("revoked_at", timestamp),
)
rate_limits = sa.Table(
    "rate_limits",
    metadata,
    sa.Column("kind", sa.String(40), primary_key=True),
    sa.Column("key", sa.String(128), primary_key=True),
    sa.Column("window_start", timestamp, primary_key=True, index=True),
    required("count", sa.Integer),
    sa.CheckConstraint("count >= 0", name="ck_rate_limits_count"),
)
preferences = sa.Table(
    "preferences",
    metadata,
    link("user_id", "users.id", primary=True, delete="CASCADE"),
    sa.Column("kind", sa.String(40), primary_key=True),
    required("enabled", sa.Boolean),
)
listings = sa.Table(
    "listings",
    metadata,
    identifier(),
    link("seller_id", "users.id", delete="SET NULL"),
    required("title", sa.String(120)),
    required("description", sa.Text),
    required("category", sa.String(80)),
    required("location", sa.String(120)),
    required("condition", sa.String(80)),
    required("start_price_cents", sa.BigInteger),
    required("status", sa.String(24)),
    sa.Column("starts_at", timestamp),
    sa.Column("duration_seconds", sa.Integer),
    created(),
    sa.Column(
        "search_vector",
        pg.TSVECTOR,
        sa.Computed(
            "to_tsvector('english'::regconfig, title || ' ' || description || ' ' || category || ' ' || location)",
            persisted=True,
        ),
    ),
    sa.CheckConstraint("start_price_cents >= 0", name="ck_listings_start_price"),
    sa.Index("ix_listings_search", "search_vector", postgresql_using="gin"),
    sa.Index("ix_listings_seller_status", "seller_id", "status"),
)
listing_photos = sa.Table(
    "listing_photos",
    metadata,
    identifier(),
    link("listing_id", "listings.id", delete="CASCADE"),
    required("position", sa.Integer),
    required("state", sa.String(24)),
    sa.Column("original_key", sa.Text, unique=True),
    sa.Column("public_key", sa.Text, unique=True),
    sa.UniqueConstraint("listing_id", "position", name="uq_listing_photos_position"),
    sa.CheckConstraint("position >= 0", name="ck_listing_photos_position"),
)
auctions = sa.Table(
    "auctions",
    metadata,
    identifier(),
    link("listing_id", "listings.id", unique=True),
    sa.Column("lot_number", sa.BigInteger, sa.Identity(), nullable=False, unique=True),
    required("status", sa.String(24)),
    required("starts_at", timestamp),
    required("ends_at", timestamp),
    required("current_price_cents", sa.BigInteger),
    required("seller_number", sa.Integer),
    required("bid_count", sa.Integer, server_default="0"),
    sa.Column("leader_number", sa.Integer),
    required("revision", sa.BigInteger, server_default="0"),
    sa.Column("closed_at", timestamp),
    sa.CheckConstraint("starts_at < ends_at", name="ck_auctions_window"),
    sa.CheckConstraint(
        "bid_count >= 0 AND current_price_cents >= 0", name="ck_auctions_totals"
    ),
    sa.Index("ix_auctions_status_end", "status", "ends_at"),
    sa.Index("ix_auctions_status_start", "status", "starts_at"),
    sa.Index("ix_auctions_price_lot", "current_price_cents", "id"),
)
watches = sa.Table(
    "watches",
    metadata,
    link("user_id", "users.id", primary=True, delete="CASCADE"),
    link("auction_id", "auctions.id", primary=True, delete="CASCADE", index=True),
    created(),
)
auction_bidders = sa.Table(
    "auction_bidders",
    metadata,
    identifier(),
    link("auction_id", "auctions.id"),
    link("user_id", "users.id", delete="SET NULL"),
    required("bidder_number", sa.Integer),
    sa.UniqueConstraint(
        "auction_id", "bidder_number", name="uq_auction_bidders_number"
    ),
    sa.UniqueConstraint("auction_id", "user_id", name="uq_auction_bidders_user"),
    sa.Index("ix_auction_bidders_user", "user_id", "auction_id"),
)


def bidder_key(name: str) -> sa.ForeignKeyConstraint:
    return sa.ForeignKeyConstraint(
        ["auction_id", "bidder_number"],
        ["auction_bidders.auction_id", "auction_bidders.bidder_number"],
        name=name,
    )


auction_standings = sa.Table(
    "auction_standings",
    metadata,
    sa.Column("auction_id", sa.Uuid, primary_key=True),
    sa.Column("bidder_number", sa.Integer, primary_key=True),
    required("maximum_cents", sa.BigInteger),
    required("sequence", sa.BigInteger),
    bidder_key("fk_auction_standings_bidder"),
    sa.Index(
        "ix_auction_standings_rank",
        "auction_id",
        sa.text("maximum_cents DESC"),
        "sequence",
    ),
)
bids = sa.Table(
    "bids",
    metadata,
    identifier(),
    required("auction_id", sa.Uuid),
    required("bidder_number", sa.Integer),
    required("sequence", sa.BigInteger),
    required("client_token", sa.Uuid),
    required("maximum_cents", sa.BigInteger),
    required("accepted_price_cents", sa.BigInteger),
    required("accepted_at", timestamp),
    required("end_at_acceptance", timestamp),
    required("lead_at_acceptance", sa.Boolean),
    bidder_key("fk_bids_auction_bidder"),
    sa.UniqueConstraint("auction_id", "sequence", name="uq_bids_sequence"),
    sa.UniqueConstraint(
        "auction_id", "bidder_number", "client_token", name="uq_bids_retry"
    ),
    sa.CheckConstraint(
        "sequence > 0 AND maximum_cents BETWEEN 1 AND 100000000", name="ck_bids_input"
    ),
)
bid_seals = sa.Table(
    "bid_seals",
    metadata,
    link("bid_id", "bids.id", primary=True),
    required("commitment", sa.String(64)),
    required("encrypted_salt", sa.LargeBinary),
    sa.Column("revealed_at", timestamp),
)
receipts = sa.Table(
    "receipts",
    metadata,
    link("bid_id", "bids.id", primary=True),
    required("code", sa.String(48), index=True),
    link("user_id", "users.id", delete="SET NULL"),
    created(),
    sa.Index("ix_receipts_user_created", "user_id", "created_at"),
)
log_entries = sa.Table(
    "log_entries",
    metadata,
    identifier(),
    link("auction_id", "auctions.id"),
    required("sequence", sa.BigInteger),
    required("occurred_at", timestamp),
    required("kind", sa.String(40)),
    required("payload", pg.JSONB),
    required("previous_fingerprint", sa.String(64)),
    required("fingerprint", sa.String(64)),
    sa.UniqueConstraint("auction_id", "sequence", name="uq_log_entries_sequence"),
    sa.CheckConstraint("sequence > 0", name="ck_log_entries_sequence"),
)
orders = sa.Table(
    "orders",
    metadata,
    identifier(),
    link("auction_id", "auctions.id", unique=True),
    link("buyer_id", "users.id", delete="SET NULL"),
    link("seller_id", "users.id", delete="SET NULL"),
    required("final_price_cents", sa.BigInteger),
    required("fee_cents", sa.BigInteger),
    required("seller_amount_cents", sa.BigInteger),
    required("status", sa.String(24)),
    required("available_at", timestamp),
    required("due_at", timestamp),
    sa.Column("paid_at", timestamp),
    created(),
    sa.CheckConstraint(
        "available_at = date_trunc('second', available_at) AND due_at = available_at + interval '48 hours'",
        name="ck_orders_window",
    ),
    sa.CheckConstraint(
        "final_price_cents >= 0 AND fee_cents >= 0 AND seller_amount_cents >= 0 AND final_price_cents = fee_cents + seller_amount_cents",
        name="ck_orders_amounts",
    ),
    sa.Index("ix_orders_buyer_status", "buyer_id", "status"),
    sa.Index("ix_orders_seller_status", "seller_id", "status"),
    sa.Index("ix_orders_status_due", "status", "due_at"),
)
checkout_sessions = sa.Table(
    "checkout_sessions",
    metadata,
    identifier(),
    link("order_id", "orders.id"),
    required("attempt", sa.Integer),
    required("idempotency_key", sa.Uuid, unique=True),
    sa.Column("provider_session_id", sa.String(255), unique=True),
    sa.Column("provider_payment_id", sa.String(255), unique=True),
    required("status", sa.String(24)),
    sa.Column("expires_at", timestamp),
    created(),
    sa.UniqueConstraint("order_id", "attempt", name="uq_checkout_sessions_attempt"),
    sa.Index(
        "uq_checkout_sessions_active",
        "order_id",
        unique=True,
        postgresql_where=sa.text("status IN ('creating', 'open', 'uncertain')"),
    ),
)
payment_events = sa.Table(
    "payment_events",
    metadata,
    sa.Column("provider_event_id", sa.String(255), primary_key=True),
    sa.Column("order_id", sa.ForeignKey("orders.id")),
    required("kind", sa.String(80)),
    sa.Column("provider_payment_id", sa.String(255), index=True),
    sa.Column("provider_session_id", sa.String(255)),
    sa.Column("amount_cents", sa.BigInteger),
    sa.Column("currency", sa.String(3)),
    required("provider_created_at", timestamp),
    created("received_at"),
    sa.Column("processed_at", timestamp),
)
settlements = sa.Table(
    "settlements",
    metadata,
    link("order_id", "orders.id", primary=True),
    link("provider_event_id", "payment_events.provider_event_id", unique=True),
    required("provider_payment_id", sa.String(255), unique=True),
    created("settled_at"),
)
ratings = sa.Table(
    "ratings",
    metadata,
    identifier(),
    link("order_id", "orders.id"),
    required("rater_role", sa.String(8)),
    link("rater_id", "users.id", delete="SET NULL", index=True),
    link("rated_user_id", "users.id", delete="SET NULL"),
    required("stars", sa.SmallInteger),
    sa.Column("comment", sa.String(500)),
    sa.Column("removed_at", timestamp),
    created(),
    sa.UniqueConstraint("order_id", "rater_role", name="uq_ratings_party"),
    sa.CheckConstraint(
        "rater_role IN ('buyer', 'seller') AND stars BETWEEN 1 AND 5",
        name="ck_ratings_input",
    ),
    sa.Index("ix_ratings_profile_recent", "rated_user_id", "removed_at", "created_at"),
)
admin_actions = sa.Table(
    "admin_actions",
    metadata,
    identifier(),
    required("actor_ref", sa.Uuid),
    required("target_ref", sa.Uuid),
    required("action", sa.String(40)),
    created(),
)
admin_action_private = sa.Table(
    "admin_action_private",
    metadata,
    link("action_id", "admin_actions.id", primary=True),
    link("actor_id", "users.id", delete="SET NULL", index=True),
    link("target_user_id", "users.id", delete="SET NULL", index=True),
    sa.Column("reason", sa.String(500)),
)
notifications = sa.Table(
    "notifications",
    metadata,
    identifier(),
    link("user_id", "users.id", delete="CASCADE"),
    required("kind", sa.String(40)),
    required("event_key", sa.String(160)),
    created(),
    sa.Column("target_id", sa.Uuid),
    created("next_attempt_at"),
    sa.Column("claimed_at", timestamp),
    sa.Column("alerted_at", timestamp),
    sa.Column("sent_at", timestamp),
    sa.Column("cancelled_at", timestamp),
    sa.Column("provider_message_id", sa.String(255), unique=True),
    sa.UniqueConstraint("user_id", "kind", "event_key", name="uq_notifications_event"),
    sa.Index(
        "ix_notifications_due",
        "next_attempt_at",
        "id",
        postgresql_where=sa.text("cancelled_at IS NULL AND sent_at IS NULL"),
    ),
    sa.Index(
        "ix_notifications_dispatch",
        "created_at",
        postgresql_where=sa.text(
            "claimed_at IS NULL AND cancelled_at IS NULL AND sent_at IS NULL"
        ),
    ),
)
published_fingerprints = sa.Table(
    "published_fingerprints",
    metadata,
    link("auction_id", "auctions.id", primary=True),
    required("fingerprint", sa.String(64)),
    sa.Column("commit_sha", sa.String(64)),
    sa.Column("published_at", timestamp),
    sa.Column("retry_at", timestamp),
    sa.Index(
        "ix_publication_pending",
        "retry_at",
        postgresql_where=sa.text("commit_sha IS NULL"),
    ),
)
auction_handoffs = sa.Table(
    "auction_handoffs",
    metadata,
    link("auction_id", "auctions.id", primary=True),
    required("kind", sa.String(40)),
    created(),
    sa.Column("processed_at", timestamp, index=True),
    sa.CheckConstraint("kind IN ('close', 'cancel')", name="ck_auction_handoffs_kind"),
)
payment_handoffs = sa.Table(
    "payment_handoffs",
    metadata,
    link("payment_event_id", "payment_events.provider_event_id", primary=True),
    created(),
    sa.Column("processed_at", timestamp, index=True),
)
deletion_handoffs = sa.Table(
    "deletion_handoffs",
    metadata,
    link("user_id", "users.id", primary=True, delete="CASCADE"),
    created("requested_at"),
    required("next_attempt_at", timestamp, index=True),
)
