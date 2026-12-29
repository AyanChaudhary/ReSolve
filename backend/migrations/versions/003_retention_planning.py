"""Apply 003 retention planning."""

from pathlib import Path
from alembic import op

revision = '003_retention_planning'
down_revision = '002_library'
branch_labels = None
depends_on = None


def upgrade():
    sql = Path(__file__).resolve().parents[1] / "sql" / "003_retention_planning.sql"
    # Use the existing Alembic transaction. PostgreSQL function bodies contain
    # percent tokens, so execute the trusted script without bind parameters.
    with op.get_bind().connection.driver_connection.cursor() as cursor:
        cursor.execute(sql.read_text(encoding="utf-8"), prepare=False)


def downgrade():
    raise RuntimeError("Forward-only baseline; restore a tested backup for recovery.")
