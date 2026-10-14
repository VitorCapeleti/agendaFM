from datetime import date, timedelta

from app.core.clock import Clock, get_clock
from app.models.enums import DeadlineCategory


class DeadlineService:
    def __init__(self, clock: Clock | None = None) -> None:
        self.clock = clock or get_clock()

    def categorize_deadline(self, target_date: date, reference_date: date | None = None) -> DeadlineCategory:
        today = reference_date or self.clock.today()
        diff = (target_date - today).days

        if diff < 0:
            return DeadlineCategory.VENCIDO
        if diff == 0:
            return DeadlineCategory.HOJE
        if diff == 1:
            return DeadlineCategory.AMANHA
        if 2 <= diff <= 3:
            return DeadlineCategory.ATE_3_DIAS
        return DeadlineCategory.FUTURO

    def get_badge_class(self, category: DeadlineCategory) -> str:
        mapping = {
            DeadlineCategory.VENCIDO: "badge-deadline-vencido",
            DeadlineCategory.HOJE: "badge-deadline-hoje",
            DeadlineCategory.AMANHA: "badge-deadline-amanha",
            DeadlineCategory.ATE_3_DIAS: "badge-deadline-ate-3-dias",
            DeadlineCategory.FUTURO: "badge-deadline-futuro",
        }
        return mapping[category]
