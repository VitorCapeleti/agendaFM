from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError
from app.models.process import Process
from app.repositories.client_repo import ClientRepository
from app.repositories.process_repo import ProcessRepository
from app.schemas.process import ProcessCreate, ProcessUpdate


class ProcessService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ProcessRepository(db)
        self.client_repo = ClientRepository(db)

    def get_by_id(self, process_id: int) -> Process:
        process = self.repo.get_by_id(process_id)
        if not process:
            raise NotFoundError("Processo não encontrado.")
        return process

    def list(
        self,
        client_id: int | None = None,
        status: str | None = None,
        phase: str | None = None,
        query: str | None = None,
        assigned_user_id: int | None = None,
        active_only: bool = True,
    ) -> list[Process]:
        return list(
            self.repo.list(
                client_id=client_id,
                status=status,
                phase=phase,
                query=query,
                assigned_user_id=assigned_user_id,
                active_only=active_only,
            )
        )

    def create(self, data: ProcessCreate) -> Process:
        number = data.number.strip()
        existing = self.repo.get_by_number(number)
        if existing:
            raise ConflictError("Já existe um processo cadastrado com este número.")

        client = self.client_repo.get_by_id(data.client_id)
        if not client:
            raise NotFoundError("Cliente informado não existe.")

        process = Process(
            number=number,
            client_id=data.client_id,
            claimant=data.claimant.strip(),
            defendant=data.defendant.strip() if data.defendant else None,
            phase=data.phase.value,
            court=data.court.strip() if data.court else None,
            status=data.status.value,
            entry_date=data.entry_date,
            notes=data.notes.strip() if data.notes else None,
            is_active=True,
        )
        return self.repo.create(process)

    def update(self, process_id: int, data: ProcessUpdate) -> Process:
        process = self.get_by_id(process_id)

        if data.number:
            number = data.number.strip()
            existing = self.repo.get_by_number(number)
            if existing and existing.id != process.id:
                raise ConflictError("Já existe outro processo cadastrado com este número.")
            process.number = number

        if data.client_id:
            client = self.client_repo.get_by_id(data.client_id)
            if not client:
                raise NotFoundError("Cliente informado não existe.")
            process.client_id = data.client_id

        if data.claimant:
            process.claimant = data.claimant.strip()
        if data.defendant is not None:
            process.defendant = data.defendant.strip() if data.defendant else None
        if data.phase:
            process.phase = data.phase.value
        if data.court is not None:
            process.court = data.court.strip() if data.court else None
        if data.status:
            process.status = data.status.value
        if data.entry_date:
            process.entry_date = data.entry_date
        if data.notes is not None:
            process.notes = data.notes.strip() if data.notes else None
        if data.is_active is not None:
            process.is_active = data.is_active

        return self.repo.update(process)
