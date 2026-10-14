from datetime import date
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core.clock import Clock, get_clock
from app.models.calculation import Calculation
from app.models.enums import CalculationStatus, CLOSED_STATUSES
from app.models.production import ProductionRecord
from app.models.user import User
from app.repositories.goal_repo import GoalRepository
from app.repositories.user_repo import UserRepository
from app.schemas.dashboard import CalculatorProductionSummary, DashboardMetrics


class DashboardService:
    def __init__(self, db: Session, clock: Clock | None = None) -> None:
        self.db = db
        self.clock = clock or get_clock()
        self.goal_repo = GoalRepository(db)
        self.user_repo = UserRepository(db)

    def get_metrics(self, user_filter_id: int | None = None) -> DashboardMetrics:
        today = self.clock.today()
        ref_month = date(today.year, today.month, 1)

        base_calc = select(Calculation).where(Calculation.is_deleted.is_(False))
        if user_filter_id:
            base_calc = base_calc.where(
                or_(
                    Calculation.calculator_id == user_filter_id,
                    Calculation.reviewer_id == user_filter_id,
                )
            )

        # 1. Prazos Fatais dos Cálculos Abertos
        open_calcs = base_calc.where(Calculation.status.not_in(CLOSED_STATUSES))

        overdue_stmt = select(func.count(Calculation.id)).where(
            Calculation.is_deleted.is_(False),
            Calculation.status.not_in(CLOSED_STATUSES),
            Calculation.fatal_deadline < today,
        )
        if user_filter_id:
            overdue_stmt = overdue_stmt.where(
                or_(Calculation.calculator_id == user_filter_id, Calculation.reviewer_id == user_filter_id)
            )
        overdue_count = self.db.scalar(overdue_stmt) or 0

        due_today_stmt = select(func.count(Calculation.id)).where(
            Calculation.is_deleted.is_(False),
            Calculation.status.not_in(CLOSED_STATUSES),
            Calculation.fatal_deadline == today,
        )
        if user_filter_id:
            due_today_stmt = due_today_stmt.where(
                or_(Calculation.calculator_id == user_filter_id, Calculation.reviewer_id == user_filter_id)
            )
        due_today_count = self.db.scalar(due_today_stmt) or 0

        due_tomorrow_stmt = select(func.count(Calculation.id)).where(
            Calculation.is_deleted.is_(False),
            Calculation.status.not_in(CLOSED_STATUSES),
            Calculation.fatal_deadline == today.fromordinal(today.toordinal() + 1),
        )
        if user_filter_id:
            due_tomorrow_stmt = due_tomorrow_stmt.where(
                or_(Calculation.calculator_id == user_filter_id, Calculation.reviewer_id == user_filter_id)
            )
        due_tomorrow_count = self.db.scalar(due_tomorrow_stmt) or 0

        # 2. Status operacionais
        in_prog_stmt = select(func.count(Calculation.id)).where(
            Calculation.is_deleted.is_(False),
            Calculation.status == CalculationStatus.EM_ANDAMENTO.value,
        )
        if user_filter_id:
            in_prog_stmt = in_prog_stmt.where(Calculation.calculator_id == user_filter_id)
        in_progress_count = self.db.scalar(in_prog_stmt) or 0

        in_rev_stmt = select(func.count(Calculation.id)).where(
            Calculation.is_deleted.is_(False),
            Calculation.status == CalculationStatus.EM_REVISAO.value,
        )
        if user_filter_id:
            in_rev_stmt = in_rev_stmt.where(Calculation.reviewer_id == user_filter_id)
        in_review_count = self.db.scalar(in_rev_stmt) or 0

        # 3. Produção do mês
        prod_stmt = select(func.count(ProductionRecord.id)).where(
            ProductionRecord.reference_month == ref_month
        )
        if user_filter_id:
            prod_stmt = prod_stmt.where(ProductionRecord.calculator_id == user_filter_id)
        completed_this_month = self.db.scalar(prod_stmt) or 0

        # 4. Meta global
        global_goal_obj = self.goal_repo.get_goal(ref_month, user_id=None)
        global_goal = global_goal_obj.target_count if global_goal_obj else None
        global_pct = round((completed_this_month / global_goal) * 100, 1) if global_goal and global_goal > 0 else None

        # 5. Resumo por calculista
        calculators = self.user_repo.list_by_role("CALCULISTA")
        calculator_summaries: list[CalculatorProductionSummary] = []
        for calc_user in calculators:
            # ativos em andamento / correção
            act_stmt = select(func.count(Calculation.id)).where(
                Calculation.is_deleted.is_(False),
                Calculation.calculator_id == calc_user.id,
                Calculation.status.in_([
                    CalculationStatus.NAO_INICIADO.value,
                    CalculationStatus.EM_ANDAMENTO.value,
                    CalculationStatus.CORRECAO.value,
                ]),
            )
            act_count = self.db.scalar(act_stmt) or 0

            p_stmt = select(func.count(ProductionRecord.id)).where(
                ProductionRecord.calculator_id == calc_user.id,
                ProductionRecord.reference_month == ref_month,
            )
            completed_user = self.db.scalar(p_stmt) or 0

            u_goal_obj = self.goal_repo.get_goal(ref_month, user_id=calc_user.id)
            u_goal = u_goal_obj.target_count if u_goal_obj else None
            u_pct = round((completed_user / u_goal) * 100, 1) if u_goal and u_goal > 0 else None

            calculator_summaries.append(
                CalculatorProductionSummary(
                    calculator_id=calc_user.id,
                    calculator_name=calc_user.name,
                    active_count=act_count,
                    completed_this_month=completed_user,
                    goal=u_goal,
                    completion_percentage=u_pct,
                )
            )

        return DashboardMetrics(
            overdue_count=overdue_count,
            due_today_count=due_today_count,
            due_tomorrow_count=due_tomorrow_count,
            in_progress_count=in_progress_count,
            in_review_count=in_review_count,
            completed_this_month_count=completed_this_month,
            global_goal=global_goal,
            global_progress_percentage=global_pct,
            calculator_summaries=calculator_summaries,
        )
