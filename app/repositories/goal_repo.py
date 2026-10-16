from collections.abc import Sequence
from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from app.models.goal import ProductionGoal


class GoalRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_goal(self, reference_month: date, user_id: int | None = None) -> ProductionGoal | None:
        stmt = (
            select(ProductionGoal)
            .options(joinedload(ProductionGoal.user))
            .where(
                ProductionGoal.reference_month == reference_month,
                ProductionGoal.user_id == user_id,
            )
        )
        return self.db.scalars(stmt).unique().first()

    def list_goals_for_month(self, reference_month: date) -> Sequence[ProductionGoal]:
        stmt = (
            select(ProductionGoal)
            .options(joinedload(ProductionGoal.user))
            .where(ProductionGoal.reference_month == reference_month)
            .order_by(ProductionGoal.user_id.nullsfirst())
        )
        return self.db.scalars(stmt).unique().all()

    def set_goal(self, reference_month: date, user_id: int | None, target_count: int) -> ProductionGoal:
        goal = self.get_goal(reference_month, user_id)
        if goal:
            goal.target_count = target_count
        else:
            goal = ProductionGoal(
                reference_month=reference_month,
                user_id=user_id,
                target_count=target_count,
            )
            self.db.add(goal)
        self.db.commit()
        self.db.refresh(goal)
        return goal
