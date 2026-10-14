"""initial_schema

Revision ID: 0001_initial_schema
Revises:
Create Date: 2026-10-14 20:30:00.000000

"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa

revision: str = "0001_initial_schema"
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    # 1. roles
    roles_table = op.create_table(
        "roles",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("code", sa.String(length=30), nullable=False),
        sa.Column("name", sa.String(length=50), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_roles")),
        sa.UniqueConstraint("code", name=op.f("uq_roles_code")),
    )
    op.create_index(op.f("ix_roles_code"), "roles", ["code"], unique=True)

    # Inserção inicial de roles
    op.bulk_insert(
        roles_table,
        [
            {"id": 1, "code": "ADMIN", "name": "Administrador"},
            {"id": 2, "code": "COORDENADOR", "name": "Coordenador"},
            {"id": 3, "code": "CALCULISTA", "name": "Calculista"},
            {"id": 4, "code": "REVISOR", "name": "Revisor"},
        ],
    )

    # 2. users
    op.create_table(
        "users",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=150), nullable=False),
        sa.Column("email", sa.String(length=255), nullable=False),
        sa.Column("password_hash", sa.String(length=255), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_users")),
        sa.UniqueConstraint("email", name=op.f("uq_users_email")),
    )
    op.create_index(op.f("ix_users_email"), "users", ["email"], unique=True)

    # 3. user_roles
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("role_id", sa.Integer(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], name=op.f("fk_user_roles_role_id_roles"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_roles_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("user_id", "role_id", name=op.f("pk_user_roles")),
    )

    # 4. user_sessions
    op.create_table(
        "user_sessions",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("token_hash", sa.String(length=64), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("revoked_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_user_sessions_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_user_sessions")),
    )
    op.create_index(op.f("ix_user_sessions_token_hash"), "user_sessions", ["token_hash"], unique=True)
    op.create_index(op.f("ix_user_sessions_user_id"), "user_sessions", ["user_id"], unique=False)

    # 5. clients
    op.create_table(
        "clients",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=200), nullable=False),
        sa.Column("document", sa.String(length=30), nullable=True),
        sa.Column("email", sa.String(length=255), nullable=True),
        sa.Column("phone", sa.String(length=50), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_clients")),
    )
    op.create_index(op.f("ix_clients_name"), "clients", ["name"], unique=False)
    op.create_index(op.f("ix_clients_document"), "clients", ["document"], unique=False)
    op.create_index(op.f("ix_clients_is_active"), "clients", ["is_active"], unique=False)

    # 6. processes
    op.create_table(
        "processes",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("number", sa.String(length=50), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("claimant", sa.String(length=200), nullable=False),
        sa.Column("defendant", sa.String(length=200), nullable=True),
        sa.Column("phase", sa.String(length=30), nullable=False),
        sa.Column("court", sa.String(length=150), nullable=True),
        sa.Column("status", sa.String(length=30), server_default="ATIVO", nullable=False),
        sa.Column("entry_date", sa.Date(), nullable=False),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"], name=op.f("fk_processes_client_id_clients"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_processes")),
        sa.UniqueConstraint("number", name=op.f("uq_processes_number")),
    )
    op.create_index(op.f("ix_processes_number"), "processes", ["number"], unique=True)
    op.create_index(op.f("ix_processes_client_id"), "processes", ["client_id"], unique=False)
    op.create_index(op.f("ix_processes_claimant"), "processes", ["claimant"], unique=False)
    op.create_index(op.f("ix_processes_phase"), "processes", ["phase"], unique=False)
    op.create_index(op.f("ix_processes_status"), "processes", ["status"], unique=False)
    op.create_index(op.f("ix_processes_is_active"), "processes", ["is_active"], unique=False)

    # 7. calculation_types
    calc_types_table = op.create_table(
        "calculation_types",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("name", sa.String(length=100), nullable=False),
        sa.Column("is_active", sa.Boolean(), server_default=sa.text("true"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calculation_types")),
        sa.UniqueConstraint("name", name=op.f("uq_calculation_types_name")),
    )
    op.create_index(op.f("ix_calculation_types_name"), "calculation_types", ["name"], unique=True)
    op.create_index(op.f("ix_calculation_types_is_active"), "calculation_types", ["is_active"], unique=False)

    # Inserção inicial de tipos de cálculo essenciais e extraídos dos prints/docx
    op.bulk_insert(
        calc_types_table,
        [
            {"id": 1, "name": "Provisão"},
            {"id": 2, "name": "Sentença"},
            {"id": 3, "name": "Atualização"},
            {"id": 4, "name": "Embargos à Execução"},
            {"id": 5, "name": "Agravo de Petição"},
            {"id": 6, "name": "Esclarecimentos Periciais"},
            {"id": 7, "name": "Subsídios para Recurso"},
            {"id": 8, "name": "Adequação"},
        ],
    )

    # 8. calculations
    op.create_table(
        "calculations",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("process_id", sa.Integer(), nullable=False),
        sa.Column("type_id", sa.Integer(), nullable=False),
        sa.Column("calculator_id", sa.Integer(), nullable=True),
        sa.Column("reviewer_id", sa.Integer(), nullable=True),
        sa.Column("priority", sa.String(length=20), server_default="NORMAL", nullable=False),
        sa.Column("status", sa.String(length=30), server_default="NAO_INICIADO", nullable=False),
        sa.Column("received_date", sa.Date(), nullable=False),
        sa.Column("internal_deadline", sa.Date(), nullable=True),
        sa.Column("fatal_deadline", sa.Date(), nullable=False),
        sa.Column("description", sa.Text(), nullable=True),
        sa.Column("notes", sa.Text(), nullable=True),
        sa.Column("first_completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("is_deleted", sa.Boolean(), server_default=sa.text("false"), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.CheckConstraint("internal_deadline IS NULL OR internal_deadline <= fatal_deadline", name="ck_calculations_internal_before_fatal"),
        sa.ForeignKeyConstraint(["calculator_id"], ["users.id"], name=op.f("fk_calculations_calculator_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["process_id"], ["processes.id"], name=op.f("fk_calculations_process_id_processes"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["reviewer_id"], ["users.id"], name=op.f("fk_calculations_reviewer_id_users"), ondelete="SET NULL"),
        sa.ForeignKeyConstraint(["type_id"], ["calculation_types.id"], name=op.f("fk_calculations_type_id_calculation_types"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calculations")),
    )
    op.create_index(op.f("ix_calculations_process_id"), "calculations", ["process_id"], unique=False)
    op.create_index(op.f("ix_calculations_type_id"), "calculations", ["type_id"], unique=False)
    op.create_index(op.f("ix_calculations_calculator_id"), "calculations", ["calculator_id"], unique=False)
    op.create_index(op.f("ix_calculations_reviewer_id"), "calculations", ["reviewer_id"], unique=False)
    op.create_index(op.f("ix_calculations_status"), "calculations", ["status"], unique=False)
    op.create_index(op.f("ix_calculations_priority"), "calculations", ["priority"], unique=False)
    op.create_index(op.f("ix_calculations_internal_deadline"), "calculations", ["internal_deadline"], unique=False)
    op.create_index(op.f("ix_calculations_fatal_deadline"), "calculations", ["fatal_deadline"], unique=False)
    op.create_index(op.f("ix_calculations_is_deleted"), "calculations", ["is_deleted"], unique=False)

    # 9. calculation_history
    op.create_table(
        "calculation_history",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("calculation_id", sa.Integer(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("action", sa.String(length=30), nullable=False),
        sa.Column("field_name", sa.String(length=50), nullable=True),
        sa.Column("old_value", sa.Text(), nullable=True),
        sa.Column("new_value", sa.Text(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["calculation_id"], ["calculations.id"], name=op.f("fk_calculation_history_calculation_id_calculations"), ondelete="CASCADE"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_calculation_history_user_id_users"), ondelete="SET NULL"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_calculation_history")),
    )
    op.create_index(op.f("ix_calculation_history_calculation_id"), "calculation_history", ["calculation_id"], unique=False)
    op.create_index(op.f("ix_calculation_history_action"), "calculation_history", ["action"], unique=False)
    op.create_index(op.f("ix_calculation_history_created_at"), "calculation_history", ["created_at"], unique=False)

    # 10. production_records
    op.create_table(
        "production_records",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("calculation_id", sa.Integer(), nullable=False),
        sa.Column("calculator_id", sa.Integer(), nullable=False),
        sa.Column("client_id", sa.Integer(), nullable=False),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("reference_month", sa.Date(), nullable=False),
        sa.ForeignKeyConstraint(["calculation_id"], ["calculations.id"], name=op.f("fk_production_records_calculation_id_calculations"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["calculator_id"], ["users.id"], name=op.f("fk_production_records_calculator_id_users"), ondelete="RESTRICT"),
        sa.ForeignKeyConstraint(["client_id"], ["clients.id"], name=op.f("fk_production_records_client_id_clients"), ondelete="RESTRICT"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_production_records")),
        sa.UniqueConstraint("calculation_id", name=op.f("uq_production_records_calculation_id")),
    )
    op.create_index(op.f("ix_production_records_calculator_id"), "production_records", ["calculator_id"], unique=False)
    op.create_index(op.f("ix_production_records_client_id"), "production_records", ["client_id"], unique=False)
    op.create_index(op.f("ix_production_records_reference_month"), "production_records", ["reference_month"], unique=False)
    op.create_index("ix_production_month_calculator", "production_records", ["reference_month", "calculator_id"], unique=False)

    # 11. production_goals
    op.create_table(
        "production_goals",
        sa.Column("id", sa.Integer(), nullable=False),
        sa.Column("reference_month", sa.Date(), nullable=False),
        sa.Column("user_id", sa.Integer(), nullable=True),
        sa.Column("target_count", sa.Integer(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], name=op.f("fk_production_goals_user_id_users"), ondelete="CASCADE"),
        sa.PrimaryKeyConstraint("id", name=op.f("pk_production_goals")),
    )
    op.create_index(op.f("ix_production_goals_reference_month"), "production_goals", ["reference_month"], unique=False)
    op.create_index(op.f("ix_production_goals_user_id"), "production_goals", ["user_id"], unique=False)
    # Suporte a NULLS NOT DISTINCT do PostgreSQL para meta global (user_id IS NULL)
    op.create_index(
        "uq_production_goals_month_user",
        "production_goals",
        ["reference_month", "user_id"],
        unique=True,
        postgresql_nulls_not_distinct=True,
    )


def downgrade() -> None:
    op.drop_table("production_goals")
    op.drop_table("production_records")
    op.drop_table("calculation_history")
    op.drop_table("calculations")
    op.drop_table("calculation_types")
    op.drop_table("processes")
    op.drop_table("clients")
    op.drop_table("user_sessions")
    op.drop_table("user_roles")
    op.drop_table("users")
    op.drop_table("roles")
