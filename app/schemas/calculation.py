from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models.enums import CalculationStatus, Priority
from app.schemas.process import ProcessRead
from app.schemas.user import UserRead


class CalculationTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_active: bool


class CalculationTypeCreate(BaseModel):
    name: str = Field(min_length=2, max_length=100)


class CalculationTypeUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=2, max_length=100)
    is_active: bool | None = None


class CalculationCreate(BaseModel):
    process_id: int
    type_id: int
    calculator_id: int | None = None
    reviewer_id: int | None = None
    priority: Priority = Priority.NORMAL
    received_date: date
    internal_deadline: date | None = None
    fatal_deadline: date
    description: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_deadlines(self) -> "CalculationCreate":
        if self.internal_deadline and self.internal_deadline > self.fatal_deadline:
            raise ValueError("O prazo interno não pode ser posterior ao prazo fatal.")
        return self


class CalculationUpdate(BaseModel):
    type_id: int | None = None
    calculator_id: int | None = None
    reviewer_id: int | None = None
    priority: Priority | None = None
    received_date: date | None = None
    internal_deadline: date | None = None
    fatal_deadline: date | None = None
    description: str | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_deadlines(self) -> "CalculationUpdate":
        if self.internal_deadline and self.fatal_deadline and self.internal_deadline > self.fatal_deadline:
            raise ValueError("O prazo interno não pode ser posterior ao prazo fatal.")
        return self


class CalculationHistoryRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    action: str
    field_name: str | None
    old_value: str | None
    new_value: str | None
    created_at: datetime
    user: UserRead | None = None


class CalculationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    process_id: int
    type_id: int
    calculator_id: int | None
    reviewer_id: int | None
    priority: str
    status: str
    received_date: date
    internal_deadline: date | None
    fatal_deadline: date
    description: str | None
    notes: str | None
    first_completed_at: datetime | None
    created_at: datetime
    process: ProcessRead | None = None
    calculation_type: CalculationTypeRead | None = None
    calculator: UserRead | None = None
    reviewer: UserRead | None = None
