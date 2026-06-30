from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.admin.admin_menu import ensure_admin, ensure_admin_callback
from app.bot.keyboards.admin import user_admin_card_keyboard, users_keyboard
from app.bot.keyboards.callbacks import UserCallback
from app.bot.states.admin import AdminUserState
from app.bot.states.support import AdminSupportReplyState
from app.core.config import get_settings
from app.core.constants import ADMIN_MENU_USERS
from app.database.repositories import RequestsRepository, UsersRepository
from app.services.notifications import NotificationService
from app.services.users import UsersService
from app.utils.formatters import format_datetime, format_request_short
from app.utils.pagination import Page
from app.utils.validators import normalize_text

router = Router()


@router.message(F.text == ADMIN_MENU_USERS)
async def users_menu(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await send_users_page(message, session, 0)


@router.callback_query(UserCallback.filter(F.action == "page"))
async def users_page(callback: CallbackQuery, callback_data: UserCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await send_users_page(callback.message, session, callback_data.page)
    await callback.answer()


async def send_users_page(message: Message, session: AsyncSession, page_number: int) -> None:
    page = Page(page_number)
    repository = UsersRepository(session)
    total = await repository.count_users()
    users = await repository.list_users(page.offset, page.per_page)
    await message.answer("Пользователи:", reply_markup=users_keyboard(users, page.page, page.has_previous(), page.has_next(total)))


@router.callback_query(UserCallback.filter(F.action == "view"))
async def view_user(callback: CallbackQuery, callback_data: UserCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    user = await UsersRepository(session).get_by_id(callback_data.user_id)
    if user is None:
        await callback.message.answer("Пользователь не найден.")
        await callback.answer()
        return
    total, active = await UsersService(session).profile_stats(user)
    username = f"@{user.username}" if user.username else "—"
    text = (
        f"Пользователь\n\n"
        f"Telegram ID: {user.telegram_id}\n"
        f"Username: {username}\n"
        f"first_name: {user.first_name or '—'}\n"
        f"full_name: {user.full_name or '—'}\n"
        f"phone: {user.phone or '—'}\n"
        f"city: {user.city or '—'}\n"
        f"Дата регистрации: {format_datetime(user.created_at)}\n"
        f"Всего заявок: {total}\n"
        f"Активных заявок: {active}\n"
        f"is_blocked: {user.is_blocked}"
    )
    await callback.message.answer(text, reply_markup=user_admin_card_keyboard(user, callback_data.page))
    await callback.answer()


@router.callback_query(UserCallback.filter(F.action.in_({"block", "unblock"})))
async def set_user_blocked(callback: CallbackQuery, callback_data: UserCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await UsersRepository(session).set_blocked(callback_data.user_id, callback_data.action == "block")
    text = "Пользователь заблокирован." if callback_data.action == "block" else "Пользователь разблокирован."
    await callback.message.answer(text)
    await callback.answer()


@router.callback_query(UserCallback.filter(F.action == "requests"))
async def user_requests(callback: CallbackQuery, callback_data: UserCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    user = await UsersRepository(session).get_by_id(callback_data.user_id)
    if user is None:
        await callback.message.answer("Пользователь не найден.")
    else:
        requests = await RequestsRepository(session).list_user_requests(user.id, 0, 10)
        text = "\n\n".join(format_request_short(request) for request in requests) if requests else "У пользователя нет заявок."
        await callback.message.answer(text)
    await callback.answer()


@router.callback_query(UserCallback.filter(F.action == "message"))
async def admin_user_message_start(callback: CallbackQuery, callback_data: UserCallback, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.update_data(user_id=callback_data.user_id)
    await state.set_state(AdminUserState.message)
    await callback.message.answer("Введите сообщение пользователю.")
    await callback.answer()


@router.message(AdminUserState.message)
async def admin_user_message_send(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    user = await UsersRepository(session).get_by_id(int(data["user_id"]))
    if user is None:
        await message.answer("Пользователь не найден.")
        return
    await NotificationService(message.bot, get_settings().admins).send_to_user(user.telegram_id, normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Сообщение отправлено.")


@router.callback_query(F.data.startswith("support_reply:"))
async def support_reply_start(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    user_id = int(callback.data.split(":")[1])
    await state.update_data(user_id=user_id)
    await state.set_state(AdminSupportReplyState.message)
    await callback.message.answer("Введите ответ пользователю.")
    await callback.answer()


@router.message(AdminSupportReplyState.message)
async def support_reply_send(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    user = await UsersRepository(session).get_by_id(int(data["user_id"]))
    if user is None:
        await message.answer("Пользователь не найден.")
        return
    await NotificationService(message.bot, get_settings().admins).send_to_user(user.telegram_id, f"Ответ поддержки:\n{normalize_text(message.text or '')}")
    await state.clear()
    await message.answer("Ответ отправлен.")
