from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message
from sqlalchemy.ext.asyncio import AsyncSession

from app.bot.handlers.admin.admin_menu import ensure_admin, ensure_admin_callback
from app.bot.keyboards.admin import service_card_keyboard, services_admin_keyboard
from app.bot.keyboards.callbacks import ServiceCallback
from app.bot.states.admin import AdminServiceState
from app.core.constants import ADMIN_MENU_SERVICES
from app.database.repositories import ServicesRepository
from app.utils.formatters import format_service
from app.utils.pagination import Page
from app.utils.validators import normalize_text, validate_min_length

router = Router()


@router.message(F.text == ADMIN_MENU_SERVICES)
async def services_menu(message: Message, session: AsyncSession) -> None:
    if not await ensure_admin(message, session):
        return
    await send_services_page(message, session, 0)


@router.callback_query(ServiceCallback.filter(F.action == "page"))
async def services_page(callback: CallbackQuery, callback_data: ServiceCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await send_services_page(callback.message, session, callback_data.page)
    await callback.answer()


async def send_services_page(message: Message, session: AsyncSession, page_number: int) -> None:
    page = Page(page_number)
    repository = ServicesRepository(session)
    total = await repository.count()
    services = await repository.list_all(page.offset, page.per_page)
    await message.answer("Услуги:", reply_markup=services_admin_keyboard(services, page.page, page.has_previous(), page.has_next(total)))


@router.callback_query(ServiceCallback.filter(F.action == "view"))
async def view_service(callback: CallbackQuery, callback_data: ServiceCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    service = await ServicesRepository(session).get(callback_data.service_id)
    if service is None:
        await callback.message.answer("Услуга не найдена.")
        await callback.answer()
        return
    await callback.message.answer(format_service(service), reply_markup=service_card_keyboard(service, callback_data.page))
    await callback.answer()


@router.callback_query(ServiceCallback.filter(F.action == "add"))
async def add_service_start(callback: CallbackQuery, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.set_state(AdminServiceState.title)
    await callback.message.answer("Введите название услуги.")
    await callback.answer()


@router.message(AdminServiceState.title)
async def add_service_title(message: Message, state: FSMContext) -> None:
    if not message.text or not validate_min_length(message.text, 2):
        await message.answer("Название должно быть не короче 2 символов.")
        return
    await state.update_data(title=normalize_text(message.text))
    await state.set_state(AdminServiceState.description)
    await message.answer("Введите описание услуги.")


@router.message(AdminServiceState.description)
async def add_service_description(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    await ServicesRepository(session).create(data["title"], normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Услуга добавлена.")


@router.callback_query(ServiceCallback.filter(F.action.in_({"enable", "disable", "delete"})))
async def service_action(callback: CallbackQuery, callback_data: ServiceCallback, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    repository = ServicesRepository(session)
    service = await repository.get(callback_data.service_id)
    if service is None:
        await callback.message.answer("Услуга не найдена.")
    elif callback_data.action == "enable":
        await repository.update(service, is_active=True)
        await callback.message.answer("Услуга включена.")
    elif callback_data.action == "disable":
        await repository.update(service, is_active=False)
        await callback.message.answer("Услуга отключена.")
    elif await repository.has_requests(service.id):
        await repository.update(service, is_active=False)
        await callback.message.answer("По услуге есть заявки, поэтому она отключена вместо удаления.")
    else:
        await repository.delete(service)
        await callback.message.answer("Услуга удалена.")
    await callback.answer()


@router.callback_query(ServiceCallback.filter(F.action.in_({"edit_title", "edit_description"})))
async def edit_service_start(callback: CallbackQuery, callback_data: ServiceCallback, state: FSMContext, session: AsyncSession) -> None:
    if not await ensure_admin_callback(callback, session):
        return
    await state.update_data(service_id=callback_data.service_id, action=callback_data.action)
    await state.set_state(AdminServiceState.edit_title if callback_data.action == "edit_title" else AdminServiceState.edit_description)
    await callback.message.answer("Введите новое значение.")
    await callback.answer()


@router.message(AdminServiceState.edit_title)
@router.message(AdminServiceState.edit_description)
async def edit_service_save(message: Message, state: FSMContext, session: AsyncSession) -> None:
    data = await state.get_data()
    service = await ServicesRepository(session).get(int(data["service_id"]))
    if service is None:
        await message.answer("Услуга не найдена.")
        return
    if data["action"] == "edit_title":
        await ServicesRepository(session).update(service, title=normalize_text(message.text or ""))
    else:
        await ServicesRepository(session).update(service, description=normalize_text(message.text or ""))
    await state.clear()
    await message.answer("Услуга обновлена.")
