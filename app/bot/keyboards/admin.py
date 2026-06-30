from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.bot.keyboards.callbacks import AdminRequestCallback, ServiceCallback, SettingsCallback, UserCallback
from app.core.constants import (
    ADMIN_MENU_ALL_REQUESTS,
    ADMIN_MENU_NEW_REQUESTS,
    ADMIN_MENU_SEARCH_REQUEST,
    ADMIN_MENU_SERVICES,
    ADMIN_MENU_SETTINGS,
    ADMIN_MENU_STATISTICS,
    ADMIN_MENU_USERS,
    ADMIN_MENU_USER_MENU,
    RequestStatus,
)
from app.database.models import Service, ServiceRequest, User
from app.utils.formatters import status_label


def admin_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=ADMIN_MENU_NEW_REQUESTS), KeyboardButton(text=ADMIN_MENU_ALL_REQUESTS)],
            [KeyboardButton(text=ADMIN_MENU_SEARCH_REQUEST), KeyboardButton(text=ADMIN_MENU_SERVICES)],
            [KeyboardButton(text=ADMIN_MENU_USERS), KeyboardButton(text=ADMIN_MENU_STATISTICS)],
            [KeyboardButton(text=ADMIN_MENU_SETTINGS), KeyboardButton(text=ADMIN_MENU_USER_MENU)],
        ],
        resize_keyboard=True,
    )


def admin_requests_keyboard(requests: list[ServiceRequest], page: int, has_previous: bool, has_next: bool, status: str = "all") -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for request in requests:
        builder.button(
            text=f"#{request.id} | {request.service.title} | {status_label(request.status)}",
            callback_data=AdminRequestCallback(action="view", request_id=request.id, status=status, page=page),
        )
    nav = []
    if has_previous:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=AdminRequestCallback(action="page", status=status, page=page - 1).pack()))
    if has_next:
        nav.append(InlineKeyboardButton(text="▶️ Далее", callback_data=AdminRequestCallback(action="page", status=status, page=page + 1).pack()))
    builder.adjust(1)
    markup = builder.as_markup()
    if nav:
        markup.inline_keyboard.append(nav)
    return markup


def request_filters_keyboard() -> InlineKeyboardMarkup:
    rows = [
        [InlineKeyboardButton(text="Все", callback_data=AdminRequestCallback(action="page", status="all").pack())],
        [InlineKeyboardButton(text="Новые", callback_data=AdminRequestCallback(action="page", status=RequestStatus.NEW).pack())],
        [InlineKeyboardButton(text="В работе", callback_data=AdminRequestCallback(action="page", status=RequestStatus.IN_PROGRESS).pack())],
        [InlineKeyboardButton(text="Ожидают ответа", callback_data=AdminRequestCallback(action="page", status=RequestStatus.WAITING_CLIENT).pack())],
        [InlineKeyboardButton(text="Завершённые", callback_data=AdminRequestCallback(action="page", status=RequestStatus.COMPLETED).pack())],
        [InlineKeyboardButton(text="Отменённые", callback_data=AdminRequestCallback(action="page", status=RequestStatus.CANCELLED).pack())],
    ]
    return InlineKeyboardMarkup(inline_keyboard=rows)


def admin_request_card_keyboard(request_id: int, page: int = 0, status: str = "all") -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить статус", callback_data=AdminRequestCallback(action="status", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Добавить внутренний комментарий", callback_data=AdminRequestCallback(action="admin_comment", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Добавить комментарий клиенту", callback_data=AdminRequestCallback(action="public_comment", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Написать клиенту", callback_data=AdminRequestCallback(action="message", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Получить вложение", callback_data=AdminRequestCallback(action="attachment", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="История статусов", callback_data=AdminRequestCallback(action="history", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="История сообщений", callback_data=AdminRequestCallback(action="messages", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Завершить заявку", callback_data=AdminRequestCallback(action="complete", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Отменить заявку", callback_data=AdminRequestCallback(action="cancel", request_id=request_id, status=status, page=page).pack())],
            [InlineKeyboardButton(text="Назад", callback_data=AdminRequestCallback(action="page", status=status, page=page).pack())],
        ]
    )


def status_keyboard(request_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Новая", callback_data=AdminRequestCallback(action="set_status", request_id=request_id, status=RequestStatus.NEW).pack())],
            [InlineKeyboardButton(text="В работе", callback_data=AdminRequestCallback(action="set_status", request_id=request_id, status=RequestStatus.IN_PROGRESS).pack())],
            [InlineKeyboardButton(text="Ожидает ответа клиента", callback_data=AdminRequestCallback(action="set_status", request_id=request_id, status=RequestStatus.WAITING_CLIENT).pack())],
            [InlineKeyboardButton(text="Завершена", callback_data=AdminRequestCallback(action="set_status", request_id=request_id, status=RequestStatus.COMPLETED).pack())],
            [InlineKeyboardButton(text="Отменена", callback_data=AdminRequestCallback(action="set_status", request_id=request_id, status=RequestStatus.CANCELLED).pack())],
        ]
    )


def services_admin_keyboard(services: list[Service], page: int, has_previous: bool, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    builder.button(text="Добавить услугу", callback_data=ServiceCallback(action="add", page=page))
    for service in services:
        status = "✅" if service.is_active else "⛔"
        builder.button(text=f"{status} #{service.id} {service.title}", callback_data=ServiceCallback(action="view", service_id=service.id, page=page))
    nav = []
    if has_previous:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=ServiceCallback(action="page", page=page - 1).pack()))
    if has_next:
        nav.append(InlineKeyboardButton(text="▶️ Далее", callback_data=ServiceCallback(action="page", page=page + 1).pack()))
    builder.adjust(1)
    markup = builder.as_markup()
    if nav:
        markup.inline_keyboard.append(nav)
    return markup


def service_card_keyboard(service: Service, page: int) -> InlineKeyboardMarkup:
    toggle_action = "disable" if service.is_active else "enable"
    toggle_text = "Отключить услугу" if service.is_active else "Включить услугу"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить название", callback_data=ServiceCallback(action="edit_title", service_id=service.id, page=page).pack())],
            [InlineKeyboardButton(text="Изменить описание", callback_data=ServiceCallback(action="edit_description", service_id=service.id, page=page).pack())],
            [InlineKeyboardButton(text=toggle_text, callback_data=ServiceCallback(action=toggle_action, service_id=service.id, page=page).pack())],
            [InlineKeyboardButton(text="Удалить услугу", callback_data=ServiceCallback(action="delete", service_id=service.id, page=page).pack())],
            [InlineKeyboardButton(text="Назад", callback_data=ServiceCallback(action="page", page=page).pack())],
        ]
    )


def users_keyboard(users: list[User], page: int, has_previous: bool, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for user in users:
        username = f"@{user.username}" if user.username else user.first_name or str(user.telegram_id)
        blocked = "⛔ " if user.is_blocked else ""
        builder.button(text=f"{blocked}{username}", callback_data=UserCallback(action="view", user_id=user.id, page=page))
    nav = []
    if has_previous:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=UserCallback(action="page", page=page - 1).pack()))
    if has_next:
        nav.append(InlineKeyboardButton(text="▶️ Далее", callback_data=UserCallback(action="page", page=page + 1).pack()))
    builder.adjust(1)
    markup = builder.as_markup()
    if nav:
        markup.inline_keyboard.append(nav)
    return markup


def user_admin_card_keyboard(user: User, page: int) -> InlineKeyboardMarkup:
    block_action = "unblock" if user.is_blocked else "block"
    block_text = "Разблокировать пользователя" if user.is_blocked else "Заблокировать пользователя"
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Заявки пользователя", callback_data=UserCallback(action="requests", user_id=user.id, page=page).pack())],
            [InlineKeyboardButton(text="Написать пользователю", callback_data=UserCallback(action="message", user_id=user.id, page=page).pack())],
            [InlineKeyboardButton(text=block_text, callback_data=UserCallback(action=block_action, user_id=user.id, page=page).pack())],
            [InlineKeyboardButton(text="Назад", callback_data=UserCallback(action="page", page=page).pack())],
        ]
    )


def settings_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить приветствие", callback_data=SettingsCallback(action="welcome").pack())],
            [InlineKeyboardButton(text="Изменить помощь", callback_data=SettingsCallback(action="help").pack())],
            [InlineKeyboardButton(text="Включить приём заявок", callback_data=SettingsCallback(action="enable_requests").pack())],
            [InlineKeyboardButton(text="Выключить приём заявок", callback_data=SettingsCallback(action="disable_requests").pack())],
        ]
    )
