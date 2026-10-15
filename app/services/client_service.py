from __future__ import annotations

from sqlalchemy.orm import Session

from app.core.errors import NotFoundError
from app.models.client import Client
from app.repositories.client_repo import ClientRepository
from app.schemas.client import ClientCreate, ClientUpdate


class ClientService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = ClientRepository(db)

    def get_by_id(self, client_id: int) -> Client:
        client = self.repo.get_by_id(client_id)
        if not client:
            raise NotFoundError("Cliente não encontrado.")
        return client

    def list(self, query: str | None = None, active_only: bool = True) -> list[Client]:
        return list(self.repo.list(query=query, active_only=active_only))

    def create(self, data: ClientCreate) -> Client:
        client = Client(
            name=data.name.strip(),
            document=data.document.strip() if data.document else None,
            email=data.email.strip() if data.email else None,
            phone=data.phone.strip() if data.phone else None,
            notes=data.notes.strip() if data.notes else None,
            is_active=True,
        )
        return self.repo.create(client)

    def update(self, client_id: int, data: ClientUpdate) -> Client:
        client = self.get_by_id(client_id)
        if data.name:
            client.name = data.name.strip()
        if data.document is not None:
            client.document = data.document.strip() if data.document else None
        if data.email is not None:
            client.email = data.email.strip() if data.email else None
        if data.phone is not None:
            client.phone = data.phone.strip() if data.phone else None
        if data.notes is not None:
            client.notes = data.notes.strip() if data.notes else None
        if data.is_active is not None:
            client.is_active = data.is_active
        return self.repo.update(client)
