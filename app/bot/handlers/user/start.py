from aiogram import Router
from aiogram.filters import CommandStart
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user import user_main_menu
from app.core.config import get_settings
from app.services.settings import SettingsService
from app.services.users import UsersService

router = Router()


@router.message(CommandStart())
async def start(message: Message, session: AsyncSession) -> None:
    settings = get_settings()
    await UsersService(session).get_or_create_from_telegram(message.from_user, settings.admins)
    welcome_text = await SettingsService(session).welcome_text()
    await message.answer(welcome_text, reply_markup=user_main_menu())
