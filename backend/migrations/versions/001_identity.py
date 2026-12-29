"""Apply 001 identity."""

from pathlib import Path
from alembic import op

revision = '001_identity'
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    sql = Path(__file__).resolve().parents[1] / "sql" / "001_identity.sql"
    # Use the existing Alembic transaction. PostgreSQL function bodies contain
    # percent tokens, so execute the trusted script without bind parameters.
    with op.get_bind().connection.driver_connection.cursor() as cursor:
        cursor.execute(sql.read_text(encoding="utf-8"), prepare=False)


def downgrade():
    raise RuntimeError("Forward-only baseline; restore a tested backup for recovery.")
