"""Initial normalized PostgreSQL schema. Immutable snapshot generated from metadata."""
from alembic import op
import sqlalchemy as sa

revision = "0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade():
    # SQL is a frozen schema snapshot; runtime model changes cannot alter this migration.
    from pathlib import Path
    schema = Path(__file__).resolve().parents[3] / "database" / "schema.sql"
    for statement in schema.read_text().split(";\n"):
        if statement.strip():
            op.execute(sa.text(statement))


def downgrade():
    from pathlib import Path
    schema = Path(__file__).resolve().parents[3] / "database" / "schema.sql"
    import re
    tables = re.findall(r"CREATE TABLE (\w+)", schema.read_text())
    for table in reversed(tables):
        op.drop_table(table)
