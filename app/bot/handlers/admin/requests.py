from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.admin.admin_menu import ensure_admin, ensure_admin_callback
from app.bot.keyboards.admin import (
    admin_request_card_keyboard,
    admin_requests_keyboard,
    request_filters_keyboard,
    status_keyboard,
)
from app.bot.keyboards.callbacks import AdminRequestCallback
from app.bot.states.admin import AdminRequestState
from app.core.config import get_settings
from app.core.constants import (
    ADMIN_MENU_ALL_REQUESTS,
    ADMIN_MENU_NEW_REQUESTS,
    ADMIN_MENU_SEARCH_REQUEST,
    RequestStatus,
)
from app.database.repositories import RequestsRepository
from app.services.notifications import NotificationService
from app.services.requests import RequestsService
from app.services.users import UsersService
from app.utils.formatters import format_admin_request_card, format_history, format_messages, format_request_short
from app.utils.pagination import Page
from app.utils.validators import normalize_text

router = Router()


@router.message(F.text == ADMIN_MENU_NEW_REQUESTS)
async def new_requests(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await send_admin_requests_page(message, session, 0, RequestStatus.NEW)


@router.message(F.text == ADMIN_MENU_ALL_REQUESTS)
async def all_requests(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await message.answer("Выберите фильтр.", reply_markup=request_filters_keyboard())


@router.callback_query(AdminRequestCallback.filter(F.action == "page"))
async def admin_requests_page(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await send_admin_requests_page(callback.message, session, callback_data.page, callback_data.status)
    await callback.answer()


async def send_admin_requests_page(message: Message, session: AsyncSession, page_number: int, status: str = "all") -> None:
    page = Page(page_number)
    repository = RequestsRepository(session)
    status_value = None if status == "all" else status
    total = await repository.count_admin_requests(status_value)
    requests = await repository.list_admin_requests(page.offset, page.per_page, status_value)
    if not requests:
        text = "Новых заявок нет." if status == RequestStatus.NEW else "Заявки не найдены."
        await message.answer(text)
        return
    await message.answer(
        "Заявки:",
        reply_markup=admin_requests_keyboard(requests, page.page, page.has_previous(), page.has_next(total), status),
    )


@router.callback_query(AdminRequestCallback.filter(F.action == "view"))
async def view_admin_request(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    request = await RequestsRepository(session).get(callback_data.request_id)
    if request is None:
        await callback.message.answer("Заявка не найдена.")
        await callback.answer()
        return
    await callback.message.answer(
        format_admin_request_card(request),
        reply_markup=admin_request_card_keyboard(request.id, callback_data.page, callback_data.status),
    )
    await callback.answer()


@router.callback_query(AdminRequestCallback.filter(F.action == "status"))
async def choose_status(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await callback.message.answer("Выберите новый статус.", reply_markup=status_keyboard(callback_data.request_id))
    await callback.answer()


@router.callback_query(AdminRequestCallback.filter(F.action == "set_status"))
async def set_status(callback: CallbackQuery, callback_data: AdminRequestCallback, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.update_data(request_id=callback_data.request_id, status=callback_data.status)
    await state.set_state(AdminRequestState.status_comment)
    await callback.message.answer("Введите комментарий к смене статуса или отправьте '-' без комментария.")
    await callback.answer()


@router.message(AdminRequestState.status_comment)
async def save_status(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    data = await state.get_data()
    request = await RequestsRepository(session).get(int(data["request_id"]))
    admin = await UsersService(session).users.get_by_telegram_id(message.from_user.id)
    if request is None:
        await message.answer("Заявка не найдена.")
        return
    comment = None if message.text == "-" else normalize_text(message.text or "")
    await RequestsService(session).change_status(request, data["status"], admin.id if admin else None, comment)
    await NotificationService(message.bot, get_settings().admins).notify_status_changed(request, comment)
    await state.clear()
    await message.answer("Статус обновлён.")


@router.callback_query(AdminRequestCallback.filter(F.action.in_({"complete", "cancel"})))
async def quick_status(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    request = await RequestsRepository(session).get(callback_data.request_id)
    admin = await UsersService(session).users.get_by_telegram_id(callback.from_user.id)
    if request is None:
        await callback.message.answer("Заявка не найдена.")
        await callback.answer()
        return
    status = RequestStatus.COMPLETED if callback_data.action == "complete" else RequestStatus.CANCELLED
    await RequestsService(session).change_status(request, status, admin.id if admin else None)
    await NotificationService(callback.bot, get_settings().admins).notify_status_changed(request)
    await callback.message.answer("Статус обновлён.")
    await callback.answer()


@router.callback_query(AdminRequestCallback.filter(F.action.in_({"admin_comment", "public_comment", "message"})))
async def admin_request_text_start(callback: CallbackQuery, callback_data: AdminRequestCallback, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.update_data(request_id=callback_data.request_id, action=callback_data.action)
    if callback_data.action == "admin_comment":
        await state.set_state(AdminRequestState.admin_comment)
        await callback.message.answer("Введите внутренний комментарий.")
    elif callback_data.action == "public_comment":
        await state.set_state(AdminRequestState.public_comment)
        await callback.message.answer("Введите комментарий для клиента.")
    else:
        await state.set_state(AdminRequestState.message_to_client)
        await callback.message.answer("Введите сообщение клиенту.")
    await callback.answer()


@router.message(AdminRequestState.admin_comment)
async def save_admin_comment(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    request = await RequestsRepository(session).get(int(data["request_id"]))
    if request is None:
        await message.answer("Заявка не найдена.")
        return
    await RequestsRepository(session).update_comments(request, admin_comment=normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Внутренний комментарий сохранён.")


@router.message(AdminRequestState.public_comment)
async def save_public_comment(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    request = await RequestsRepository(session).get(int(data["request_id"]))
    if request is None:
        await message.answer("Заявка не найдена.")
        return
    text = normalize_text(message.text or "")
    await RequestsRepository(session).update_comments(request, public_comment=text)
    await NotificationService(message.bot, get_settings().admins).send_to_user(request.user.telegram_id, f"Комментарий к заявке #{request.id}:\n{text}")
    await state.clear()
    await message.answer("Комментарий клиенту сохранён и отправлен.")


@router.message(AdminRequestState.message_to_client)
async def send_message_to_client(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    request = await RequestsRepository(session).get(int(data["request_id"]))
    admin = await UsersService(session).users.get_by_telegram_id(message.from_user.id)
    if request is None or admin is None:
        await message.answer("Заявка не найдена.")
        return
    text = normalize_text(message.text or "")
    await RequestsService(session).add_admin_message(request, admin, text)
    await NotificationService(message.bot, get_settings().admins).send_to_user(request.user.telegram_id, f"Сообщение по заявке #{request.id}:\n{text}")
    await state.clear()
    await message.answer("Сообщение отправлено клиенту.")


@router.callback_query(AdminRequestCallback.filter(F.action == "attachment"))
async def send_attachment(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    request = await RequestsRepository(session).get(callback_data.request_id)
    if request is None:
        await callback.message.answer("Заявка не найдена.")
    elif not request.attachments:
        await callback.message.answer("У этой заявки нет вложений.")
    else:
        attachment = request.attachments[0]
        if attachment.file_type == "photo":
            await callback.message.answer_photo(attachment.file_id)
        else:
            await callback.message.answer_document(attachment.file_id)
    await callback.answer()


@router.callback_query(AdminRequestCallback.filter(F.action == "history"))
async def request_history(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    history = await RequestsRepository(session).list_history(callback_data.request_id)
    await callback.message.answer(format_history(history))
    await callback.answer()


@router.callback_query(AdminRequestCallback.filter(F.action == "messages"))
async def request_messages(callback: CallbackQuery, callback_data: AdminRequestCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    messages = await RequestsRepository(session).list_messages(callback_data.request_id)
    await callback.message.answer(format_messages(messages))
    await callback.answer()


@router.message(F.text == ADMIN_MENU_SEARCH_REQUEST)
async def search_request_start(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await state.set_state(AdminRequestState.search)
    await message.answer("Введите номер заявки, телефон, Telegram ID или username.")


@router.message(AdminRequestState.search)
async def search_request(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text:
        await message.answer("Отправьте текст для поиска.")
        return
    requests = await RequestsRepository(session).search(normalize_text(message.text), 0, 10)
    await state.clear()
    if not requests:
        await message.answer("Заявки не найдены.")
        return
    await message.answer("\n\n".join(format_request_short(request) for request in requests))
