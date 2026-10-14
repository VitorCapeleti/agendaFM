from datetime import date

from app.models.calculation import Calculation, CalculationType
from app.models.client import Client
from app.models.enums import CalculationStatus, Priority, ProcessPhase, ProcessStatus
from app.models.process import Process
from app.models.user import User


def test_entities_relationships_and_integrity(db_session):
    """Cenários C01, C02 e C03:

    - Um cliente pode possuir vários processos.
    - Um processo pode possuir vários cálculos.
    - Cada cálculo mantém seus próprios prazos e responsáveis.
    """
    # 1. Criação do Cliente com múltiplos processos (C01)
    client = Client(name="Escritório Alfa Advogados", is_active=True)
    db_session.add(client)
    db_session.flush()

    proc1 = Process(
        number="1111-01",
        client_id=client.id,
        claimant="Reclamante 1",
        phase=ProcessPhase.LIQUIDACAO.value,
        status=ProcessStatus.ATIVO.value,
        entry_date=date(2026, 10, 1),
    )
    proc2 = Process(
        number="2222-02",
        client_id=client.id,
        claimant="Reclamante 2",
        phase=ProcessPhase.CONHECIMENTO.value,
        status=ProcessStatus.ATIVO.value,
        entry_date=date(2026, 10, 5),
    )
    db_session.add_all([proc1, proc2])
    db_session.flush()

    assert len(client.processes) == 2

    # 2. Criação de múltiplos cálculos em um processo (C02)
    type1 = CalculationType(name="Provisão", is_active=True)
    type2 = CalculationType(name="Sentença", is_active=True)
    db_session.add_all([type1, type2])
    db_session.flush()

    user1 = User(name="Calculista 1", email="c1@test.com", password_hash="hash")
    user2 = User(name="Calculista 2", email="c2@test.com", password_hash="hash")
    db_session.add_all([user1, user2])
    db_session.flush()

    # Cada cálculo mantém seus próprios prazos e responsáveis (C03)
    calc1 = Calculation(
        process_id=proc1.id,
        type_id=type1.id,
        calculator_id=user1.id,
        priority=Priority.NORMAL.value,
        status=CalculationStatus.NAO_INICIADO.value,
        received_date=date(2026, 10, 10),
        internal_deadline=date(2026, 10, 15),
        fatal_deadline=date(2026, 10, 20),
    )
    calc2 = Calculation(
        process_id=proc1.id,
        type_id=type2.id,
        calculator_id=user2.id,
        priority=Priority.URGENTE.value,
        status=CalculationStatus.EM_ANDAMENTO.value,
        received_date=date(2026, 10, 12),
        internal_deadline=date(2026, 10, 14),
        fatal_deadline=date(2026, 10, 16),
    )
    db_session.add_all([calc1, calc2])
    db_session.flush()

    assert len(proc1.calculations) == 2
    assert calc1.fatal_deadline != calc2.fatal_deadline
    assert calc1.calculator_id != calc2.calculator_id
    assert calc1.priority != calc2.priority
