from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response
from fastapi.responses import HTMLResponse
from sqlalchemy.orm import Session

from app.controllers.dependencies import require_role
from app.controllers.web.templates import templates
from app.core.clock import get_clock
from app.core.config import get_settings
from app.core.csrf import generate_csrf_token
from app.core.db import get_db
from app.models.enums import RoleCode
from app.schemas.auth import UserSessionData
from app.services.excel_service import ExcelExportService
from app.services.report_service import ReportService

router = APIRouter(prefix="/relatorios", tags=["Relatórios Web"])


@router.get("", response_class=HTMLResponse)
def reports_view(
    request: Request,
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    month: int | None = None,
    year: int | None = None,
):
    settings = get_settings()
    session_token = request.cookies.get(settings.session_cookie_name, "")
    csrf_token = generate_csrf_token(session_token)

    clock = get_clock()
    today = clock.today()
    sel_month = month or today.month
    sel_year = year or today.year

    report_service = ReportService(db)
    rep_calculators = report_service.get_calculator_production_report(sel_year, sel_month)
    rep_processes = report_service.get_client_processes_report(sel_year, sel_month)
    rep_client_calcs = report_service.get_client_calculations_report(sel_year, sel_month)

    return templates.TemplateResponse(
        "reports/index.html",
        {
            "request": request,
            "current_user": current_user,
            "active_menu": "relatorios",
            "csrf_token": csrf_token,
            "selected_month": sel_month,
            "selected_year": sel_year,
            "rep_calculators": rep_calculators,
            "rep_processes": rep_processes,
            "rep_client_calcs": rep_client_calcs,
        },
    )


@router.get("/exportar/producao-calculista")
def export_calculator_production(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    month: int | None = None,
    year: int | None = None,
):
    today = get_clock().today()
    sel_month = month or today.month
    sel_year = year or today.year

    report_service = ReportService(db)
    rep = report_service.get_calculator_production_report(sel_year, sel_month)
    content = ExcelExportService.export_calculator_production(rep)

    filename = f"Producao_Calculistas_{sel_month:02d}_{sel_year}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/exportar/casos-cliente")
def export_client_processes(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    month: int | None = None,
    year: int | None = None,
):
    today = get_clock().today()
    sel_month = month or today.month
    sel_year = year or today.year

    report_service = ReportService(db)
    rep = report_service.get_client_processes_report(sel_year, sel_month)
    content = ExcelExportService.export_client_processes(rep)

    filename = f"Casos_Por_Cliente_{sel_month:02d}_{sel_year}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@router.get("/exportar/calculos-cliente")
def export_client_calculations(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(require_role(RoleCode.COORDENADOR))],
    month: int | None = None,
    year: int | None = None,
):
    today = get_clock().today()
    sel_month = month or today.month
    sel_year = year or today.year

    report_service = ReportService(db)
    rep = report_service.get_client_calculations_report(sel_year, sel_month)
    content = ExcelExportService.export_client_calculations(rep)

    filename = f"Calculos_Por_Cliente_{sel_month:02d}_{sel_year}.xlsx"
    return Response(
        content=content,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
