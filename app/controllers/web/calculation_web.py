from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Form, HTTPException, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user, require_role, verify_csrf
from app.controllers.web.templates import templates
from app.core.clock import get_clock
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.core.errors import DomainError, PermissionDeniedError
from app.core.permissions import can_view_calculation
from app.models.enums import CalculationStatus, Priority, RoleCode
from app.repositories.history_repo import HistoryRepository
from app.schemas.auth import UserSessionData
from app.schemas.calculation import CalculationCreate, CalculationUpdate
from app.services.calculation_service import CalculationService
from app.services.deadline_service import DeadlineService
from app.services.process_service import ProcessService
from app.services.status_workflow_service import StatusWorkflowService
from app.services.user_service import UserService

router = APIRouter(prefix="/calculos", tags=["Cálculos Web"])


@router.get("/novo", response_class=HTMLResponse)
def new_calculation_form(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    process_id: int | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    calc_service = CalculationService(db)
    proc_service = ProcessService(db)
    user_service = UserService(db)
    clock = get_clock()

    selected_process = proc_service.get_by_id(process_id) if process_id else None
    processes = proc_service.list() if not selected_process else []

    return templates.TemplateResponse(
        "calculations/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "agenda",
            "csrf_token": csrf_token,
            "calculation": None,
            "selected_process": selected_process,
            "processes": processes,
            "calculation_types": calc_service.list_types(),
            "calculators": user_service.list_calculators(),
            "reviewers": user_service.list_reviewers(),
            "priorities": list(Priority),
            "today": clock.today(),
            "error": None,
        },
    )


@router.post("/novo", dependencies=[Depends(verify_csrf)])
def create_calculation(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    process_id: Annotated[int, Form()],
    type_id: Annotated[int, Form()],
    fatal_deadline: Annotated[str, Form()],
    received_date: Annotated[str, Form()] = "",
    internal_deadline: Annotated[str | None, Form()] = None,
    calculator_id: Annotated[int | None, Form()] = None,
    reviewer_id: Annotated[int | None, Form()] = None,
    priority: Annotated[str, Form()] = Priority.NORMAL.value,
    description: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
):
    calc_service = CalculationService(db)
    try:
        r_date = date.fromisoformat(received_date) if received_date else get_clock().today()
        f_date = date.fromisoformat(fatal_deadline)
        i_date = date.fromisoformat(internal_deadline) if internal_deadline else None

        data = CalculationCreate(
            process_id=process_id,
            type_id=type_id,
            calculator_id=calculator_id if calculator_id else None,
            reviewer_id=reviewer_id if reviewer_id else None,
            priority=Priority(priority),
            received_date=r_date,
            internal_deadline=i_date,
            fatal_deadline=f_date,
            description=description,
            notes=notes,
        )
        saved = calc_service.create(data, current_user_id=current_user.id)
        return RedirectResponse(url=f"/calculos/{saved.id}", status_code=status.HTTP_302_FOUND)
    except (DomainError, ValueError) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        proc_service = ProcessService(db)
        user_service = UserService(db)
        return templates.TemplateResponse(
            "calculations/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "agenda",
                "csrf_token": csrf_token,
                "calculation": None,
                "selected_process": proc_service.get_by_id(process_id),
                "processes": [],
                "calculation_types": calc_service.list_types(),
                "calculators": user_service.list_calculators(),
                "reviewers": user_service.list_reviewers(),
                "priorities": list(Priority),
                "today": get_clock().today(),
                "error": str(e),
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.get("/{calculation_id}", response_class=HTMLResponse)
def calculation_detail(
    request: Request,
    calculation_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    calc_service = CalculationService(db)
    workflow_service = StatusWorkflowService(db)
    history_repo = HistoryRepository(db)
    deadline_service = DeadlineService()
    clock = get_clock()

    calc = calc_service.get_by_id(calculation_id)
    if not can_view_calculation(
        user_id=current_user.id,
        user_roles=current_user.roles,
        calculator_id=calc.calculator_id,
        reviewer_id=calc.reviewer_id,
    ):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Acesso não autorizado para visualizar este cálculo.",
        )

    history = history_repo.list_by_calculation(calculation_id)
    allowed_transitions = workflow_service.get_allowed_transitions(
        calc, user_id=current_user.id, user_roles=current_user.roles
    )

    return templates.TemplateResponse(
        "calculations/detail.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "agenda",
            "csrf_token": csrf_token,
            "calculation": calc,
            "history": history,
            "allowed_transitions": allowed_transitions,
            "deadline_service": deadline_service,
            "today": clock.today(),
        },
    )


@router.get("/{calculation_id}/editar", response_class=HTMLResponse)
def edit_calculation_form(
    request: Request,
    calculation_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    calc_service = CalculationService(db)
    user_service = UserService(db)
    calc = calc_service.get_by_id(calculation_id)
    clock = get_clock()

    return templates.TemplateResponse(
        "calculations/form.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "agenda",
            "csrf_token": csrf_token,
            "calculation": calc,
            "selected_process": calc.process,
            "processes": [],
            "calculation_types": calc_service.list_types(),
            "calculators": user_service.list_calculators(),
            "reviewers": user_service.list_reviewers(),
            "priorities": list(Priority),
            "today": clock.today(),
            "error": None,
        },
    )


@router.post("/{calculation_id}/editar", dependencies=[Depends(verify_csrf)])
def update_calculation(
    request: Request,
    calculation_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    type_id: Annotated[int, Form()],
    fatal_deadline: Annotated[str, Form()],
    received_date: Annotated[str, Form()] = "",
    internal_deadline: Annotated[str | None, Form()] = None,
    calculator_id: Annotated[int | None, Form()] = None,
    reviewer_id: Annotated[int | None, Form()] = None,
    priority: Annotated[str, Form()] = Priority.NORMAL.value,
    description: Annotated[str | None, Form()] = None,
    notes: Annotated[str | None, Form()] = None,
):
    calc_service = CalculationService(db)
    try:
        r_date = date.fromisoformat(received_date) if received_date else None
        f_date = date.fromisoformat(fatal_deadline) if fatal_deadline else None
        i_date = date.fromisoformat(internal_deadline) if internal_deadline else None

        data = CalculationUpdate(
            type_id=type_id,
            calculator_id=calculator_id if calculator_id else None,
            reviewer_id=reviewer_id if reviewer_id else None,
            priority=Priority(priority),
            received_date=r_date,
            internal_deadline=i_date,
            fatal_deadline=f_date,
            description=description,
            notes=notes,
        )
        calc_service.update(calculation_id, data, current_user_id=current_user.id)
        return RedirectResponse(url=f"/calculos/{calculation_id}", status_code=status.HTTP_302_FOUND)
    except (DomainError, ValueError) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        user_service = UserService(db)
        calc = calc_service.get_by_id(calculation_id)
        return templates.TemplateResponse(
            "calculations/form.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "agenda",
                "csrf_token": csrf_token,
                "calculation": calc,
                "selected_process": calc.process,
                "processes": [],
                "calculation_types": calc_service.list_types(),
                "calculators": user_service.list_calculators(),
                "reviewers": user_service.list_reviewers(),
                "priorities": list(Priority),
                "today": get_clock().today(),
                "error": str(e),
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/{calculation_id}/status", dependencies=[Depends(verify_csrf)])
def change_calculation_status(
    request: Request,
    calculation_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
    target_status: Annotated[str, Form()],
    reason_notes: Annotated[str | None, Form()] = None,
):
    workflow_service = StatusWorkflowService(db)
    try:
        status_enum = CalculationStatus(target_status)
        workflow_service.change_status(
            calculation_id=calculation_id,
            target_status=status_enum,
            user_id=current_user.id,
            user_roles=current_user.roles,
            reason_notes=reason_notes,
        )
        return RedirectResponse(url=f"/calculos/{calculation_id}", status_code=status.HTTP_302_FOUND)
    except DomainError as e:
        # Em caso de erro na transição, redireciona exibindo mensagem ou renderiza erro
        return RedirectResponse(url=f"/calculos/{calculation_id}", status_code=status.HTTP_302_FOUND)
