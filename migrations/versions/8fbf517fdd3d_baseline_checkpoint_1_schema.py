"""baseline checkpoint 1 schema

Revision ID: 8fbf517fdd3d
Revises:
Create Date: 2026-12-12 08:56:46.348505

"""

from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = "8fbf517fdd3d"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # Baseline: tables and data already exist from sql/schema.sql and sql/seed.sql.
    pass


def downgrade():
    pass
