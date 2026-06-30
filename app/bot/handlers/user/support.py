from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, InlineKeyboardButton, InlineKeyboardMarkup, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.states.support import SupportState
from app.core.config import get_settings
from app.core.constants import USER_MENU_SUPPORT
from app.services.notifications import NotificationService
from app.services.users import UsersService
from app.utils.validators import normalize_text

router = Router()


@router.message(F.text == USER_MENU_SUPPORT)
async def support(message: Message, state: FSMContext, session: AsyncSession) -> None:
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, get_settings().admins)
    if user.is_blocked:
        await message.answer("Вы не можете писать в поддержку, потому что профиль заблокирован.")
        return
    await state.set_state(SupportState.message)
    await message.answer("Напишите сообщение для поддержки.")


@router.message(SupportState.message)
async def send_support_message(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text:
        await message.answer("Отправьте текстовое сообщение.")
        return
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, settings.admins)
    keyboard = InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Ответить", callback_data=f"support_reply:{user.id}")]]
    )
    await NotificationService(message.bot, settings.admins).notify_support_message(user, normalize_text(message.text), keyboard)
    await state.clear()
    await message.answer("Сообщение отправлено.")
