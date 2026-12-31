"""Detach invitations instead of revoking them when their issuer is erased."""

from alembic import op

revision = "0006_final_check_invite"
down_revision = "0005_payment_event_order"
branch_labels = None
depends_on = None

FK = "invites_invited_by_fkey"


def upgrade() -> None:
    op.drop_constraint(FK, "invites", type_="foreignkey")
    op.alter_column("invites", "invited_by", nullable=True)
    op.create_foreign_key(
        FK, "invites", "users", ["invited_by"], ["id"], ondelete="SET NULL"
    )


def downgrade() -> None:
    op.drop_constraint(FK, "invites", type_="foreignkey")
    # The old schema requires an issuer. Use one anonymous, login-less row
    # only if needed. The nil UUID is reserved for first-admin enrollment.
    op.execute("""
        WITH anonymous AS (
            INSERT INTO users (id)
            SELECT gen_random_uuid()
            WHERE EXISTS (SELECT 1 FROM invites WHERE invited_by IS NULL)
            RETURNING id
        )
        UPDATE invites SET invited_by = anonymous.id
        FROM anonymous WHERE invited_by IS NULL
    """)
    op.alter_column("invites", "invited_by", nullable=False)
    op.create_foreign_key(
        FK, "invites", "users", ["invited_by"], ["id"], ondelete="CASCADE"
    )
