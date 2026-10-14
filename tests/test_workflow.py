from datetime import UTC, date, datetime
import pytest

from app.core.clock import FixedClock
from app.core.errors import InvalidTransitionError, ValidationError
from app.models.calculation import Calculation, CalculationType
from app.models.client import Client
from app.models.enums import CalculationStatus, Priority, ProcessPhase, ProcessStatus
from app.models.process import Process
from app.models.production import ProductionRecord
from app.models.user import Role, User, UserRole
from app.services.status_workflow_service import StatusWorkflowService


def _setup_entities(db):
    calc_role = Role(code="CALCULISTA", name="Calculista")
    rev_role = Role(code="REVISOR", name="Revisor")
    coord_role = Role(code="COORDENADOR", name="Coordenador")
    db.add_all([calc_role, rev_role, coord_role])
    db.flush()

    calc_user = User(name="Calculista Teste", email="calc@test.com", password_hash="hash")
    rev_user = User(name="Revisor Teste", email="rev@test.com", password_hash="hash")
    coord_user = User(name="Coord Teste", email="coord@test.com", password_hash="hash")
    db.add_all([calc_user, rev_user, coord_user])
    db.flush()

    db.add(UserRole(user_id=calc_user.id, role_id=calc_role.id))
    db.add(UserRole(user_id=rev_user.id, role_id=rev_role.id))
    db.add(UserRole(user_id=coord_user.id, role_id=coord_role.id))

    client = Client(name="Cliente Teste", is_active=True)
    db.add(client)
    db.flush()

    process = Process(
        number="0001-TEST",
        client_id=client.id,
        claimant="Reclamante Teste",
        phase=ProcessPhase.LIQUIDACAO.value,
        status=ProcessStatus.ATIVO.value,
        entry_date=date(2026, 10, 1),
    )
    db.add(process)
    db.flush()

    ctype = CalculationType(name="Sentença Teste", is_active=True)
    db.add(ctype)
    db.flush()

    calc = Calculation(
        process_id=process.id,
        type_id=ctype.id,
        calculator_id=calc_user.id,
        reviewer_id=rev_user.id,
        priority=Priority.NORMAL.value,
        status=CalculationStatus.NAO_INICIADO.value,
        received_date=date(2026, 10, 10),
        fatal_deadline=date(2026, 10, 20),
    )
    db.add(calc)
    db.flush()
    return calc, calc_user, rev_user, coord_user


def test_status_transitions_validation(db_session):
    """Cenário C07: As transições de status respeitam as regras implementadas."""
    calc, calc_user, rev_user, coord_user = _setup_entities(db_session)
    wf = StatusWorkflowService(db_session)

    # Não iniciado -> Em andamento (Válido)
    updated = wf.change_status(calc.id, CalculationStatus.EM_ANDAMENTO, calc_user.id, ["CALCULISTA"])
    assert updated.status == CalculationStatus.EM_ANDAMENTO.value

    # Em andamento -> Concluído direto (Inválido)
    with pytest.raises(InvalidTransitionError):
        wf.change_status(calc.id, CalculationStatus.CONCLUIDO, calc_user.id, ["CALCULISTA"])

    # Em andamento -> Em revisão (Válido)
    updated = wf.change_status(calc.id, CalculationStatus.EM_REVISAO, calc_user.id, ["CALCULISTA"])
    assert updated.status == CalculationStatus.EM_REVISAO.value


def test_first_completion_creates_single_production_record(db_session):
    """Cenário C08: A primeira conclusão gera exatamente um registro de produção."""
    calc, calc_user, rev_user, coord_user = _setup_entities(db_session)
    clock = FixedClock(datetime(2026, 10, 15, 14, 0, 0, tzinfo=UTC))
    wf = StatusWorkflowService(db_session, clock=clock)

    wf.change_status(calc.id, CalculationStatus.EM_ANDAMENTO, calc_user.id, ["CALCULISTA"])
    wf.change_status(calc.id, CalculationStatus.EM_REVISAO, calc_user.id, ["CALCULISTA"])
    wf.change_status(calc.id, CalculationStatus.CONCLUIDO, rev_user.id, ["REVISOR"])

    prod_records = db_session.query(ProductionRecord).filter(ProductionRecord.calculation_id == calc.id).all()
    assert len(prod_records) == 1
    assert prod_records[0].calculator_id == calc_user.id
    assert prod_records[0].reference_month == date(2026, 10, 1)


def test_reopening_and_correction_does_not_duplicate_production(db_session):
    """Cenário C09: Reabertura, revisão e correção não duplicam a produção."""
    calc, calc_user, rev_user, coord_user = _setup_entities(db_session)
    clock = FixedClock(datetime(2026, 10, 15, 14, 0, 0, tzinfo=UTC))
    wf = StatusWorkflowService(db_session, clock=clock)

    # 1. Primeira conclusão
    wf.change_status(calc.id, CalculationStatus.EM_ANDAMENTO, calc_user.id, ["CALCULISTA"])
    wf.change_status(calc.id, CalculationStatus.EM_REVISAO, calc_user.id, ["CALCULISTA"])
    wf.change_status(calc.id, CalculationStatus.CONCLUIDO, rev_user.id, ["REVISOR"])

    # 2. Reabertura pelo coordenador para revisão
    wf.change_status(calc.id, CalculationStatus.EM_REVISAO, coord_user.id, ["COORDENADOR"])
    # 3. Revisor devolve para correção
    wf.change_status(calc.id, CalculationStatus.CORRECAO, rev_user.id, ["REVISOR"])
    # 4. Calculista envia para revisão de novo
    wf.change_status(calc.id, CalculationStatus.EM_REVISAO, calc_user.id, ["CALCULISTA"])
    # 5. Segunda conclusão
    wf.change_status(calc.id, CalculationStatus.CONCLUIDO, rev_user.id, ["REVISOR"])

    prod_records = db_session.query(ProductionRecord).filter(ProductionRecord.calculation_id == calc.id).all()
    assert len(prod_records) == 1, "A produção DEVE ser exatamente 1 após o ciclo de reabertura e correção"
