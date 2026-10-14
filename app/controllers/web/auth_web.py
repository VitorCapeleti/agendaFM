from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, Response, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user_optional
from app.controllers.web.templates import templates
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.core.errors import AuthenticationError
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
):
    auth_service = AuthService(db)
    settings = get_settings()

    try:
        user, raw_token = auth_service.authenticate(email, password)
    except AuthenticationError as e:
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


@router.post("/logout")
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
