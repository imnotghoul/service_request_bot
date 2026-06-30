from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.admin.admin_menu import ensure_admin, ensure_admin_callback
from app.bot.keyboards.admin import settings_keyboard
from app.bot.keyboards.callbacks import SettingsCallback
from app.bot.states.admin import AdminSettingsState
from app.core.constants import ADMIN_MENU_SETTINGS
from app.services.settings import SettingsService
from app.utils.validators import normalize_text

router = Router()


@router.message(F.text == ADMIN_MENU_SETTINGS)
async def settings_menu(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    enabled = "включён" if await SettingsService(session).requests_enabled() else "выключен"
    await message.answer(f"Настройки\n\nПриём заявок: {enabled}", reply_markup=settings_keyboard())


@router.callback_query(SettingsCallback.filter(F.action.in_({"enable_requests", "disable_requests"})))
async def toggle_requests(callback: CallbackQuery, callback_data: SettingsCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    enabled = callback_data.action == "enable_requests"
    await SettingsService(session).set_requests_enabled(enabled)
    await callback.message.answer("Приём заявок включён." if enabled else "Приём заявок выключен.")
    await callback.answer()


@router.callback_query(SettingsCallback.filter(F.action == "welcome"))
async def welcome_text_start(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.set_state(AdminSettingsState.welcome_text)
    await callback.message.answer("Введите новый текст приветствия.")
    await callback.answer()


@router.callback_query(SettingsCallback.filter(F.action == "help"))
async def help_text_start(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.set_state(AdminSettingsState.help_text)
    await callback.message.answer("Введите новый текст помощи.")
    await callback.answer()


@router.message(AdminSettingsState.welcome_text)
async def save_welcome_text(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await SettingsService(session).set_welcome_text(normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Текст приветствия обновлён.")


@router.message(AdminSettingsState.help_text)
async def save_help_text(message: Message, state: FSMContext, session: AsyncSession) -> None:
    await SettingsService(session).set_help_text(normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Текст помощи обновлён.")
