from typing import Annotated

from fastapi import Cookie, Depends, Form, Header, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.csrf import generate_csrf_token, validate_csrf_token
from app.core.db import get_db
from app.core.errors import AuthenticationError, PermissionDeniedError
from app.models.enums import RoleCode
from app.schemas.auth import UserSessionData
from app.services.auth_service import AuthService


def get_current_user_optional(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
) -> UserSessionData | None:
    settings = get_settings()
    cookie_token = request.cookies.get(settings.session_cookie_name)
    auth_header = request.headers.get("Authorization")

    token = cookie_token
    if not token and auth_header and auth_header.startswith("Bearer "):
        token = auth_header[7:].strip()

    if not token:
        return None

    auth_service = AuthService(db)
    return auth_service.validate_session_token(token)


def get_current_user(
    current_user: Annotated[UserSessionData | None, Depends(get_current_user_optional)],
) -> UserSessionData:
    if not current_user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Autenticação necessária.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return current_user


def require_role(*roles: RoleCode):
    def role_checker(
        current_user: Annotated[UserSessionData, Depends(get_current_user)],
    ) -> UserSessionData:
        user_roles = set(current_user.roles)
        if RoleCode.ADMIN in user_roles:
            return current_user
        if not any(r.value in user_roles for r in roles):
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Acesso não autorizado para o seu perfil.",
            )
        return current_user

    return role_checker


def verify_csrf(
    request: Request,
    csrf_token: Annotated[str | None, Form()] = None,
    x_csrf_token: Annotated[str | None, Header(alias="X-CSRF-Token")] = None,
) -> None:
    settings = get_settings()
    session_cookie = request.cookies.get(settings.session_cookie_name)
    if not session_cookie:
        return  # Requisições sem sessão (como login) validam de outra forma ou não têm sessão

    token = csrf_token or x_csrf_token
    if not token or not validate_csrf_token(token, session_cookie):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Token CSRF inválido ou ausente.",
        )
