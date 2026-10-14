from datetime import UTC, date, datetime
from io import BytesIO
import openpyxl

from app.models.calculation import Calculation, CalculationType
from app.models.client import Client
from app.models.enums import CalculationStatus, Priority, ProcessPhase, ProcessStatus
from app.models.process import Process
from app.models.production import ProductionRecord
from app.models.user import Role, User, UserRole
from app.services.excel_service import ExcelExportService
from app.services.report_service import ReportService


def test_reports_distinguish_processes_from_calculations(db_session):
    """Cenário C11: Os relatórios distinguem processos de cálculos sem multiplicá-los."""
    client = Client(name="Cliente Relatório", is_active=True)
    db_session.add(client)
    db_session.flush()

    # 2 Processos
    p1 = Process(number="P1", client_id=client.id, claimant="R1", phase=ProcessPhase.LIQUIDACAO.value, status=ProcessStatus.ATIVO.value, entry_date=date(2026, 10, 1))
    p2 = Process(number="P2", client_id=client.id, claimant="R2", phase=ProcessPhase.LIQUIDACAO.value, status=ProcessStatus.ATIVO.value, entry_date=date(2026, 10, 5))
    db_session.add_all([p1, p2])
    db_session.flush()

    ctype = CalculationType(name="Sentença", is_active=True)
    calc_role = Role(code="CALCULISTA", name="Calculista")
    calc_user = User(name="Calculista Relatório", email="cr@test.com", password_hash="hash")
    db_session.add_all([ctype, calc_role, calc_user])
    db_session.flush()
    db_session.add(UserRole(user_id=calc_user.id, role_id=calc_role.id))

    # 3 Cálculos concluídos (geram produção)
    c1 = Calculation(process_id=p1.id, type_id=ctype.id, calculator_id=calc_user.id, fatal_deadline=date(2026, 10, 20), received_date=date(2026, 10, 1), status=CalculationStatus.CONCLUIDO.value)
    c2 = Calculation(process_id=p1.id, type_id=ctype.id, calculator_id=calc_user.id, fatal_deadline=date(2026, 10, 21), received_date=date(2026, 10, 1), status=CalculationStatus.CONCLUIDO.value)
    c3 = Calculation(process_id=p2.id, type_id=ctype.id, calculator_id=calc_user.id, fatal_deadline=date(2026, 10, 22), received_date=date(2026, 10, 1), status=CalculationStatus.CONCLUIDO.value)
    db_session.add_all([c1, c2, c3])
    db_session.flush()

    ref_month = date(2026, 10, 1)
    db_session.add_all([
        ProductionRecord(calculation_id=c1.id, calculator_id=calc_user.id, client_id=client.id, completed_at=datetime.now(UTC), reference_month=ref_month),
        ProductionRecord(calculation_id=c2.id, calculator_id=calc_user.id, client_id=client.id, completed_at=datetime.now(UTC), reference_month=ref_month),
        ProductionRecord(calculation_id=c3.id, calculator_id=calc_user.id, client_id=client.id, completed_at=datetime.now(UTC), reference_month=ref_month),
    ])
    db_session.flush()

    report_service = ReportService(db_session)

    # Relatório de Casos por Cliente deve contabilizar EXATAMENTE 2 processos distintos
    rep_proc = report_service.get_client_processes_report(2026, 10)
    client_item = next(item for item in rep_proc.items if item.client_id == client.id)
    assert client_item.active_process_count == 2

    # Relatório de Cálculos por Cliente deve contabilizar EXATAMENTE 3 cálculos concluídos
    rep_calc = report_service.get_client_calculations_report(2026, 10)
    calc_item = next(item for item in rep_calc.items if item.client_id == client.id)
    assert calc_item.calculations_count == 3


def test_excel_export_openpyxl_integrity(db_session):
    """Cenário C12: As exportações contêm os dados esperados e geram planilhas Excel válidas."""
    report_service = ReportService(db_session)
    rep = report_service.get_calculator_production_report(2026, 10)

    # Gera bytes do Excel
    excel_bytes = ExcelExportService.export_calculator_production(rep)
    assert len(excel_bytes) > 0

    # Lê o Excel de volta com openpyxl para verificar validade
    wb = openpyxl.load_workbook(BytesIO(excel_bytes))
    ws = wb.active
    assert ws.title == "Produção por Calculista"
    assert ws["A1"].value == "AGENDA FM CÁLCULOS — PRODUÇÃO POR CALCULISTA"
