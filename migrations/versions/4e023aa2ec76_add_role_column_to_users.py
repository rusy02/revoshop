"""add role column to users

Revision ID: 4e023aa2ec76
Revises: 1a5a4012c0dd
Create Date: 2026-12-12 09:44:16.124571

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "4e023aa2ec76"
down_revision = "1a5a4012c0dd"
branch_labels = None
depends_on = None


def upgrade():
    # Existing rows automatically receive the default value 'customer'.
    op.add_column(
        "users",
        sa.Column(
            "role", sa.String(length=20), server_default="customer", nullable=False
        ),
    )
    op.create_check_constraint(
        "chk_users_role", "users", "role IN ('customer', 'admin')"
    )


def downgrade():
    op.drop_constraint("chk_users_role", "users", type_="check")
    op.drop_column("users", "role")
