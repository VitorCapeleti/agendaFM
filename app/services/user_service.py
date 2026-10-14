from sqlalchemy.orm import Session

from app.core.errors import ConflictError, NotFoundError, ValidationError
from app.core.security import hash_password, validate_password_strength
from app.models.user import User
from app.repositories.user_repo import UserRepository
from app.schemas.user import UserCreate, UserUpdate


class UserService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.repo = UserRepository(db)

    def get_by_id(self, user_id: int) -> User:
        user = self.repo.get_by_id(user_id)
        if not user:
            raise NotFoundError("Usuário não encontrado.")
        return user

    def list_all(self, active_only: bool = True) -> list[User]:
        return list(self.repo.list_all(active_only=active_only))

    def list_calculators(self) -> list[User]:
        return list(self.repo.list_by_role("CALCULISTA"))

    def list_reviewers(self) -> list[User]:
        # Coordenadores também podem atuar como revisores
        coordenadores = self.repo.list_by_role("COORDENADOR")
        revisores = self.repo.list_by_role("REVISOR")
        all_reviewers = {u.id: u for u in (*coordenadores, *revisores)}
        return sorted(all_reviewers.values(), key=lambda u: u.name)

    def create(self, data: UserCreate) -> User:
        email = data.email.lower().strip()
        existing = self.repo.get_by_email(email)
        if existing:
            raise ConflictError("Já existe um usuário cadastrado com este e-mail.")

        pw_errors = validate_password_strength(data.password)
        if pw_errors:
            raise ValidationError("Senha inválida: " + " ".join(pw_errors))

        user = User(
            name=data.name.strip(),
            email=email,
            password_hash=hash_password(data.password),
            is_active=True,
        )
        return self.repo.create(user, data.role_codes)

    def update(self, user_id: int, data: UserUpdate) -> User:
        user = self.get_by_id(user_id)

        if data.email:
            email = data.email.lower().strip()
            existing = self.repo.get_by_email(email)
            if existing and existing.id != user.id:
                raise ConflictError("Já existe outro usuário cadastrado com este e-mail.")
            user.email = email

        if data.name:
            user.name = data.name.strip()

        if data.password:
            pw_errors = validate_password_strength(data.password)
            if pw_errors:
                raise ValidationError("Senha inválida: " + " ".join(pw_errors))
            user.password_hash = hash_password(data.password)

        if data.is_active is not None:
            user.is_active = data.is_active

        return self.repo.update(user, data.role_codes)
