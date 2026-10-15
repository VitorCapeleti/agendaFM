from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user_optional, verify_csrf
from app.controllers.web.templates import templates
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token, validate_csrf_token
from app.core.db import get_db
from app.core.errors import AuthenticationError
from app.core.rate_limit import login_rate_limiter
from app.schemas.auth import UserSessionData
from app.services.auth_service import AuthService

router = APIRouter(prefix="/auth", tags=["Auth Web"])


@router.get("/login", response_class=HTMLResponse)
def login_page(
    request: Request,
    current_user: Annotated[UserSessionData | None, Depends(get_current_user_optional)],
):
    if current_user:
        return RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)

    # Gera um token CSRF vinculado a um identificador temporário de formulário
    temp_csrf = generate_csrf_token("login_form")
    return templates.TemplateResponse(
        "auth/login.html",
        {"request": request, "csrf_token": temp_csrf, "error": None},
    )


@router.post("/login")
def process_login(
    request: Request,
    response: Response,
    db: Annotated[Session, Depends(get_db)],
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    csrf_token: Annotated[str | None, Form()] = None,
):
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    rate_key = f"{client_ip}:{email.lower().strip()}"

    # 1. Validação de Rate Limiting (Proteção contra Brute Force)
    is_limited, remaining_sec = login_rate_limiter.is_rate_limited(rate_key)
    if is_limited:
        temp_csrf = generate_csrf_token("login_form")
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "csrf_token": temp_csrf,
                "error": f"Muitas tentativas consecutivas. Aguarde {remaining_sec} segundos para tentar novamente.",
            },
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
        )

    # 2. Validação de CSRF Token do Formulário de Login
    if not csrf_token or not validate_csrf_token(csrf_token, "login_form"):
        temp_csrf = generate_csrf_token("login_form")
        return templates.TemplateResponse(
            "auth/login.html",
            {
                "request": request,
                "csrf_token": temp_csrf,
                "error": "Token de segurança de sessão inválido ou expirado. Recarregue a página e tente novamente.",
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    auth_service = AuthService(db)
    try:
        user, raw_token = auth_service.authenticate(email, password)
        login_rate_limiter.reset(rate_key)
    except AuthenticationError as e:
        login_rate_limiter.record_failure(rate_key)
        temp_csrf = generate_csrf_token("login_form")
        return templates.TemplateResponse(
            "auth/login.html",
            {"request": request, "csrf_token": temp_csrf, "error": str(e)},
            status_code=status.HTTP_400_BAD_REQUEST,
        )

    redirect = RedirectResponse(url="/dashboard", status_code=status.HTTP_302_FOUND)
    redirect.set_cookie(
        key=settings.session_cookie_name,
        value=raw_token,
        max_age=settings.session_ttl_hours * 3600,
        httponly=True,
        samesite="lax",
        secure=settings.cookie_secure,
    )
    return redirect


@router.post("/logout", dependencies=[Depends(verify_csrf)])
def process_logout(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
):
    settings = get_settings()
    token = request.cookies.get(settings.session_cookie_name)
    if token:
        auth_service = AuthService(db)
        auth_service.logout(token)

    redirect = RedirectResponse(url="/auth/login", status_code=status.HTTP_302_FOUND)
    redirect.delete_cookie(settings.session_cookie_name)
    return redirect
