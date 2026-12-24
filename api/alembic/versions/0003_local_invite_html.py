"""Retain HTML alternatives in the local sent-message inbox."""

import sqlalchemy as sa

from alembic import op

revision = "0003_local_invite_html"
down_revision = "0002_mail_delivery"
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.add_column("baseline_mail", sa.Column("html_body", sa.Text(), nullable=True))


def downgrade() -> None:
    op.drop_column("baseline_mail", "html_body")
