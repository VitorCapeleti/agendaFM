from calendar import monthrange
from datetime import date
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.client import Client
from app.models.process import Process
from app.models.production import ProductionRecord
from app.models.user import User
from app.repositories.client_repo import ClientRepository
from app.repositories.goal_repo import GoalRepository
from app.repositories.user_repo import UserRepository
from app.schemas.report import (
    CalculatorProductionReport,
    CalculatorProductionReportItem,
    ClientCalculationsReport,
    ClientCalculationsReportItem,
    ClientProcessesReport,
    ClientProcessesReportItem,
)


class ReportService:
    def __init__(self, db: Session) -> None:
        self.db = db
        self.user_repo = UserRepository(db)
        self.client_repo = ClientRepository(db)
        self.goal_repo = GoalRepository(db)

    def get_calculator_production_report(self, year: int, month: int) -> CalculatorProductionReport:
        ref_month = date(year, month, 1)
        calculators = self.user_repo.list_by_role("CALCULISTA")

        items: list[CalculatorProductionReportItem] = []
        total_completed = 0

        for calc_user in calculators:
            stmt = select(func.count(ProductionRecord.id)).where(
                ProductionRecord.calculator_id == calc_user.id,
                ProductionRecord.reference_month == ref_month,
            )
            count = self.db.scalar(stmt) or 0
            total_completed += count

            goal_obj = self.goal_repo.get_goal(ref_month, user_id=calc_user.id)
            goal = goal_obj.target_count if goal_obj else None
            pct = round((count / goal) * 100, 1) if goal and goal > 0 else None

            items.append(
                CalculatorProductionReportItem(
                    calculator_id=calc_user.id,
                    calculator_name=calc_user.name,
                    completed_count=count,
                    goal=goal,
                    completion_percentage=pct,
                )
            )

        items.sort(key=lambda x: x.completed_count, reverse=True)
        return CalculatorProductionReport(
            reference_month=ref_month,
            items=items,
            total_completed=total_completed,
        )

    def get_client_processes_report(self, year: int, month: int) -> ClientProcessesReport:
        ref_month = date(year, month, 1)
        _, last_day = monthrange(year, month)
        end_of_month = date(year, month, last_day)

        clients = self.client_repo.list(active_only=False)
        items: list[ClientProcessesReportItem] = []
        total_active = 0

        for client in clients:
            # Processos ativos até o mês
            stmt_active = select(func.count(Process.id)).where(
                Process.client_id == client.id,
                Process.is_active.is_(True),
                Process.entry_date <= end_of_month,
            )
            active_count = self.db.scalar(stmt_active) or 0

            # Novos processos que deram entrada neste mês
            stmt_new = select(func.count(Process.id)).where(
                Process.client_id == client.id,
                Process.entry_date >= ref_month,
                Process.entry_date <= end_of_month,
            )
            new_count = self.db.scalar(stmt_new) or 0

            if active_count > 0 or new_count > 0:
                total_active += active_count
                items.append(
                    ClientProcessesReportItem(
                        client_id=client.id,
                        client_name=client.name,
                        active_process_count=active_count,
                        new_in_month_count=new_count,
                    )
                )

        items.sort(key=lambda x: x.active_process_count, reverse=True)
        return ClientProcessesReport(
            reference_month=ref_month,
            items=items,
            total_active_processes=total_active,
        )

    def get_client_calculations_report(self, year: int, month: int) -> ClientCalculationsReport:
        ref_month = date(year, month, 1)
        clients = self.client_repo.list(active_only=False)
        items: list[ClientCalculationsReportItem] = []
        total_calcs = 0

        for client in clients:
            stmt = select(func.count(ProductionRecord.id)).where(
                ProductionRecord.client_id == client.id,
                ProductionRecord.reference_month == ref_month,
            )
            count = self.db.scalar(stmt) or 0
            if count > 0:
                total_calcs += count
                items.append(
                    ClientCalculationsReportItem(
                        client_id=client.id,
                        client_name=client.name,
                        calculations_count=count,
                    )
                )

        items.sort(key=lambda x: x.calculations_count, reverse=True)
        return ClientCalculationsReport(
            reference_month=ref_month,
            items=items,
            total_calculations=total_calcs,
        )
