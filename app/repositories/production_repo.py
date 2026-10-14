from collections.abc import Sequence
from datetime import date

from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.production import ProductionRecord


class ProductionRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_calculation_id(self, calculation_id: int) -> ProductionRecord | None:
        return self.db.scalars(
            select(ProductionRecord).where(ProductionRecord.calculation_id == calculation_id)
        ).first()

    def record_production_if_absent(self, record: ProductionRecord) -> ProductionRecord:
        """Garante a inserção idempotente da produção para um cálculo."""
        existing = self.get_by_calculation_id(record.calculation_id)
        if existing:
            return existing
        self.db.add(record)
        self.db.flush()
        return record

    def count_by_calculator(self, calculator_id: int, reference_month: date) -> int:
        stmt = (
            select(func.count(ProductionRecord.id))
            .where(
                ProductionRecord.calculator_id == calculator_id,
                ProductionRecord.reference_month == reference_month,
            )
        )
        return self.db.scalar(stmt) or 0

    def count_by_client(self, client_id: int, reference_month: date) -> int:
        stmt = (
            select(func.count(ProductionRecord.id))
            .where(
                ProductionRecord.client_id == client_id,
                ProductionRecord.reference_month == reference_month,
            )
        )
        return self.db.scalar(stmt) or 0

    def list_production_by_calculators_in_month(
        self, reference_month: date
    ) -> Sequence[tuple[int, int]]:
        """Retorna lista de (calculator_id, total_concluido) no mês de referência."""
        stmt = (
            select(ProductionRecord.calculator_id, func.count(ProductionRecord.id))
            .where(ProductionRecord.reference_month == reference_month)
            .group_by(ProductionRecord.calculator_id)
        )
        return self.db.execute(stmt).all()  # type: ignore[return-value]

    def list_production_by_clients_in_month(
        self, reference_month: date
    ) -> Sequence[tuple[int, int]]:
        """Retorna lista de (client_id, total_concluido) no mês de referência."""
        stmt = (
            select(ProductionRecord.client_id, func.count(ProductionRecord.id))
            .where(ProductionRecord.reference_month == reference_month)
            .group_by(ProductionRecord.client_id)
        )
        return self.db.execute(stmt).all()  # type: ignore[return-value]
