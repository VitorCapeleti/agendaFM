from collections.abc import Sequence

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.history import CalculationHistory


class HistoryRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def add_entry(self, entry: CalculationHistory) -> CalculationHistory:
        self.db.add(entry)
        self.db.flush()
        return entry

    def list_by_calculation(self, calculation_id: int) -> Sequence[CalculationHistory]:
        stmt = (
            select(CalculationHistory)
            .options(joinedload(CalculationHistory.user))
            .where(CalculationHistory.calculation_id == calculation_id)
            .order_by(CalculationHistory.created_at.desc(), CalculationHistory.id.desc())
        )
        return self.db.scalars(stmt).unique().all()
