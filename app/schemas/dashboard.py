from pydantic import BaseModel


class CalculatorProductionSummary(BaseModel):
    calculator_id: int
    calculator_name: str
    active_count: int
    completed_this_month: int
    goal: int | None
    completion_percentage: float | None


class DashboardMetrics(BaseModel):
    overdue_count: int  # Vencidos
    due_today_count: int  # Vence hoje
    due_tomorrow_count: int  # Vence amanhã
    in_progress_count: int  # Em andamento
    in_review_count: int  # Em revisão
    completed_this_month_count: int  # Concluídos no mês
    global_goal: int | None  # Meta do escritório
    global_progress_percentage: float | None  # % meta global atingida
    calculator_summaries: list[CalculatorProductionSummary]
