from collections.abc import Sequence

from sqlalchemy import or_, select
from sqlalchemy.orm import Session

from app.models.client import Client


class ClientRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, client_id: int) -> Client | None:
        return self.db.get(Client, client_id)

    def list(self, query: str | None = None, active_only: bool = True) -> Sequence[Client]:
        stmt = select(Client).order_by(Client.name)
        if active_only:
            stmt = stmt.where(Client.is_active.is_(True))
        if query:
            pattern = f"%{query.strip()}%"
            stmt = stmt.where(or_(Client.name.ilike(pattern), Client.document.ilike(pattern)))
        return self.db.scalars(stmt).all()

    def create(self, client: Client) -> Client:
        self.db.add(client)
        self.db.commit()
        self.db.refresh(client)
        return client

    def update(self, client: Client) -> Client:
        self.db.commit()
        self.db.refresh(client)
        return client
