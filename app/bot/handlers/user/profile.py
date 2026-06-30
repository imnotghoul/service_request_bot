from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.keyboards.user import profile_keyboard, user_main_menu
from app.bot.states.profile import ProfileState
from app.core.config import get_settings
from app.core.constants import USER_MENU_PROFILE
from app.services.users import UsersService
from app.utils.formatters import format_profile
from app.utils.validators import normalize_text, validate_min_length

router = Router()


async def show_profile(message: Message, session: AsyncSession) -> None:
    service = UsersService(session)
    user = await service.get_or_create_from_telegram(message.from_user, get_settings().admins)
    total, active = await service.profile_stats(user)
    await message.answer(format_profile(user, total, active), reply_markup=profile_keyboard())


@router.message(F.text == USER_MENU_PROFILE)
async def profile(message: Message, session: AsyncSession) -> None:
    await show_profile(message, session)


@router.callback_query(F.data == "profile_back")
async def profile_back(callback: CallbackQuery) -> None:
    await callback.message.answer("Главное меню.", reply_markup=user_main_menu())
    await callback.answer()


@router.callback_query(F.data == "profile_name")
async def profile_name(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProfileState.full_name)
    await callback.message.answer("Введите имя.")
    await callback.answer()


@router.callback_query(F.data == "profile_phone")
async def profile_phone(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProfileState.phone)
    await callback.message.answer("Введите телефон.")
    await callback.answer()


@router.callback_query(F.data == "profile_city")
async def profile_city(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(ProfileState.city)
    await callback.message.answer("Введите город.")
    await callback.answer()


@router.message(ProfileState.full_name)
async def save_profile_name(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text or not validate_min_length(message.text, 2):
        await message.answer("Имя должно быть не короче 2 символов.")
        return
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, get_settings().admins)
    await UsersService(session).update_profile(user, full_name=normalize_text(message.text))
    await state.clear()
    await message.answer("Имя обновлено.", reply_markup=user_main_menu())


@router.message(ProfileState.phone)
async def save_profile_phone(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text or not validate_min_length(message.text, 7):
        await message.answer("Телефон должен быть не короче 7 символов.")
        return
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, get_settings().admins)
    await UsersService(session).update_profile(user, phone=normalize_text(message.text))
    await state.clear()
    await message.answer("Телефон обновлён.", reply_markup=user_main_menu())


@router.message(ProfileState.city)
async def save_profile_city(message: Message, state: FSMContext, session: AsyncSession) -> None:
    if not message.text or not validate_min_length(message.text, 2):
        await message.answer("Город должен быть не короче 2 символов.")
        return
    user = await UsersService(session).get_or_create_from_telegram(message.from_user, get_settings().admins)
    await UsersService(session).update_profile(user, city=normalize_text(message.text))
    await state.clear()
    await message.answer("Город обновлён.", reply_markup=user_main_menu())
