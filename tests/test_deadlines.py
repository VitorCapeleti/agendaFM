from datetime import UTC, date, datetime
import pytest

from app.core.clock import FixedClock
from app.core.errors import ValidationError
from app.models.enums import DeadlineCategory, Priority
from app.schemas.calculation import CalculationCreate
from app.services.deadline_service import DeadlineService


def test_deadline_categorization_boundary_limits():
    """Cenário C05: As categorias de prazo respeitam os limites definidos sem sobreposição."""
    reference_instant = datetime(2026, 10, 15, 12, 0, 0, tzinfo=UTC)
    clock = FixedClock(reference_instant)
    service = DeadlineService(clock=clock)
    today = clock.today()  # 2026-10-15

    # 1. Vencido (ontem)
    ontem = date(2026, 10, 14)
    assert service.categorize_deadline(ontem) == DeadlineCategory.VENCIDO

    # 2. Vence hoje
    assert service.categorize_deadline(today) == DeadlineCategory.HOJE

    # 3. Vence amanhã
    amanha = date(2026, 10, 16)
    assert service.categorize_deadline(amanha) == DeadlineCategory.AMANHA

    # 4. Vence em até 3 dias (hoje + 2 e hoje + 3)
    em_2_dias = date(2026, 10, 17)
    em_3_dias = date(2026, 10, 18)
    assert service.categorize_deadline(em_2_dias) == DeadlineCategory.ATE_3_DIAS
    assert service.categorize_deadline(em_3_dias) == DeadlineCategory.ATE_3_DIAS

    # 5. Futuro (hoje + 4 em diante)
    em_4_dias = date(2026, 10, 19)
    assert service.categorize_deadline(em_4_dias) == DeadlineCategory.FUTURO


def test_internal_deadline_validation():
    """Cenário C04: Prazo interno pode ser anterior ou igual ao prazo fatal, mas nunca posterior."""
    today = date(2026, 10, 15)
    fatal = date(2026, 10, 20)

    # Válido: interno anterior ao fatal
    calc1 = CalculationCreate(
        process_id=1,
        type_id=1,
        received_date=today,
        internal_deadline=date(2026, 10, 18),
        fatal_deadline=fatal,
    )
    assert calc1.internal_deadline < calc1.fatal_deadline

    # Válido: interno igual ao fatal
    calc2 = CalculationCreate(
        process_id=1,
        type_id=1,
        received_date=today,
        internal_deadline=fatal,
        fatal_deadline=fatal,
    )
    assert calc2.internal_deadline == calc2.fatal_deadline

    # Inválido: interno posterior ao fatal
    with pytest.raises(ValueError, match="prazo interno não pode ser posterior ao prazo fatal"):
        CalculationCreate(
            process_id=1,
            type_id=1,
            received_date=today,
            internal_deadline=date(2026, 10, 21),
            fatal_deadline=fatal,
        )
