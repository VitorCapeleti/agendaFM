from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, Date, DateTime, ForeignKey, Integer, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import ProcessPhase, ProcessStatus

if TYPE_CHECKING:
    from app.models.calculation import Calculation
    from app.models.client import Client


class Process(Base):
    __tablename__ = "processes"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    number: Mapped[str] = mapped_column(String(50), unique=True, nullable=False, index=True)
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    claimant: Mapped[str] = mapped_column(String(200), nullable=False, index=True)  # Reclamante
    defendant: Mapped[str | None] = mapped_column(String(200), nullable=True)  # Reclamada
    phase: Mapped[str] = mapped_column(
        String(30), default=ProcessPhase.LIQUIDACAO.value, nullable=False, index=True
    )
    court: Mapped[str | None] = mapped_column(String(150), nullable=True)  # Tribunal / Vara
    status: Mapped[str] = mapped_column(
        String(30), default=ProcessStatus.ATIVO.value, nullable=False, index=True
    )
    entry_date: Mapped[date] = mapped_column(Date, nullable=False)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    client: Mapped["Client"] = relationship("Client", back_populates="processes")
    calculations: Mapped[list["Calculation"]] = relationship(
        "Calculation", back_populates="process", cascade="all, delete-orphan"
    )

    def days_since_entry(self, current_date: date) -> int:
        return max(0, (current_date - self.entry_date).days)
