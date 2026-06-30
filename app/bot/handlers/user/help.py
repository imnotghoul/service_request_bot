from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import USER_MENU_HELP
from app.services.settings import SettingsService

router = Router()


@router.message(Command("help"))
@router.message(F.text == USER_MENU_HELP)
async def help_message(message: Message, session: AsyncSession) -> None:
    await message.answer(await SettingsService(session).help_text())
