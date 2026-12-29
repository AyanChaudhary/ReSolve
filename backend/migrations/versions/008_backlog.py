"""Persist backlog tuning and the selection reason for each review."""

from alembic import op

revision = "008_backlog"
down_revision = "007_mastery"
branch_labels = None
depends_on = None


def upgrade():
    op.execute("""ALTER TABLE dsa.preferences
        ADD COLUMN struggle_weight integer NOT NULL DEFAULT 40 CHECK (struggle_weight BETWEEN 0 AND 100),
        ADD COLUMN topic_weight integer NOT NULL DEFAULT 35 CHECK (topic_weight BETWEEN 0 AND 100),
        ADD COLUMN difficulty_weight integer NOT NULL DEFAULT 25 CHECK (difficulty_weight BETWEEN 0 AND 100),
        ADD CONSTRAINT positive_weights CHECK (struggle_weight + topic_weight + difficulty_weight > 0)""")
    op.execute("""ALTER TABLE dsa.review_sessions ADD COLUMN backlog_slot text
        CHECK (backlog_slot IN ('priority','urgency','coverage'))""")


def downgrade():
    raise RuntimeError("Forward-only baseline; restore a tested backup for recovery.")
