from datetime import date
from typing import Annotated, Any

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.controllers.dependencies import get_current_user
from app.core.clock import get_clock
from app.core.db import get_db
from app.models.enums import CalculationStatus, DeadlineCategory
from app.schemas.auth import UserSessionData
from app.services.calculation_service import CalculationService
from app.services.deadline_service import DeadlineService

router = APIRouter(prefix="/agenda", tags=["Agenda API"])


@router.get("/events")
def get_agenda_events(
    db: Annotated[Session, Depends(get_db)],
    current_user: Annotated[UserSessionData, Depends(get_current_user)],
    start: str | None = None,
    end: str | None = None,
    client_id: int | None = None,
    calculator_id: int | None = None,
    status: str | None = None,
    type_id: int | None = None,
) -> list[dict[str, Any]]:
    calc_service = CalculationService(db)
    deadline_service = DeadlineService()
    clock = get_clock()
    today = clock.today()

    # Se for calculista ou revisor simples, restringe aos próprios cálculos
    assigned_user_id = None
    if not current_user.is_coordenador:
        assigned_user_id = current_user.id

    calcs = calc_service.list(
        client_id=client_id,
        calculator_id=calculator_id,
        status=status,
        type_id=type_id,
        assigned_user_id=assigned_user_id,
    )

    events: list[dict[str, Any]] = []

    for c in calcs:
        is_closed = c.status in (CalculationStatus.CONCLUIDO.value, CalculationStatus.ENTREGUE.value)
        claimant_short = (c.process.claimant[:15] + "...") if len(c.process.claimant) > 15 else c.process.claimant

        # 1. Evento do Prazo Fatal
        fatal_cat = deadline_service.categorize_deadline(c.fatal_deadline, today)
        if is_closed:
            color = "#10b981"  # verde concluído
        else:
            cat_colors = {
                DeadlineCategory.VENCIDO: "#ef4444",
                DeadlineCategory.HOJE: "#f97316",
                DeadlineCategory.AMANHA: "#f59e0b",
                DeadlineCategory.ATE_3_DIAS: "#0284c7",
                DeadlineCategory.FUTURO: "#64748b",
            }
            color = cat_colors[fatal_cat]

        events.append({
            "id": f"fatal-{c.id}",
            "title": f"⚠️ FATAL: {c.calculation_type.name} ({claimant_short})",
            "start": c.fatal_deadline.isoformat(),
            "allDay": True,
            "url": f"/calculos/{c.id}",
            "backgroundColor": color,
            "borderColor": color,
            "extendedProps": {
                "calculation_id": c.id,
                "kind": "FATAL",
                "status": c.status,
            },
        })

        # 2. Evento do Prazo Interno (se houver)
        if c.internal_deadline:
            internal_color = "#94a3b8" if is_closed else "#6366f1"
            events.append({
                "id": f"internal-{c.id}",
                "title": f"📌 INTERNO: {c.calculation_type.name} ({claimant_short})",
                "start": c.internal_deadline.isoformat(),
                "allDay": True,
                "url": f"/calculos/{c.id}",
                "backgroundColor": internal_color,
                "borderColor": internal_color,
                "extendedProps": {
                    "calculation_id": c.id,
                    "kind": "INTERNO",
                    "status": c.status,
                },
            })

    return events
