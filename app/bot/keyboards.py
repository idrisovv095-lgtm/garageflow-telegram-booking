from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)

from app.models import Booking, Service, TimeSlot


def main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text="Записаться"), KeyboardButton(text="Мои записи")]],
        resize_keyboard=True,
    )


def services_keyboard(services: list[Service]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text=item.name, callback_data=f"service:{item.id}")]
            for item in services
        ]
    )


def dates_keyboard(dates) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=day.strftime("%d.%m.%Y"), callback_data=f"date:{day.isoformat()}"
                )
            ]
            for day in dates
        ]
    )


def slots_keyboard(slots: list[TimeSlot]) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(
                    text=slot.starts_at.strftime("%H:%M"), callback_data=f"slot:{slot.id}"
                )
            ]
            for slot in slots
        ]
    )


def confirm_keyboard(slot_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data=f"confirm:{slot_id}")],
            [InlineKeyboardButton(text="Отмена", callback_data="abort")],
        ]
    )


def booking_keyboard(booking: Booking) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Отменить запись", callback_data=f"cancel:{booking.id}")]
        ]
    )
