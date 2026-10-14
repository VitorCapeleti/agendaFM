from datetime import date
from pydantic import BaseModel


# Relatório 1: Produção por Calculista
class CalculatorProductionReportItem(BaseModel):
    calculator_id: int
    calculator_name: str
    completed_count: int
    goal: int | None
    completion_percentage: float | None


class CalculatorProductionReport(BaseModel):
    reference_month: date
    items: list[CalculatorProductionReportItem]
    total_completed: int


# Relatório 2: Casos (Processos) por Cliente
class ClientProcessesReportItem(BaseModel):
    client_id: int
    client_name: str
    active_process_count: int
    new_in_month_count: int


class ClientProcessesReport(BaseModel):
    reference_month: date
    items: list[ClientProcessesReportItem]
    total_active_processes: int


# Relatório 3: Cálculos por Cliente no Mês
class ClientCalculationsReportItem(BaseModel):
    client_id: int
    client_name: str
    calculations_count: int


class ClientCalculationsReport(BaseModel):
    reference_month: date
    items: list[ClientCalculationsReportItem]
    total_calculations: int
