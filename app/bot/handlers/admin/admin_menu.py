from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.admin import admin_main_menu
from app.core.config import get_settings
from app.services.users import UsersService

router = Router()


async def ensure_admin(message: Message, session: AsyncSession) -> bool:
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, settings.admins)
    if not user.is_admin:
        await message.answer("У вас нет доступа к админ-панели.")
        return False
    return True


async def ensure_admin_callback(callback: CallbackQuery, session: AsyncSession) -> bool:
    settings = get_settings()
    user = await UsersService(session).get_or_create_from_telegram(callback.from_user, settings.admins)
    if not user.is_admin:
        await callback.message.answer("У вас нет доступа к админ-панели.")
        await callback.answer()
        return False
    return True


@router.message(Command("admin"))
async def admin_panel(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await message.answer("Админ-панель.", reply_markup=admin_main_menu())
