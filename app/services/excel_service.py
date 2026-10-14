from io import BytesIO
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter

from app.schemas.report import (
    CalculatorProductionReport,
    ClientCalculationsReport,
    ClientProcessesReport,
)

# Estilos consistentes e elegantes para o escritório
NAVY_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
WHITE_BOLD = Font(name="Calibri", size=11, bold=True, color="FFFFFF")
HEADER_TITLE_FONT = Font(name="Calibri", size=14, bold=True, color="1E3A8A")
SUBTITLE_FONT = Font(name="Calibri", size=10, italic=True, color="4B5563")
REGULAR_FONT = Font(name="Calibri", size=11)
BOLD_FONT = Font(name="Calibri", size=11, bold=True)
TOTAL_FILL = PatternFill(start_color="F1F5F9", end_color="F1F5F9", fill_type="solid")
THIN_BORDER = Border(
    left=Side(style="thin", color="CBD5E1"),
    right=Side(style="thin", color="CBD5E1"),
    top=Side(style="thin", color="CBD5E1"),
    bottom=Side(style="thin", color="CBD5E1"),
)


def _autofit_columns(ws) -> None:
    for col in ws.columns:
        max_len = 0
        col_letter = get_column_letter(col[0].column)
        for cell in col:
            val_str = str(cell.value or "")
            if len(val_str) > max_len:
                max_len = len(val_str)
        ws.column_dimensions[col_letter].width = max(max_len + 4, 12)


class ExcelExportService:
    @staticmethod
    def export_calculator_production(report: CalculatorProductionReport) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "Produção por Calculista"
        ws.views.sheetView[0].showGridLines = True

        month_str = report.reference_month.strftime("%m/%Y")

        # Título
        ws.merge_cells("A1:E1")
        ws["A1"] = "AGENDA FM CÁLCULOS — PRODUÇÃO POR CALCULISTA"
        ws["A1"].font = HEADER_TITLE_FONT
        ws["A1"].alignment = Alignment(horizontal="left", vertical="center")

        ws.merge_cells("A2:E2")
        ws["A2"] = f"Mês de Referência: {month_str}"
        ws["A2"].font = SUBTITLE_FONT

        # Cabeçalhos
        headers = ["ID", "Calculista", "Cálculos Concluídos", "Meta do Mês", "% Atingido"]
        for col_idx, text in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=text)
            cell.fill = NAVY_FILL
            cell.font = WHITE_BOLD
            cell.alignment = Alignment(horizontal="center" if col_idx != 2 else "left", vertical="center")
            cell.border = THIN_BORDER

        # Dados
        current_row = 5
        for item in report.items:
            ws.cell(row=current_row, column=1, value=item.calculator_id).alignment = Alignment(horizontal="center")
            ws.cell(row=current_row, column=2, value=item.calculator_name).alignment = Alignment(horizontal="left")
            ws.cell(row=current_row, column=3, value=item.completed_count).alignment = Alignment(horizontal="right")
            ws.cell(row=current_row, column=4, value=item.goal if item.goal is not None else "-").alignment = Alignment(horizontal="right")
            pct_text = f"{item.completion_percentage}%" if item.completion_percentage is not None else "-"
            ws.cell(row=current_row, column=5, value=pct_text).alignment = Alignment(horizontal="right")

            for col_idx in range(1, 6):
                c = ws.cell(row=current_row, column=col_idx)
                c.font = REGULAR_FONT
                c.border = THIN_BORDER
            current_row += 1

        # Linha Total
        ws.cell(row=current_row, column=1, value="TOTAL")
        ws.cell(row=current_row, column=2, value="")
        ws.cell(row=current_row, column=3, value=report.total_completed)
        ws.cell(row=current_row, column=4, value="")
        ws.cell(row=current_row, column=5, value="")
        for col_idx in range(1, 6):
            c = ws.cell(row=current_row, column=col_idx)
            c.font = BOLD_FONT
            c.fill = TOTAL_FILL
            c.border = THIN_BORDER

        _autofit_columns(ws)
        output = BytesIO()
        wb.save(output)
        return output.getvalue()

    @staticmethod
    def export_client_processes(report: ClientProcessesReport) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "Casos por Cliente"
        ws.views.sheetView[0].showGridLines = True

        month_str = report.reference_month.strftime("%m/%Y")

        ws.merge_cells("A1:D1")
        ws["A1"] = "AGENDA FM CÁLCULOS — PROCESSOS / CASOS POR CLIENTE"
        ws["A1"].font = HEADER_TITLE_FONT

        ws.merge_cells("A2:D2")
        ws["A2"] = f"Mês de Referência: {month_str} (Contagem de processos distintos)"
        ws["A2"].font = SUBTITLE_FONT

        headers = ["ID", "Cliente", "Processos Ativos", "Novos no Mês"]
        for col_idx, text in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=text)
            cell.fill = NAVY_FILL
            cell.font = WHITE_BOLD
            cell.alignment = Alignment(horizontal="center" if col_idx != 2 else "left", vertical="center")
            cell.border = THIN_BORDER

        current_row = 5
        total_new = 0
        for item in report.items:
            ws.cell(row=current_row, column=1, value=item.client_id).alignment = Alignment(horizontal="center")
            ws.cell(row=current_row, column=2, value=item.client_name).alignment = Alignment(horizontal="left")
            ws.cell(row=current_row, column=3, value=item.active_process_count).alignment = Alignment(horizontal="right")
            ws.cell(row=current_row, column=4, value=item.new_in_month_count).alignment = Alignment(horizontal="right")
            total_new += item.new_in_month_count

            for col_idx in range(1, 5):
                c = ws.cell(row=current_row, column=col_idx)
                c.font = REGULAR_FONT
                c.border = THIN_BORDER
            current_row += 1

        ws.cell(row=current_row, column=1, value="TOTAL")
        ws.cell(row=current_row, column=2, value="")
        ws.cell(row=current_row, column=3, value=report.total_active_processes)
        ws.cell(row=current_row, column=4, value=total_new)
        for col_idx in range(1, 5):
            c = ws.cell(row=current_row, column=col_idx)
            c.font = BOLD_FONT
            c.fill = TOTAL_FILL
            c.border = THIN_BORDER

        _autofit_columns(ws)
        output = BytesIO()
        wb.save(output)
        return output.getvalue()

    @staticmethod
    def export_client_calculations(report: ClientCalculationsReport) -> bytes:
        wb = Workbook()
        ws = wb.active
        ws.title = "Cálculos por Cliente"
        ws.views.sheetView[0].showGridLines = True

        month_str = report.reference_month.strftime("%m/%Y")

        ws.merge_cells("A1:C1")
        ws["A1"] = "AGENDA FM CÁLCULOS — CÁLCULOS CONCLUÍDOS POR CLIENTE"
        ws["A1"].font = HEADER_TITLE_FONT

        ws.merge_cells("A2:C2")
        ws["A2"] = f"Mês de Referência: {month_str}"
        ws["A2"].font = SUBTITLE_FONT

        headers = ["ID", "Cliente", "Cálculos Concluídos"]
        for col_idx, text in enumerate(headers, 1):
            cell = ws.cell(row=4, column=col_idx, value=text)
            cell.fill = NAVY_FILL
            cell.font = WHITE_BOLD
            cell.alignment = Alignment(horizontal="center" if col_idx != 2 else "left", vertical="center")
            cell.border = THIN_BORDER

        current_row = 5
        for item in report.items:
            ws.cell(row=current_row, column=1, value=item.client_id).alignment = Alignment(horizontal="center")
            ws.cell(row=current_row, column=2, value=item.client_name).alignment = Alignment(horizontal="left")
            ws.cell(row=current_row, column=3, value=item.calculations_count).alignment = Alignment(horizontal="right")

            for col_idx in range(1, 4):
                c = ws.cell(row=current_row, column=col_idx)
                c.font = REGULAR_FONT
                c.border = THIN_BORDER
            current_row += 1

        ws.cell(row=current_row, column=1, value="TOTAL")
        ws.cell(row=current_row, column=2, value="")
        ws.cell(row=current_row, column=3, value=report.total_calculations)
        for col_idx in range(1, 4):
            c = ws.cell(row=current_row, column=col_idx)
            c.font = BOLD_FONT
            c.fill = TOTAL_FILL
            c.border = THIN_BORDER

        _autofit_columns(ws)
        output = BytesIO()
        wb.save(output)
        return output.getvalue()
