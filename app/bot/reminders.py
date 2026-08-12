from datetime import UTC, datetime, timedelta

from aiogram import Bot
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.core.config import get_settings
from app.db.session import SessionFactory
from app.models import Booking, BookingStatus, TimeSlot


async def send_due_reminders(bot: Bot) -> None:
    settings = get_settings()
    now = datetime.now(UTC)
    until = now + timedelta(hours=settings.reminder_hours_before)
    async with SessionFactory() as session:
        result = await session.scalars(
            select(Booking)
            .options(joinedload(Booking.slot).joinedload(TimeSlot.service))
            .where(
                Booking.status == BookingStatus.confirmed,
                Booking.reminder_sent.is_(False),
                TimeSlot.starts_at > now,
                TimeSlot.starts_at <= until,
            )
            .join(Booking.slot)
        )
        for booking in result:
            try:
                await bot.send_message(
                    booking.telegram_user_id,
                    f"Напоминаем о записи: {booking.slot.service.name}\n"
                    f"{booking.slot.starts_at.astimezone(settings.timezone):%d.%m.%Y в %H:%M}",
                )
            except Exception:
                continue
            booking.reminder_sent = True
        await session.commit()
