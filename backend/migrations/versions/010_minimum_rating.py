"""Persist the minimum Codeforces rating for recommendations."""

from alembic import op

revision = "010_minimum_rating"
down_revision = "009_daily_limit"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE dsa.preferences
        ADD COLUMN minimum_problem_rating integer NOT NULL DEFAULT 1200
        CHECK (minimum_problem_rating BETWEEN 0 AND 100000)""")


def downgrade():
    raise RuntimeError("Forward-only baseline; restore a tested backup for recovery.")
