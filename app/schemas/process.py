from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models.enums import ProcessPhase, ProcessStatus
from app.schemas.client import ClientRead


class ProcessCreate(BaseModel):
    number: str = Field(min_length=5, max_length=50)
    client_id: int
    claimant: str = Field(min_length=2, max_length=200)
    defendant: str | None = Field(default=None, max_length=200)
    phase: ProcessPhase = ProcessPhase.LIQUIDACAO
    court: str | None = Field(default=None, max_length=150)
    status: ProcessStatus = ProcessStatus.ATIVO
    entry_date: date
    notes: str | None = None


class ProcessUpdate(BaseModel):
    number: str | None = Field(default=None, min_length=5, max_length=50)
    client_id: int | None = None
    claimant: str | None = Field(default=None, min_length=2, max_length=200)
    defendant: str | None = Field(default=None, max_length=200)
    phase: ProcessPhase | None = None
    court: str | None = Field(default=None, max_length=150)
    status: ProcessStatus | None = None
    entry_date: date | None = None
    notes: str | None = None
    is_active: bool | None = None


class ProcessRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    number: str
    client_id: int
    claimant: str
    defendant: str | None
    phase: str
    court: str | None
    status: str
    entry_date: date
    notes: str | None
    is_active: bool
    created_at: datetime
    client: ClientRead | None = None
