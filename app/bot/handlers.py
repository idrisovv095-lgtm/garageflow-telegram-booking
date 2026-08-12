from datetime import date

from aiogram import F, Router
from aiogram.filters import CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.types import CallbackQuery, Message
from sqlalchemy import select
from sqlalchemy.orm import joinedload

from app.bot.keyboards import (
    booking_keyboard,
    confirm_keyboard,
    dates_keyboard,
    main_menu,
    services_keyboard,
    slots_keyboard,
)
from app.core.config import get_settings
from app.db.session import SessionFactory
from app.models import TimeSlot
from app.services.booking import (
    available_dates,
    available_services,
    available_slots,
    cancel_booking,
    create_booking,
    user_bookings,
)

router = Router()


class BookingFlow(StatesGroup):
    choosing_date = State()
    choosing_slot = State()
    entering_vehicle = State()
    entering_plate = State()
    entering_phone = State()
    confirming = State()


@router.message(CommandStart())
async def start(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer(
        "Здравствуйте! Здесь можно выбрать удобное время и записаться.", reply_markup=main_menu()
    )


@router.message(F.text == "Записаться")
async def choose_service(message: Message, state: FSMContext) -> None:
    await state.clear()
    async with SessionFactory() as session:
        services = await available_services(session)
    if not services:
        await message.answer("Сейчас нет доступных услуг.")
        return
    await message.answer("Выберите услугу:", reply_markup=services_keyboard(services))


@router.callback_query(F.data.startswith("service:"))
async def choose_date(callback: CallbackQuery, state: FSMContext) -> None:
    service_id = int(callback.data.split(":")[1])
    async with SessionFactory() as session:
        dates = await available_dates(session, service_id)
    if not dates:
        await callback.message.edit_text("Для этой услуги пока нет свободных дат.")
        await callback.answer()
        return
    await state.update_data(service_id=service_id)
    await state.set_state(BookingFlow.choosing_date)
    await callback.message.edit_text("Выберите дату:", reply_markup=dates_keyboard(dates))
    await callback.answer()


@router.callback_query(BookingFlow.choosing_date, F.data.startswith("date:"))
async def choose_slot(callback: CallbackQuery, state: FSMContext) -> None:
    day = date.fromisoformat(callback.data.split(":", 1)[1])
    data = await state.get_data()
    async with SessionFactory() as session:
        slots = await available_slots(session, data["service_id"], day)
    if not slots:
        await callback.answer("Свободных слотов уже нет", show_alert=True)
        return
    await state.set_state(BookingFlow.choosing_slot)
    await callback.message.edit_text("Выберите время:", reply_markup=slots_keyboard(slots))
    await callback.answer()


@router.callback_query(BookingFlow.choosing_slot, F.data.startswith("slot:"))
async def request_vehicle(callback: CallbackQuery, state: FSMContext) -> None:
    slot_id = int(callback.data.split(":")[1])
    await state.update_data(slot_id=slot_id)
    await state.set_state(BookingFlow.entering_vehicle)
    await callback.message.edit_text(
        "Укажите марку и модель автомобиля.\nНапример: Toyota Camry 2018"
    )
    await callback.answer()


@router.message(BookingFlow.entering_vehicle)
async def request_plate(message: Message, state: FSMContext) -> None:
    vehicle = (message.text or "").strip()
    if len(vehicle) < 2 or len(vehicle) > 120:
        await message.answer("Введите марку и модель автомобиля одним сообщением.")
        return
    await state.update_data(vehicle=vehicle)
    await state.set_state(BookingFlow.entering_plate)
    await message.answer("Введите государственный номер. Например: А123ВС38")


@router.message(BookingFlow.entering_plate)
async def request_phone(message: Message, state: FSMContext) -> None:
    plate = (message.text or "").strip().upper()
    if len(plate) < 3 or len(plate) > 20:
        await message.answer("Введите корректный государственный номер.")
        return
    await state.update_data(license_plate=plate)
    await state.set_state(BookingFlow.entering_phone)
    await message.answer("Введите номер телефона для связи. Например: +7 999 123-45-67")


@router.message(BookingFlow.entering_phone)
async def confirm(message: Message, state: FSMContext) -> None:
    phone = (message.text or "").strip()
    digits = "".join(character for character in phone if character.isdigit())
    if len(digits) < 10 or len(digits) > 15:
        await message.answer("Введите корректный номер телефона, содержащий 10–15 цифр.")
        return
    await state.update_data(phone=phone)
    data = await state.get_data()
    slot_id = data["slot_id"]
    async with SessionFactory() as session:
        slot = await session.scalar(
            select(TimeSlot).options(joinedload(TimeSlot.service)).where(TimeSlot.id == slot_id)
        )
    if not slot:
        await message.answer("Выбранное время больше недоступно. Начните запись заново.")
        await state.clear()
        return
    await state.set_state(BookingFlow.confirming)
    await message.answer(
        f"Проверьте данные записи:\n\n"
        f"🔧 {slot.service.name}\n"
        f"📅 {slot.starts_at.astimezone(get_settings().timezone):%d.%m.%Y в %H:%M}\n"
        f"🚘 {data['vehicle']} · {data['license_plate']}\n"
        f"📞 {phone}",
        reply_markup=confirm_keyboard(slot.id),
    )


@router.callback_query(BookingFlow.confirming, F.data.startswith("confirm:"))
async def save_booking(callback: CallbackQuery, state: FSMContext) -> None:
    slot_id = int(callback.data.split(":")[1])
    user = callback.from_user
    data = await state.get_data()
    async with SessionFactory() as session:
        booking = await create_booking(
            session,
            slot_id,
            user.id,
            user.full_name,
            user.username,
            data["phone"],
            data["vehicle"],
            data["license_plate"],
        )
    await state.clear()
    if not booking:
        await callback.message.edit_text("Этот слот уже занят. Выберите другое время.")
    else:
        await callback.message.edit_text("✅ Запись подтверждена. Мы напомним вам заранее.")
    await callback.answer()


@router.callback_query(F.data == "abort")
async def abort(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.edit_text("Запись отменена.")
    await callback.answer()


@router.message(F.text == "Мои записи")
async def my_bookings(message: Message) -> None:
    async with SessionFactory() as session:
        bookings = await user_bookings(session, message.from_user.id)
    if not bookings:
        await message.answer("У вас нет активных записей.")
        return
    for booking in bookings:
        await message.answer(
            f"{booking.slot.service.name}\n"
            f"{booking.slot.starts_at.astimezone(get_settings().timezone):%d.%m.%Y в %H:%M}\n"
            f"🚘 {booking.vehicle or 'Автомобиль не указан'}"
            f"{f' · {booking.license_plate}' if booking.license_plate else ''}",
            reply_markup=booking_keyboard(booking),
        )


@router.callback_query(F.data.startswith("cancel:"))
async def cancel(callback: CallbackQuery) -> None:
    booking_id = int(callback.data.split(":")[1])
    async with SessionFactory() as session:
        cancelled = await cancel_booking(session, booking_id, callback.from_user.id)
    if cancelled:
        await callback.message.edit_text("Запись отменена.")
    await callback.answer(
        "Готово" if cancelled else "Запись уже недоступна", show_alert=not cancelled
    )
