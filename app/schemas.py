from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field

from app.models import BookingStatus


class ServiceCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    description: str | None = None
    duration_minutes: int = Field(default=60, ge=5, le=1440)


class ServiceRead(ServiceCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool


class SlotCreate(BaseModel):
    service_id: int
    starts_at: datetime
    capacity: int = Field(default=1, ge=1, le=100)


class SlotRead(SlotCreate):
    model_config = ConfigDict(from_attributes=True)
    id: int
    is_active: bool


class BookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: int
    telegram_user_id: int
    customer_name: str
    status: BookingStatus
    slot: SlotRead
