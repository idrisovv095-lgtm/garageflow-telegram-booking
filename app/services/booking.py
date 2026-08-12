from datetime import UTC, date, datetime, time, timedelta

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.models import Booking, BookingStatus, Service, TimeSlot


async def available_services(session: AsyncSession) -> list[Service]:
    result = await session.scalars(select(Service).where(Service.is_active).order_by(Service.name))
    return list(result)


async def available_dates(session: AsyncSession, service_id: int) -> list[date]:
    now = datetime.now(UTC)
    result = await session.scalars(
        select(TimeSlot.starts_at)
        .where(TimeSlot.service_id == service_id, TimeSlot.is_active, TimeSlot.starts_at > now)
        .order_by(TimeSlot.starts_at)
    )
    timezone = get_settings().timezone
    return list(dict.fromkeys(value.astimezone(timezone).date() for value in result))[:14]


async def available_slots(session: AsyncSession, service_id: int, day: date) -> list[TimeSlot]:
    timezone = get_settings().timezone
    local_start = datetime.combine(day, time.min, tzinfo=timezone)
    start = local_start.astimezone(UTC)
    end = (local_start + timedelta(days=1)).astimezone(UTC)
    booked_count = (
        select(func.count(Booking.id))
        .where(Booking.slot_id == TimeSlot.id, Booking.status == BookingStatus.confirmed)
        .correlate(TimeSlot)
        .scalar_subquery()
    )
    result = await session.scalars(
        select(TimeSlot)
        .where(
            TimeSlot.service_id == service_id,
            TimeSlot.is_active,
            TimeSlot.starts_at >= start,
            TimeSlot.starts_at < end,
            booked_count < TimeSlot.capacity,
        )
        .order_by(TimeSlot.starts_at)
    )
    return list(result)


async def create_booking(
    session: AsyncSession,
    slot_id: int,
    user_id: int,
    name: str,
    username: str | None,
    phone: str,
    vehicle: str,
    license_plate: str,
) -> Booking | None:
    slot = await session.scalar(
        select(TimeSlot).where(TimeSlot.id == slot_id, TimeSlot.is_active).with_for_update()
    )
    if not slot or slot.starts_at <= datetime.now(UTC):
        return None
    count = await session.scalar(
        select(func.count(Booking.id)).where(
            Booking.slot_id == slot_id, Booking.status == BookingStatus.confirmed
        )
    )
    if (count or 0) >= slot.capacity:
        return None
    booking = Booking(
        slot_id=slot_id,
        telegram_user_id=user_id,
        customer_name=name,
        customer_username=username,
        customer_phone=phone,
        vehicle=vehicle,
        license_plate=license_plate,
    )
    session.add(booking)
    await session.commit()
    await session.refresh(booking)
    return booking


async def user_bookings(session: AsyncSession, user_id: int) -> list[Booking]:
    result = await session.scalars(
        select(Booking)
        .join(Booking.slot)
        .options(joinedload(Booking.slot).joinedload(TimeSlot.service))
        .where(Booking.telegram_user_id == user_id, Booking.status == BookingStatus.confirmed)
        .order_by(TimeSlot.starts_at)
    )
    return list(result)


async def cancel_booking(session: AsyncSession, booking_id: int, user_id: int) -> bool:
    booking = await session.scalar(
        select(Booking).where(
            Booking.id == booking_id,
            Booking.telegram_user_id == user_id,
            Booking.status == BookingStatus.confirmed,
        )
    )
    if not booking:
        return False
    booking.status = BookingStatus.cancelled
    await session.commit()
    return True
