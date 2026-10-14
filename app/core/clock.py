"""Fonte única de tempo da aplicação.

Todas as regras que dependem de "hoje" (classificação de prazos, mês de
produção) recebem um ``Clock``. Nos testes ele é substituído por ``FixedClock``.
"""

from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

from app.core.config import get_settings


class Clock:
    def __init__(self, tz: ZoneInfo | None = None) -> None:
        self.tz = tz or get_settings().tz

    def now(self) -> datetime:
        """Instante atual com fuso UTC (para persistência)."""
        return datetime.now(UTC)

    def local_now(self) -> datetime:
        return self.now().astimezone(self.tz)

    def today(self) -> date:
        """Data civil atual no fuso do escritório."""
        return self.local_now().date()


class FixedClock(Clock):
    def __init__(self, instant: datetime, tz: ZoneInfo | None = None) -> None:
        super().__init__(tz)
        if instant.tzinfo is None:
            raise ValueError("FixedClock exige datetime com fuso horário")
        self._instant = instant

    def now(self) -> datetime:
        return self._instant.astimezone(UTC)

    def set(self, instant: datetime) -> None:
        self._instant = instant


_default_clock = Clock()


def get_clock() -> Clock:
    return _default_clock
