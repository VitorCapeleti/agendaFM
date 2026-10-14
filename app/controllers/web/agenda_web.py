from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user
from app.controllers.web.templates import templates
from app.core.clock import get_clock
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.models.enums import CalculationStatus
from app.schemas.auth import UserSessionData
from app.services.calculation_service import CalculationService
from app.services.client_service import ClientService
from app.services.deadline_service import DeadlineService
from app.services.user_service import UserService

router = APIRouter(prefix="/agenda", tags=["Agenda Web"])


@router.get("", response_class=HTMLResponse)
def agenda_view(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
    view: str = "calendar",
    client_id: int | None = None,
    calculator_id: int | None = None,
    status: str | None = None,
    type_id: int | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    calc_service = CalculationService(db)
    client_service = ClientService(db)
    user_service = UserService(db)
    deadline_service = DeadlineService()
    clock = get_clock()

    # Se for calculista ou revisor simples, restringe aos próprios cálculos
    assigned_user_id = None
    if not current_user.is_coordenador:
        assigned_user_id = current_user.id

    calculations = []
    if view == "list":
        calculations = calc_service.list(
            client_id=client_id,
            calculator_id=calculator_id,
            status=status,
            type_id=type_id,
            assigned_user_id=assigned_user_id,
        )

    return templates.TemplateResponse(
        "agenda/index.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "agenda",
            "csrf_token": csrf_token,
            "view_mode": view,
            "clients": client_service.list(),
            "calculators": user_service.list_calculators(),
            "statuses": list(CalculationStatus),
            "calculation_types": calc_service.list_types(),
            "calculations": calculations,
            "selected_client_id": client_id,
            "selected_calculator_id": calculator_id,
            "selected_status": status,
            "selected_type_id": type_id,
            "deadline_service": deadline_service,
            "today": clock.today(),
        },
    )
