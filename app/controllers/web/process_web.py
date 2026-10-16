from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status as http_status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user, require_role, verify_csrf
from app.controllers.web.templates import templates
from app.core.clock import get_clock
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.core.errors import DomainError
from app.core.permissions import can_view_process
from app.models.enums import ProcessPhase, ProcessStatus, RoleCode
from app.schemas.auth import UserSessionData
from app.schemas.process import ProcessCreate, ProcessUpdate
from app.services.client_service import ClientService
from app.services.deadline_service import DeadlineService
from app.services.process_service import ProcessService

router = APIRouter(prefix="/processos", tags=["Processos Web"])


@router.get("", response_class=HTMLResponse)
def list_processes(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
    client_id: int | None = None,
    phase: str | None = None,
    q: str | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    proc_service = ProcessService(db)
    client_service = ClientService(db)
    clock = get_clock()

    assigned_user_id = None if current_user.is_coordenador else current_user.id
    processes = proc_service.list(
        client_id=client_id,
        phase=phase,
        query=q,
        assigned_user_id=assigned_user_id,
    )
    clients = client_service.list()

    return templates.TemplateResponse(
        "processes/list.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "processos",
            "csrf_token": csrf_token,
            "processes": processes,
            "clients": clients,
            "phases": list(ProcessPhase),
            "selected_client_id": client_id,
            "selected_phase": phase,
            "query": q,
            "current_date": clock.today(),
        },
    )


@router.get("/novo", response_class=HTMLResponse)
def new_process_form(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    client_id: int | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    client_service = ClientService(db)
    clients = client_service.list()
    clock = get_clock()

    return templates.TemplateResponse(
        "processes/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "processos",
            "csrf_token": csrf_token,
            "process": None,
            "clients": clients,
            "selected_client_id": client_id,
            "phases": list(ProcessPhase),
            "statuses": list(ProcessStatus),
            "today": clock.today(),
            "error": None,
        },
    )


@router.post("/novo", dependencies=[Depends(verify_csrf)])
def create_process(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    number: Annotated[str, Form()],
    client_id: Annotated[int, Form()],
    claimant: Annotated[str, Form()],
    defendant: Annotated[str | None, Form()] = None,
    phase: Annotated[str, Form()] = ProcessPhase.LIQUIDACAO.value,
    court: Annotated[str | None, Form()] = None,
    process_status: Annotated[str, Form(alias="status")] = ProcessStatus.ATIVO.value,
    entry_date: Annotated[str, Form()] = "",
    notes: Annotated[str | None, Form()] = None,
):
    proc_service = ProcessService(db)
    try:
        e_date = date.fromisoformat(entry_date) if entry_date else get_clock().today()
        data = ProcessCreate(
            number=number,
            client_id=client_id,
            claimant=claimant,
            defendant=defendant,
            phase=ProcessPhase(phase),
            court=court,
            status=ProcessStatus(process_status),
            entry_date=e_date,
            notes=notes,
        )
        proc = proc_service.create(data)
        return RedirectResponse(url=f"/processos/{proc.id}", status_code=http_status.HTTP_302_FOUND)
    except (DomainError, ValueError) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        client_service = ClientService(db)
        return templates.TemplateResponse(
            "processes/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "processos",
                "csrf_token": csrf_token,
                "process": None,
                "clients": client_service.list(),
                "selected_client_id": client_id,
                "phases": list(ProcessPhase),
                "statuses": list(ProcessStatus),
                "today": get_clock().today(),
                "error": str(e),
            },
            status_code=http_status.HTTP_400_BAD_REQUEST,
        )


@router.get("/{process_id}", response_class=HTMLResponse)
def process_detail(
    request: Request,
    process_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    proc_service = ProcessService(db)
    process = proc_service.get_by_id(process_id)

    # Coordenador/Admin vê tudo; Calculista/Revisor apenas se atua em cálculo vinculado
    has_assigned_calc = any(
        not c.is_deleted and (c.calculator_id == current_user.id or c.reviewer_id == current_user.id)
        for c in process.calculations
    )
    if not can_view_process(current_user.id, current_user.roles, has_assigned_calc):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso não autorizado para visualizar este processo.",
        )

    deadline_service = DeadlineService()
    clock = get_clock()

    return templates.TemplateResponse(
        "processes/detail.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "processos",
            "csrf_token": csrf_token,
            "process": process,
            "deadline_service": deadline_service,
            "today": clock.today(),
        },
    )


@router.get("/{process_id}/editar", response_class=HTMLResponse)
def edit_process_form(
    request: Request,
    process_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    proc_service = ProcessService(db)
    client_service = ClientService(db)
    process = proc_service.get_by_id(process_id)
    clock = get_clock()

    return templates.TemplateResponse(
        "processes/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "processos",
            "csrf_token": csrf_token,
            "process": process,
            "clients": client_service.list(),
            "selected_client_id": process.client_id,
            "phases": list(ProcessPhase),
            "statuses": list(ProcessStatus),
            "today": clock.today(),
            "error": None,
        },
    )


@router.post("/{process_id}/editar", dependencies=[Depends(verify_csrf)])
def update_process(
    request: Request,
    process_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    number: Annotated[str, Form()],
    client_id: Annotated[int, Form()],
    claimant: Annotated[str, Form()],
    defendant: Annotated[str | None, Form()] = None,
    phase: Annotated[str, Form()] = ProcessPhase.LIQUIDACAO.value,
    court: Annotated[str | None, Form()] = None,
    process_status: Annotated[str, Form(alias="status")] = ProcessStatus.ATIVO.value,
    entry_date: Annotated[str, Form()] = "",
    notes: Annotated[str | None, Form()] = None,
):
    proc_service = ProcessService(db)
    try:
        e_date = date.fromisoformat(entry_date) if entry_date else None
        data = ProcessUpdate(
            number=number,
            client_id=client_id,
            claimant=claimant,
            defendant=defendant,
            phase=ProcessPhase(phase),
            court=court,
            status=ProcessStatus(process_status),
            entry_date=e_date,
            notes=notes,
        )
        proc = proc_service.update(process_id, data)
        return RedirectResponse(url=f"/processos/{proc.id}", status_code=http_status.HTTP_302_FOUND)
    except (DomainError, ValueError) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        proc = proc_service.get_by_id(process_id)
        client_service = ClientService(db)
        return templates.TemplateResponse(
            "processes/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "processos",
                "csrf_token": csrf_token,
                "process": proc,
                "clients": client_service.list(),
                "selected_client_id": proc.client_id,
                "phases": list(ProcessPhase),
                "statuses": list(ProcessStatus),
                "today": get_clock().today(),
                "error": str(e),
            },
            status_code=http_status.HTTP_400_BAD_REQUEST,
        )
