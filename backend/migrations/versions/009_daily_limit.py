"""Persist the learner's configurable daily review limit."""

from alembic import op

revision = "009_daily_limit"
down_revision = "008_backlog"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE dsa.preferences
        ADD COLUMN daily_review_limit integer NOT NULL DEFAULT 8
        CHECK (daily_review_limit BETWEEN 1 AND 50)""")


def downgrade():
    raise RuntimeError("Forward-only baseline; restore a tested backup for recovery.")
