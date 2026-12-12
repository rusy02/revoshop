"""add username column to users

Revision ID: 1a5a4012c0dd
Revises: 8fbf517fdd3d
Create Date: 2026-12-12 09:11:52.822004

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "1a5a4012c0dd"
down_revision = "8fbf517fdd3d"
branch_labels = None
depends_on = None


def upgrade():
    # 1) Add the column as nullable first, so the existing rows do not break it.
    op.add_column("users", sa.Column("username", sa.String(length=50), nullable=True))

    # 2) Backfill existing rows: lowercase full_name with spaces replaced by underscores.
    op.execute("UPDATE users SET username = LOWER(REPLACE(full_name, ' ', '_'))")

    # 3) Every row has a value now, so enforce NOT NULL and UNIQUE.
    op.alter_column(
        "users", "username", existing_type=sa.String(length=50), nullable=False
    )
    op.create_unique_constraint("uq_users_username", "users", ["username"])


def downgrade():
    op.drop_constraint("uq_users_username", "users", type_="unique")
    op.drop_column("users", "username")
