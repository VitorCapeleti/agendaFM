from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user, require_role, verify_csrf
from app.controllers.web.templates import templates
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.core.errors import DomainError
from app.models.enums import RoleCode
from app.schemas.auth import UserSessionData
from app.schemas.client import ClientCreate, ClientUpdate
from app.services.client_service import ClientService

router = APIRouter(prefix="/clientes", tags=["Clientes Web"])


@router.get("", response_class=HTMLResponse)
def list_clients(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    q: str | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    service = ClientService(db)
    clients = service.list(query=q)

    return templates.TemplateResponse(
        "clients/list.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "clientes",
            "csrf_token": csrf_token,
            "clients": clients,
            "query": q,
        },
    )


@router.get("/novo", response_class=HTMLResponse)
def new_client_form(
    request: Request,
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    return templates.TemplateResponse(
        "clients/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "clientes",
            "csrf_token": csrf_token,
            "client": None,
            "error": None,
        },
    )


@router.post("/novo", dependencies=[Depends(verify_csrf)])
def create_client(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    name: Annotated[str, Form()],
    document: Annotated[str | None, Form()] = None,
    email: Annotated[str | None, Form()] = None,
    phone: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
):
    service = ClientService(db)
    try:
        data = ClientCreate(name=name, document=document, email=email, phone=phone, notes=notes)
        client = service.create(data)
        return RedirectResponse(url=f"/clientes/{client.id}", status_code=status.HTTP_302_FOUND)
    except DomainError as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        return templates.TemplateResponse(
            "clients/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "clientes",
                "csrf_token": csrf_token,
                "client": None,
                "error": str(e),
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get("/{client_id}", response_class=HTMLResponse)
def client_detail(
    request: Request,
    client_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    service = ClientService(db)
    client = service.get_by_id(client_id)

    return templates.TemplateResponse(
        "clients/detail.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "clientes",
            "csrf_token": csrf_token,
            "client": client,
        },
    )


@router.get("/{client_id}/editar", response_class=HTMLResponse)
def edit_client_form(
    request: Request,
    client_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    service = ClientService(db)
    client = service.get_by_id(client_id)

    return templates.TemplateResponse(
        "clients/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "clientes",
            "csrf_token": csrf_token,
            "client": client,
            "error": None,
        },
    )


@router.post("/{client_id}/editar", dependencies=[Depends(verify_csrf)])
def update_client(
    request: Request,
    client_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    name: Annotated[str, Form()],
    document: Annotated[str | None, Form()] = None,
    email: Annotated[str | None, Form()] = None,
    phone: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
):
    service = ClientService(db)
    try:
        data = ClientUpdate(name=name, document=document, email=email, phone=phone, notes=notes)
        client = service.update(client_id, data)
        return RedirectResponse(url=f"/clientes/{client.id}", status_code=status.HTTP_302_FOUND)
    except DomainError as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        client = service.get_by_id(client_id)
        return templates.TemplateResponse(
            "clients/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "clientes",
                "csrf_token": csrf_token,
                "client": client,
                "error": str(e),
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )
