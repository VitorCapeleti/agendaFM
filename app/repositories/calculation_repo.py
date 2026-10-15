from __future__ import annotations

from collections.abc import Sequence
from datetime import date

from sqlalchemy import and_, or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.calculation import Calculation, CalculationType
from app.models.process import Process


class CalculationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, calculation_id: int, for_update: bool = False) -> Calculation | None:
        stmt = (
            select(Calculation)
            .options(
                joinedload(Calculation.process).joinedload(Process.client),
                joinedload(Calculation.calculation_type),
                joinedload(Calculation.calculator),
                joinedload(Calculation.reviewer),
            )
            .where(Calculation.id == calculation_id, Calculation.is_deleted.is_(False))
        )
        if for_update:
            stmt = stmt.with_for_update(of=Calculation)
        return self.db.scalars(stmt).unique().first()

    def list(
        self,
        client_id: int | None = None,
        process_id: int | None = None,
        type_id: int | None = None,
        calculator_id: int | None = None,
        reviewer_id: int | None = None,
        status: str | None = None,
        statuses: Sequence[str] | None = None,
        fatal_date_from: date | None = None,
        fatal_date_to: date | None = None,
        internal_date_from: date | None = None,
        internal_date_to: date | None = None,
        assigned_user_id: int | None = None,
    ) -> Sequence[Calculation]:
        stmt = (
            select(Calculation)
            .join(Calculation.process)
            .options(
                joinedload(Calculation.process).joinedload(Process.client),
                joinedload(Calculation.calculation_type),
                joinedload(Calculation.calculator),
                joinedload(Calculation.reviewer),
            )
            .where(Calculation.is_deleted.is_(False))
            .order_by(Calculation.fatal_deadline.asc(), Calculation.id.asc())
        )
        if client_id:
            stmt = stmt.where(Process.client_id == client_id)
        if process_id:
            stmt = stmt.where(Calculation.process_id == process_id)
        if type_id:
            stmt = stmt.where(Calculation.type_id == type_id)
        if calculator_id:
            stmt = stmt.where(Calculation.calculator_id == calculator_id)
        if reviewer_id:
            stmt = stmt.where(Calculation.reviewer_id == reviewer_id)
        if assigned_user_id:
            stmt = stmt.where(
                or_(
                    Calculation.calculator_id == assigned_user_id,
                    Calculation.reviewer_id == assigned_user_id,
                )
            )
        if status:
            stmt = stmt.where(Calculation.status == status)
        elif statuses:
            stmt = stmt.where(Calculation.status.in_(statuses))

        if fatal_date_from:
            stmt = stmt.where(Calculation.fatal_deadline >= fatal_date_from)
        if fatal_date_to:
            stmt = stmt.where(Calculation.fatal_deadline <= fatal_date_to)

        if internal_date_from:
            stmt = stmt.where(Calculation.internal_deadline >= internal_date_from)
        if internal_date_to:
            stmt = stmt.where(Calculation.internal_deadline <= internal_date_to)

        return self.db.scalars(stmt).unique().all()

    def create(self, calculation: Calculation) -> Calculation:
        self.db.add(calculation)
        self.db.commit()
        self.db.refresh(calculation)
        return calculation

    def update(self, calculation: Calculation) -> Calculation:
        self.db.commit()
        self.db.refresh(calculation)
        return calculation

    # Tipos de Cálculo
    def get_type_by_id(self, type_id: int) -> CalculationType | None:
        return self.db.get(CalculationType, type_id)

    def get_type_by_name(self, name: str) -> CalculationType | None:
        return self.db.scalars(select(CalculationType).where(CalculationType.name.ilike(name.strip()))).first()

    def list_types(self, active_only: bool = True) -> Sequence[CalculationType]:
        stmt = select(CalculationType).order_by(CalculationType.name)
        if active_only:
            stmt = stmt.where(CalculationType.is_active.is_(True))
        return self.db.scalars(stmt).all()

    def create_type(self, ctype: CalculationType) -> CalculationType:
        self.db.add(ctype)
        self.db.commit()
        self.db.refresh(ctype)
        return ctype

    def update_type(self, ctype: CalculationType) -> CalculationType:
        self.db.commit()
        self.db.refresh(ctype)
        return ctype
