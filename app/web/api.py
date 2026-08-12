from fastapi import APIRouter, Depends, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session import get_session
from app.models import Service, TimeSlot
from app.schemas import ServiceRead, SlotRead
from app.web.auth import require_admin

router = APIRouter(prefix="/api", tags=["admin-api"])


@router.get("/services", response_model=list[ServiceRead])
async def list_services(request: Request, session: AsyncSession = Depends(get_session)):
    require_admin(request)
    return list(await session.scalars(select(Service).order_by(Service.name)))


@router.get("/slots", response_model=list[SlotRead])
async def list_slots(request: Request, session: AsyncSession = Depends(get_session)):
    require_admin(request)
    return list(await session.scalars(select(TimeSlot).order_by(TimeSlot.starts_at)))
