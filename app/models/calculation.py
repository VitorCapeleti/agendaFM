from datetime import date, datetime
from typing import TYPE_CHECKING

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.core.db import Base
from app.models.enums import CalculationStatus, Priority

if TYPE_CHECKING:
    from app.models.history import CalculationHistory
    from app.models.process import Process
    from app.models.production import ProductionRecord
    from app.models.user import User


class CalculationType(Base):
    __tablename__ = "calculation_types"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False, index=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    calculations: Mapped[list["Calculation"]] = relationship("Calculation", back_populates="calculation_type")


class Calculation(Base):
    __tablename__ = "calculations"
    __table_args__ = (
        CheckConstraint(
            "internal_deadline IS NULL OR internal_deadline <= fatal_deadline",
            name="ck_calculations_internal_before_fatal",
        ),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    process_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("processes.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    type_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("calculation_types.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    calculator_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    reviewer_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True, index=True
    )
    priority: Mapped[str] = mapped_column(
        String(20), default=Priority.NORMAL.value, nullable=False, index=True
    )
    status: Mapped[str] = mapped_column(
        String(30), default=CalculationStatus.NAO_INICIADO.value, nullable=False, index=True
    )
    received_date: Mapped[date] = mapped_column(Date, nullable=False)
    internal_deadline: Mapped[date | None] = mapped_column(Date, nullable=True, index=True)
    fatal_deadline: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    first_completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    is_deleted: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False, index=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now(), nullable=False
    )

    process: Mapped["Process"] = relationship("Process", back_populates="calculations")
    calculation_type: Mapped[CalculationType] = relationship("CalculationType", back_populates="calculations", lazy="joined")
    calculator: Mapped["User | None"] = relationship("User", foreign_keys=[calculator_id], lazy="joined")
    reviewer: Mapped["User | None"] = relationship("User", foreign_keys=[reviewer_id], lazy="joined")
    history_entries: Mapped[list["CalculationHistory"]] = relationship(
        "CalculationHistory", back_populates="calculation", cascade="all, delete-orphan", order_by="desc(CalculationHistory.created_at)"
    )
    production_record: Mapped["ProductionRecord | None"] = relationship(
        "ProductionRecord", back_populates="calculation", uselist=False
    )
