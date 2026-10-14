from datetime import timedelta

from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.core.config import get_settings
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.core.security import DUMMY_PASSWORD_HASH, generate_token, hash_token, verify_password
from app.models.user import User, UserSession
from app.repositories.user_repo import UserRepository
from app.schemas.auth import UserSessionData


class AuthService:
    def __init__(self, db: Session, clock: Clock | None = None) -> None:
        self.db = db
        self.clock = clock or get_clock()
        self.user_repo = UserRepository(db)
        self.settings = get_settings()

    def authenticate(self, email: str, password: str) -> tuple[User, str]:
        user = self.user_repo.get_by_email(email)
        if not user or not user.is_active:
            verify_password(password, DUMMY_PASSWORD_HASH)
            raise AuthenticationError("E-mail ou senha inválidos.")

        if not verify_password(password, user.password_hash):
            raise AuthenticationError("E-mail ou senha inválidos.")

        # Cria sessão com token opaco e guarda apenas o hash no banco
        raw_token = generate_token()
        token_hash = hash_token(raw_token)
        expires_at = self.clock.now() + timedelta(hours=self.settings.session_ttl_hours)

        session = UserSession(
            token_hash=token_hash,
            user_id=user.id,
            expires_at=expires_at,
            created_at=self.clock.now(),
        )
        self.user_repo.create_session(session)
        return user, raw_token

    def validate_session_token(self, raw_token: str) -> UserSessionData | None:
        if not raw_token:
            return None
        token_hash = hash_token(raw_token)
        session = self.user_repo.get_session_by_token_hash(token_hash)
        if not session:
            return None

        if session.expires_at < self.clock.now():
            return None

        user = session.user
        if not user or not user.is_active:
            return None

        return UserSessionData(
            id=user.id,
            name=user.name,
            email=user.email,
            roles=list(user.role_codes),
        )

    def logout(self, raw_token: str) -> None:
        if not raw_token:
            return
        token_hash = hash_token(raw_token)
        self.user_repo.revoke_session(token_hash, self.clock.now())
