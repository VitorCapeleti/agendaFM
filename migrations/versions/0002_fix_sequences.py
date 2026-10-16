"""fix sequences

Revision ID: 0002_fix_sequences
Revises: 0001_initial_schema
Create Date: 2026-10-15 21:15:00.000000

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '0002_fix_sequences'
down_revision = '0001_initial_schema'
branch_labels = None
depends_on = None


def upgrade() -> None:
    conn = op.get_bind()
    if conn.dialect.name == "postgresql":
        tables = [
            "roles",
            "users",
            "user_sessions",
            "clients",
            "processes",
            "calculation_types",
            "calculations",
            "calculation_history",
            "production_records",
            "production_goals",
        ]
        for table in tables:
            conn.execute(sa.text(f"""
                DO $$
                DECLARE
                    seq_name text;
                BEGIN
                    seq_name := pg_get_serial_sequence('{table}', 'id');
                    IF seq_name IS NOT NULL THEN
                        EXECUTE 'SELECT setval(' || quote_literal(seq_name) || ', COALESCE((SELECT MAX(id) FROM {table}), 1))';
                    END IF;
                END $$;
            """))


def downgrade() -> None:
    pass
