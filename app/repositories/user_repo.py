from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.user import Role, User, UserRole, UserSession


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_by_id(self, user_id: int) -> User | None:
        return self.db.get(User, user_id)

    def get_by_email(self, email: str) -> User | None:
        return self.db.scalars(select(User).where(User.email == email.lower().strip())).first()

    def list_all(self, active_only: bool = True) -> Sequence[User]:
        stmt = select(User).order_by(User.name)
        if active_only:
            stmt = stmt.where(User.is_active.is_(True))
        return self.db.scalars(stmt).unique().all()

    def list_by_role(self, role_code: str) -> Sequence[User]:
        stmt = (
            select(User)
            .join(User.roles)
            .where(Role.code == role_code, User.is_active.is_(True))
            .order_by(User.name)
        )
        return self.db.scalars(stmt).unique().all()

    def get_role_by_code(self, code: str) -> Role | None:
        return self.db.scalars(select(Role).where(Role.code == code)).first()

    def list_roles(self) -> Sequence[Role]:
        return self.db.scalars(select(Role).order_by(Role.id)).all()

    def create(self, user: User, role_codes: list[str]) -> User:
        self.db.add(user)
        self.db.flush()
        for code in role_codes:
            role = self.get_role_by_code(code)
            if role:
                self.db.add(UserRole(user_id=user.id, role_id=role.id))
        self.db.commit()
        self.db.refresh(user)
        return user

    def update(self, user: User, role_codes: list[str] | None = None) -> User:
        if role_codes is not None:
            self.db.query(UserRole).filter(UserRole.user_id == user.id).delete()
            for code in role_codes:
                role = self.get_role_by_code(code)
                if role:
                    self.db.add(UserRole(user_id=user.id, role_id=role.id))
        self.db.commit()
        self.db.refresh(user)
        return user

    # Sessões
    def create_session(self, session: UserSession) -> UserSession:
        self.db.add(session)
        self.db.commit()
        self.db.refresh(session)
        return session

    def get_session_by_token_hash(self, token_hash: str) -> UserSession | None:
        return self.db.scalars(
            select(UserSession).where(
                UserSession.token_hash == token_hash,
                UserSession.revoked_at.is_(None),
            )
        ).first()

    def revoke_session(self, token_hash: str, now: datetime) -> None:
        session = self.get_session_by_token_hash(token_hash)
        if session:
            session.revoked_at = now
            self.db.commit()
