from aiogram import F, Router
from aiogram.types import Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.admin.admin_menu import ensure_admin
from app.core.constants import ADMIN_MENU_STATISTICS
from app.services.statistics import StatisticsService

router = Router()


@router.message(F.text == ADMIN_MENU_STATISTICS)
async def statistics(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await message.answer(await StatisticsService(session).text())
