from aiogram import F, Router
from aiogram.filters import Command
from aiogram.types import Message

from app.bot.keyboards.user import user_main_menu
from app.core.constants import ADMIN_MENU_USER_MENU

router = Router()


@router.message(Command("menu"))
@router.message(F.text == ADMIN_MENU_USER_MENU)
async def menu(message: Message) -> None:
    await message.answer("Главное меню.", reply_markup=user_main_menu())
