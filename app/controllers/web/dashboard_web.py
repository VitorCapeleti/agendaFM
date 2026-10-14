from typing import Annotated

from fastapi import APIRouter, Depends, Request
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user
from app.controllers.web.templates import templates
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.schemas.auth import UserSessionData
from app.services.dashboard_service import DashboardService

router = APIRouter(tags=["Dashboard Web"])


@router.get("/dashboard", response_class=HTMLResponse)
def dashboard_view(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    dash_service = DashboardService(db)
    # Calculistas e revisores vêem seu dashboard individual; coordenadores e admin vêem geral
    user_filter_id = None if current_user.is_coordenador else current_user.id
    metrics = dash_service.get_metrics(user_filter_id=user_filter_id)

    return templates.TemplateResponse(
        "dashboard/index.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "dashboard",
            "csrf_token": csrf_token,
            "metrics": metrics,
        },
    )
