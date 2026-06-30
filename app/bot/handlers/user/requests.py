from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.callbacks import RequestCallback
from app.bot.keyboards.user import (
    attachment_keyboard,
    request_confirmation_keyboard,
    services_keyboard,
    user_main_menu,
    user_request_card_keyboard,
    user_requests_keyboard,
)
from app.bot.states.request import CreateRequestState, UserRequestMessageState
from app.core.config import get_settings
from app.core.constants import AttachmentType, RequestStatus, USER_MENU_MY_REQUESTS, USER_MENU_REQUEST
from app.database.repositories import RequestsRepository, ServicesRepository
from app.services.notifications import NotificationService
from app.services.requests import RequestError, RequestsService
from app.services.settings import SettingsService
from app.services.users import UsersService
from app.utils.formatters import format_request_short, format_user_request_card
from app.utils.pagination import Page
from app.utils.validators import normalize_text, validate_min_length

router = Router()


@router.message(F.text == USER_MENU_REQUEST)
async def create_request_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, settings.admins)
    if user.is_blocked:
        await message.answer("Вы не можете создавать заявки, потому что профиль заблокирован.")
        return
    if not await SettingsService(session).requests_enabled():
        await message.answer("Сейчас приём заявок временно отключён.")
        return
    services = await ServicesRepository(session).list_active()
    if not services:
        await message.answer("Сейчас нет доступных услуг для заявки.")
        return
    await state.clear()
    await state.set_state(CreateRequestState.service)
    await message.answer("Выберите услугу.", reply_markup=services_keyboard(services))


@router.callback_query(CreateRequestState.service, F.data.startswith("create_service:"))
async def create_request_service(callback: CallbackQuery, state: FSMContext) -> None:
    service_id = int(callback.data.split(":")[1])
    await state.update_data(service_id=service_id)
    await state.set_state(CreateRequestState.description)
    await callback.message.answer("Опишите проблему. Минимум 10 символов.")
    await callback.answer()


@router.callback_query(F.data == "create_cancel")
@router.callback_query(F.data == "request_cancel")
async def create_request_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    await state.clear()
    await callback.message.answer("Создание заявки отменено.", reply_markup=user_main_menu())
    await callback.answer()


@router.message(CreateRequestState.description)
async def create_request_description(message: Message, state: FSMContext) -> None:
    if not message.text or not validate_min_length(message.text, 10):
        await message.answer("Описание должно быть не короче 10 символов.")
        return
    await state.update_data(description=normalize_text(message.text))
    await state.set_state(CreateRequestState.attachment_choice)
    await message.answer("Прикрепите фото или файл, если нужно.", reply_markup=attachment_keyboard())


@router.callback_query(CreateRequestState.attachment_choice, F.data.in_({"attach_photo", "attach_document"}))
async def create_request_attachment_choice(callback: CallbackQuery, state: FSMContext) -> None:
    await state.update_data(expected_attachment=callback.data.replace("attach_", ""))
    await state.set_state(CreateRequestState.attachment)
    text = "Отправьте фото." if callback.data == "attach_photo" else "Отправьте документ."
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(CreateRequestState.attachment_choice, F.data == "attach_skip")
async def create_request_skip_attachment(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    await ask_customer_name(callback.message, state, session, callback.from_user)
    await callback.answer()


@router.message(CreateRequestState.attachment)
async def create_request_attachment(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    expected = data.get("expected_attachment")
    attachment = None
    if expected == AttachmentType.PHOTO and message.photo:
        photo = message.photo[-1]
        attachment = {"file_id": photo.file_id, "file_type": AttachmentType.PHOTO, "file_name": None, "mime_type": None}
    elif expected == AttachmentType.DOCUMENT and message.document:
        document = message.document
        attachment = {
            "file_id": document.file_id,
            "file_type": AttachmentType.DOCUMENT,
            "file_name": document.file_name,
            "mime_type": document.mime_type,
        }
    else:
        await message.answer("Отправьте вложение нужного типа.")
        return
    await state.update_data(attachment=attachment)
    await ask_customer_name(message, state, session, message.from_user)


async def ask_customer_name(message: Message, state: FSMContext, session: AsyncSession, telegram_user) -> None:
    user = await UsersService(session).get_or_create_from_telegram(telegram_user, get_settings().admins)
    await state.set_state(CreateRequestState.customer_name)
    await message.answer(f"Введите имя. Сейчас в профиле: {user.full_name or 'не указано'}.")


@router.message(CreateRequestState.customer_name)
async def create_request_name(message: Message, state: FSMContext) -> None:
    if not message.text or not validate_min_length(message.text, 2):
        await message.answer("Имя должно быть не короче 2 символов.")
        return
    await state.update_data(customer_name=normalize_text(message.text))
    await state.set_state(CreateRequestState.phone)
    await message.answer("Введите телефон. Минимум 7 символов.")


@router.message(CreateRequestState.phone)
async def create_request_phone(message: Message, state: FSMContext) -> None:
    if not message.text or not validate_min_length(message.text, 7):
        await message.answer("Телефон должен быть не короче 7 символов.")
        return
    await state.update_data(phone=normalize_text(message.text))
    await state.set_state(CreateRequestState.city)
    await message.answer("Введите город.")


@router.message(CreateRequestState.city)
async def create_request_city(message: Message, state: FSMContext) -> None:
    if not message.text or not validate_min_length(message.text, 2):
        await message.answer("Город должен быть не короче 2 символов.")
        return
    await state.update_data(city=normalize_text(message.text))
    await state.set_state(CreateRequestState.preferred_contact_time)
    await message.answer("Введите удобное время для связи.")


@router.message(CreateRequestState.preferred_contact_time)
async def create_request_time(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text:
        await message.answer("Отправьте текст.")
        return
    await state.update_data(preferred_contact_time=normalize_text(message.text))
    data = await state.get_data()
    service = await ServicesRepository(session).get(int(data["service_id"]))
    attachment_text = "есть" if data.get("attachment") else "нет"
    text = (
        f"Проверьте заявку:\n\n"
        f"Услуга: {service.title if service else '—'}\n"
        f"Описание: {data['description']}\n"
        f"Имя: {data['customer_name']}\n"
        f"Телефон: {data['phone']}\n"
        f"Город: {data['city']}\n"
        f"Удобное время: {data['preferred_contact_time']}\n"
        f"Вложение: {attachment_text}"
    )
    await state.set_state(CreateRequestState.confirmation)
    await message.answer(text, reply_markup=request_confirmation_keyboard())


@router.callback_query(CreateRequestState.confirmation, F.data == "request_restart")
async def create_request_restart(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(callback.from_user, settings.admins)
    if user.is_blocked:
        await callback.message.answer("Вы не можете создавать заявки, потому что профиль заблокирован.")
        await callback.answer()
        return
    services = await ServicesRepository(session).list_active()
    await state.clear()
    await state.set_state(CreateRequestState.service)
    await callback.message.answer("Выберите услугу.", reply_markup=services_keyboard(services))
    await callback.answer()


@router.callback_query(CreateRequestState.confirmation, F.data == "request_confirm")
async def create_request_confirm(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(callback.from_user, settings.admins)
    data = await state.get_data()
    try:
        request = await RequestsService(session).create_request(user, data)
    except RequestError as exc:
        await callback.message.answer(str(exc))
        await callback.answer()
        return
    await session.flush()
    await session.refresh(request, ["service", "user", "attachments"])
    await NotificationService(callback.bot, settings.admins).notify_new_request(request)
    await state.clear()
    await callback.message.answer(f"Заявка #{request.id} создана.", reply_markup=user_main_menu())
    await callback.answer()


@router.message(F.text == USER_MENU_MY_REQUESTS)
async def my_requests(message: Message, session: AsyncSession) -> None:
    await send_user_requests_page(message, session, message.from_user.id, 0)


@router.callback_query(RequestCallback.filter(F.action == "page"))
async def user_requests_page(callback: CallbackQuery, callback_data: RequestCallback, session: AsyncSession) -> None:
    await send_user_requests_page(callback.message, session, callback.from_user.id, callback_data.page)
    await callback.answer()


async def send_user_requests_page(message: Message, session: AsyncSession, telegram_id: int, page_number: int) -> None:
    user = await UsersService(session).users.get_by_telegram_id(telegram_id)
    if user is None:
        await message.answer("Пользователь не найден.")
        return
    page = Page(page_number)
    repository = RequestsRepository(session)
    total = await repository.count_user_requests(user.id)
    requests = await repository.list_user_requests(user.id, page.offset, page.per_page)
    if not requests:
        await message.answer("У вас пока нет заявок.")
        return
    await message.answer(
        "Ваши заявки:",
        reply_markup=user_requests_keyboard(requests, page.page, page.has_previous(), page.has_next(total)),
    )


@router.callback_query(RequestCallback.filter(F.action == "view"))
async def view_user_request(callback: CallbackQuery, callback_data: RequestCallback, session: AsyncSession) -> None:
    request = await RequestsRepository(session).get(callback_data.request_id)
    if request is None or request.user.telegram_id != callback.from_user.id:
        await callback.message.answer("Заявка не найдена.")
        await callback.answer()
        return
    await callback.message.answer(format_user_request_card(request), reply_markup=user_request_card_keyboard(request, callback_data.page))
    await callback.answer()


@router.callback_query(RequestCallback.filter(F.action == "cancel"))
async def cancel_user_request(callback: CallbackQuery, callback_data: RequestCallback, session: AsyncSession) -> None:
    request = await RequestsRepository(session).get(callback_data.request_id)
    user = await UsersService(session).users.get_by_telegram_id(callback.from_user.id)
    if request is None or user is None:
        await callback.message.answer("Заявка не найдена.")
        await callback.answer()
        return
    try:
        await RequestsService(session).cancel_by_user(request, user)
    except RequestError as exc:
        await callback.message.answer(str(exc))
        await callback.answer()
        return
    await NotificationService(callback.bot, get_settings().admins).notify_request_cancelled_by_user(request)
    await callback.message.answer("Заявка отменена.")
    await callback.answer()


@router.callback_query(RequestCallback.filter(F.action == "message"))
async def user_request_message_start(callback: CallbackQuery, callback_data: RequestCallback, state: FSMContext) -> None:
    await state.update_data(request_id=callback_data.request_id)
    await state.set_state(UserRequestMessageState.text)
    await callback.message.answer("Напишите сообщение по заявке.")
    await callback.answer()


@router.message(UserRequestMessageState.text)
async def user_request_message_save(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text:
        await message.answer("Отправьте текстовое сообщение.")
        return
    data = await state.get_data()
    request = await RequestsRepository(session).get(int(data["request_id"]))
    user = await UsersService(session).users.get_by_telegram_id(message.from_user.id)
    if request is None or user is None:
        await message.answer("Заявка не найдена.")
        return
    text = normalize_text(message.text)
    await RequestsService(session).add_user_message(request, user, text)
    await NotificationService(message.bot, get_settings().admins).notify_user_message(request, text)
    await state.clear()
    await message.answer("Сообщение отправлено.")
