from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Form, Request, status
from fastapi.responses import HTMLResponse, RedirectResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import require_role, verify_csrf
from app.controllers.web.templates import templates
from app.core.clock import get_clock
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.core.errors import DomainError
from app.models.enums import RoleCode
from app.repositories.goal_repo import GoalRepository
from app.schemas.auth import UserSessionData
from app.schemas.calculation import CalculationTypeCreate, CalculationTypeUpdate
from app.schemas.user import UserCreate
from app.services.calculation_service import CalculationService
from app.services.user_service import UserService

router = APIRouter(prefix="/admin", tags=["Administração Web"])


# 1. Tipos de Cálculo
@router.get("/tipos-calculo", response_class=HTMLResponse)
def list_types(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    calc_service = CalculationService(db)
    types = calc_service.list_types(active_only=False)

    return templates.TemplateResponse(
        "admin/types.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "admin_types",
            "csrf_token": csrf_token,
            "calculation_types": types,
        },
    )


@router.post("/tipos-calculo", dependencies=[Depends(verify_csrf)])
def create_type(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
    name: Annotated[str, Form()],
):
    calc_service = CalculationService(db)
    try:
        calc_service.create_type(CalculationTypeCreate(name=name))
        return RedirectResponse(url="/admin/tipos-calculo", status_code=status.HTTP_302_FOUND)
    except (DomainError, ValueError, Exception) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        types = calc_service.list_types(active_only=False)
        error_msg = str(e)
        if "UniqueViolation" in error_msg or "IntegrityError" in type(e).__name__:
            error_msg = "Já existe um tipo de cálculo cadastrado com este nome ou identificador."
        return templates.TemplateResponse(
            "admin/types.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "admin_types",
                "csrf_token": csrf_token,
                "calculation_types": types,
                "error": error_msg,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/tipos-calculo/{type_id}/toggle", dependencies=[Depends(verify_csrf)])
def toggle_type_active(
    type_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
):
    calc_service = CalculationService(db)
    ctype = calc_service.repo.get_type_by_id(type_id)
    if ctype:
        calc_service.update_type(type_id, CalculationTypeUpdate(is_active=not ctype.is_active))
    return RedirectResponse(url="/admin/tipos-calculo", status_code=status.HTTP_302_FOUND)


# 2. Usuários e Perfis
@router.get("/usuarios", response_class=HTMLResponse)
def list_users(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    user_service = UserService(db)
    users = user_service.list_all(active_only=False)
    roles = user_service.repo.list_roles()

    return templates.TemplateResponse(
        "admin/users.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "admin_users",
            "csrf_token": csrf_token,
            "users": users,
            "available_roles": roles,
            "error": None,
        },
    )


@router.post("/usuarios", dependencies=[Depends(verify_csrf)])
def create_user(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
    name: Annotated[str, Form()],
    email: Annotated[str, Form()],
    password: Annotated[str, Form()],
    roles: Annotated[list[str], Form()] = [],
):
    user_service = UserService(db)
    try:
        if not roles:
            raise DomainError("Selecione ao menos um perfil de acesso para o novo usuário.")
        user_service.create(UserCreate(name=name, email=email, password=password, role_codes=roles))
        return RedirectResponse(url="/admin/usuarios", status_code=status.HTTP_302_FOUND)
    except (DomainError, ValueError, Exception) as e:
        settings = get_settings()
        session_token = request.cookies.get(settings.session_cookie_name, "")
        csrf_token = generate_csrf_token(session_token)
        users = user_service.list_all(active_only=False)
        available_roles = user_service.repo.list_roles()
        error_msg = str(e)
        if hasattr(e, "errors"):
            try:
                error_msg = "; ".join(err.get("msg", str(err)) for err in e.errors())
            except Exception:
                error_msg = str(e)
        elif "UniqueViolation" in error_msg or "IntegrityError" in type(e).__name__:
            error_msg = "Já existe um usuário cadastrado com este e-mail."

        return templates.TemplateResponse(
            "admin/users.html",
            {
                "request": request,
                "current_user": current_user,
                "active_menu": "admin_users",
                "csrf_token": csrf_token,
                "users": users,
                "available_roles": available_roles,
                "error": error_msg,
            },
            status_code=status.HTTP_400_BAD_REQUEST,
        )


@router.post("/usuarios/{user_id}/toggle", dependencies=[Depends(verify_csrf)])
def toggle_user_active(
    user_id: int,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
):
    user_service = UserService(db)
    user = user_service.get_by_id(user_id)
    if user and user.id != current_user.id:
        user.is_active = not user.is_active
        db.commit()
    return RedirectResponse(url="/admin/usuarios", status_code=status.HTTP_302_FOUND)


# 3. Metas Mensais
@router.get("/metas", response_class=HTMLResponse)
def goals_view(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
    month: int | None = None,
    year: int | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    today = get_clock().today()
    sel_month = month or today.month
    sel_year = year or today.year
    ref_month = date(sel_year, sel_month, 1)

    user_service = UserService(db)
    goal_repo = GoalRepository(db)

    calculators = user_service.list_calculators()
    existing_goals = goal_repo.list_goals_for_month(ref_month)

    global_goal = None
    goals_by_user = {}
    for g in existing_goals:
        if g.user_id is None:
            global_goal = g
        else:
            goals_by_user[g.user_id] = g

    return templates.TemplateResponse(
        "admin/goals.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "admin_goals",
            "csrf_token": csrf_token,
            "selected_month": sel_month,
            "selected_year": sel_year,
            "global_goal": global_goal,
            "calculators": calculators,
            "goals_by_user": goals_by_user,
        },
    )


@router.post("/metas", dependencies=[Depends(verify_csrf)])
def set_goal(
    request: Request,
    month: Annotated[int, Form()],
    year: Annotated[int, Form()],
    target_count: Annotated[int, Form()],
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.ADMIN))],
    user_id: Annotated[str, Form()] = "",
):
    goal_repo = GoalRepository(db)
    ref_month = date(year, month, 1)
    target_user_id = int(user_id) if user_id.strip() else None

    goal_repo.set_goal(ref_month, target_user_id, target_count)
    return RedirectResponse(url=f"/admin/metas?month={month}&year={year}", status_code=status.HTTP_302_FOUND)
