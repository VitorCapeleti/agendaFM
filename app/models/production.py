from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import Date, DateTime, ForeignKey, Index, Integer
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base

if TYPE_CHECKING:
    from app.models.calculation import Calculation
    from app.models.client import Client
    from app.models.user import User


class ProductionRecord(Base):
    __tablename__ = "production_records"
    __table_args__ = (
        Index("ix_production_month_calculator", "reference_month", "calculator_id"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    calculation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("calculations.id", ondelete="RESTRICT"),
        unique=True,
        nullable=False,
    )
    calculator_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    client_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("clients.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    completed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    reference_month: Mapped[date] = mapped_column(Date, nullable=False, index=True)

    calculation: Mapped["Calculation"] = relationship("Calculation", back_populates="production_record")
    calculator: Mapped["User"] = relationship("User", lazy="joined")
    client: Mapped["Client"] = relationship("Client", lazy="joined")
