from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session, joinedload

from app.models.process import Process


class ProcessRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, process_id: int) -> Process | None:
        stmt = (
            select(Process)
            .options(joinedload(Process.client), joinedload(Process.calculations))
            .where(Process.id == process_id)
        )
        return self.db.scalars(stmt).unique().first()

    def get_by_number(self, number: str) -> Process | None:
        stmt = select(Process).where(Process.number == number.strip())
        return self.db.scalars(stmt).first()

    def list(
        self,
        client_id: int | None = None,
        status: str | None = None,
        phase: str | None = None,
        query: str | None = None,
        active_only: bool = True,
    ) -> Sequence[Process]:
        stmt = (
            select(Process)
            .options(joinedload(Process.client), joinedload(Process.calculations))
            .order_by(Process.entry_date.desc(), Process.id.desc())
        )
        if active_only:
            stmt = stmt.where(Process.is_active.is_(True))
        if client_id:
            stmt = stmt.where(Process.client_id == client_id)
        if status:
            stmt = stmt.where(Process.status == status)
        if phase:
            stmt = stmt.where(Process.phase == phase)
        if query:
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(
                or_(
                    Process.number.ilike(pattern),
                    Process.claimant.ilike(pattern),
                    Process.defendant.ilike(pattern),
                )
            )
        return self.db.scalars(stmt).unique().all()

    def create(self, process: Process) -> Process:
        self.db.add(process)
        self.db.commit()
        self.db.refresh(process)
        return process

    def update(self, process: Process) -> Process:
        self.db.commit()
        self.db.refresh(process)
        return process
