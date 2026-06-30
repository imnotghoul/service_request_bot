import logging

from aiogram import Router
from aiogram.filters import Command
from aiogram.fsm.context import FSMContext
from aiogram.types import ErrorEvent, Message

from app.bot.keyboards.user import user_main_menu

router = Router()
logger = logging.getLogger(__name__)


@router.message(Command("cancel"))
async def cancel_action(message: Message, state: FSMContext) -> None:
    await state.clear()
    await message.answer("Действие отменено.", reply_markup=user_main_menu())


@router.errors()
async def errors_handler(event: ErrorEvent) -> None:
    logger.exception("Unhandled bot error", exc_info=event.exception)
    update = event.update
    message = update.message
    if message is None and update.callback_query:
        message = update.callback_query.message
    if message:
        await message.answer("Произошла ошибка. Попробуйте позже.")
