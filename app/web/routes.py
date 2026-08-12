from datetime import UTC, date, datetime, time, timedelta
from pathlib import Path

from fastapi import APIRouter, Depends, Form, Query, Request
from fastapi.responses import RedirectResponse
from fastapi.templating import Jinja2Templates
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.db.session import get_session
from app.models import Booking, BookingStatus, Service, TimeSlot
from app.web.auth import require_admin, valid_credentials

router = APIRouter()
templates = Jinja2Templates(directory=Path(__file__).parent / "templates")
BOOKING_STATUS_LABELS = {
    BookingStatus.confirmed: "Подтверждена",
    BookingStatus.completed: "Выполнена",
    BookingStatus.cancelled: "Отменена",
}


@router.get("/login")
async def login_page(request: Request):
    return templates.TemplateResponse(request, "login.html", {})


@router.post("/login")
async def login(request: Request, username: str = Form(), password: str = Form()):
    if not valid_credentials(username, password):
        return templates.TemplateResponse(
            request, "login.html", {"error": "Неверный логин или пароль"}, status_code=401
        )
    request.session.clear()
    request.session["admin"] = True
    return RedirectResponse("/admin", status_code=303)


@router.post("/logout")
async def logout(request: Request):
    request.session.clear()
    return RedirectResponse("/login", status_code=303)


@router.get("/admin")
async def dashboard(
    request: Request,
    day: date | None = Query(default=None),
    status: BookingStatus | None = Query(default=None),
    session: AsyncSession = Depends(get_session),
):
    require_admin(request)
    query = (
        select(Booking)
        .options(joinedload(Booking.slot).joinedload(TimeSlot.service))
        .join(Booking.slot)
        .order_by(TimeSlot.starts_at.desc())
    )
    if day:
        local_start = datetime.combine(day, time.min, tzinfo=get_settings().timezone)
        start = local_start.astimezone(UTC)
        end = (local_start + timedelta(days=1)).astimezone(UTC)
        query = query.where(TimeSlot.starts_at >= start, TimeSlot.starts_at < end)
    if status:
        query = query.where(Booking.status == status)
    bookings = list(await session.scalars(query))
    return templates.TemplateResponse(
        request,
        "bookings.html",
        {
            "bookings": bookings,
            "day": day,
            "selected_status": status,
            "statuses": BookingStatus,
            "status_labels": BOOKING_STATUS_LABELS,
            "timezone": get_settings().timezone,
        },
    )


@router.post("/admin/bookings/{booking_id}/status")
async def update_booking_status(
    booking_id: int,
    request: Request,
    status: BookingStatus = Form(),
    session: AsyncSession = Depends(get_session),
):
    require_admin(request)
    booking = await session.get(Booking, booking_id)
    if booking:
        booking.status = status
        await session.commit()
    return RedirectResponse("/admin", status_code=303)


@router.get("/admin/services")
async def services_page(request: Request, session: AsyncSession = Depends(get_session)):
    require_admin(request)
    services = list(await session.scalars(select(Service).order_by(Service.name)))
    return templates.TemplateResponse(request, "services.html", {"services": services})


@router.post("/admin/services")
async def add_service(
    request: Request,
    name: str = Form(min_length=2, max_length=120),
    description: str = Form(default=""),
    duration_minutes: int = Form(default=60, ge=5, le=1440),
    session: AsyncSession = Depends(get_session),
):
    require_admin(request)
    session.add(
        Service(name=name, description=description or None, duration_minutes=duration_minutes)
    )
    await session.commit()
    return RedirectResponse("/admin/services", status_code=303)


@router.post("/admin/services/{service_id}/toggle")
async def toggle_service(
    service_id: int, request: Request, session: AsyncSession = Depends(get_session)
):
    require_admin(request)
    service = await session.get(Service, service_id)
    if service:
        service.is_active = not service.is_active
        await session.commit()
    return RedirectResponse("/admin/services", status_code=303)


@router.get("/admin/slots")
async def slots_page(request: Request, session: AsyncSession = Depends(get_session)):
    require_admin(request)
    services = list(
        await session.scalars(select(Service).where(Service.is_active).order_by(Service.name))
    )
    slots = list(
        await session.scalars(
            select(TimeSlot)
            .options(joinedload(TimeSlot.service))
            .where(TimeSlot.starts_at >= datetime.now(UTC))
            .order_by(TimeSlot.starts_at)
            .limit(200)
        )
    )
    return templates.TemplateResponse(
        request,
        "slots.html",
        {"services": services, "slots": slots, "timezone": get_settings().timezone},
    )


@router.post("/admin/slots")
async def add_slot(
    request: Request,
    service_id: int = Form(),
    starts_at: datetime = Form(),
    capacity: int = Form(default=1, ge=1, le=100),
    session: AsyncSession = Depends(get_session),
):
    require_admin(request)
    if starts_at.tzinfo is None:
        starts_at = starts_at.replace(tzinfo=get_settings().timezone)
    starts_at = starts_at.astimezone(UTC)
    session.add(TimeSlot(service_id=service_id, starts_at=starts_at, capacity=capacity))
    await session.commit()
    return RedirectResponse("/admin/slots", status_code=303)


@router.post("/admin/slots/{slot_id}/toggle")
async def toggle_slot(slot_id: int, request: Request, session: AsyncSession = Depends(get_session)):
    require_admin(request)
    slot = await session.get(TimeSlot, slot_id)
    if slot:
        slot.is_active = not slot.is_active
        await session.commit()
    return RedirectResponse("/admin/slots", status_code=303)
