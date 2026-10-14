from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.schemas.user import UserRead


class ProductionGoalCreate(BaseModel):
    reference_month: date
    user_id: int | None = None
    target_count: int = Field(ge=1)


class ProductionGoalRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    reference_month: date
    user_id: int | None
    target_count: int
    created_at: datetime
    user: UserRead | None = None
