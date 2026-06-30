from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton, ReplyKeyboardMarkup
from aiogram.utils.keyboard import InlineKeyboardBuilder

from app.bot.keyboards.callbacks import RequestCallback
from app.core.constants import (
    ACTIVE_STATUSES,
    USER_MENU_HELP,
    USER_MENU_MY_REQUESTS,
    USER_MENU_PROFILE,
    USER_MENU_REQUEST,
    USER_MENU_SUPPORT,
)
from app.database.models import Service, ServiceRequest
from app.utils.formatters import status_label


def user_main_menu() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=USER_MENU_REQUEST)],
            [KeyboardButton(text=USER_MENU_MY_REQUESTS), KeyboardButton(text=USER_MENU_PROFILE)],
            [KeyboardButton(text=USER_MENU_SUPPORT), KeyboardButton(text=USER_MENU_HELP)],
        ],
        resize_keyboard=True,
    )


def services_keyboard(services: list[Service]) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for service in services:
        builder.button(text=service.title, callback_data=f"create_service:{service.id}")
    builder.button(text="❌ Отменить", callback_data="create_cancel")
    builder.adjust(1)
    return builder.as_markup()


def attachment_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📷 Прикрепить фото", callback_data="attach_photo")],
            [InlineKeyboardButton(text="📄 Прикрепить файл", callback_data="attach_document")],
            [InlineKeyboardButton(text="Пропустить", callback_data="attach_skip")],
        ]
    )


def request_confirmation_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="✅ Подтвердить", callback_data="request_confirm")],
            [InlineKeyboardButton(text="✏️ Заполнить заново", callback_data="request_restart")],
            [InlineKeyboardButton(text="❌ Отменить", callback_data="request_cancel")],
        ]
    )


def user_requests_keyboard(requests: list[ServiceRequest], page: int, has_previous: bool, has_next: bool) -> InlineKeyboardMarkup:
    builder = InlineKeyboardBuilder()
    for request in requests:
        builder.button(
            text=f"#{request.id} | {request.service.title} | {status_label(request.status)}",
            callback_data=RequestCallback(action="view", request_id=request.id, page=page),
        )
    nav = []
    if has_previous:
        nav.append(InlineKeyboardButton(text="◀️ Назад", callback_data=RequestCallback(action="page", request_id=0, page=page - 1).pack()))
    if has_next:
        nav.append(InlineKeyboardButton(text="▶️ Далее", callback_data=RequestCallback(action="page", request_id=0, page=page + 1).pack()))
    builder.adjust(1)
    markup = builder.as_markup()
    if nav:
        markup.inline_keyboard.append(nav)
    return markup


def user_request_card_keyboard(request: ServiceRequest, page: int = 0) -> InlineKeyboardMarkup:
    rows = [[InlineKeyboardButton(text="Написать по заявке", callback_data=RequestCallback(action="message", request_id=request.id, page=page).pack())]]
    if request.status in ACTIVE_STATUSES:
        rows.append([InlineKeyboardButton(text="Отменить заявку", callback_data=RequestCallback(action="cancel", request_id=request.id, page=page).pack())])
    rows.append([InlineKeyboardButton(text="Назад", callback_data=RequestCallback(action="page", request_id=0, page=page).pack())])
    return InlineKeyboardMarkup(inline_keyboard=rows)


def profile_keyboard() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Изменить имя", callback_data="profile_name")],
            [InlineKeyboardButton(text="Изменить телефон", callback_data="profile_phone")],
            [InlineKeyboardButton(text="Изменить город", callback_data="profile_city")],
            [InlineKeyboardButton(text="Назад", callback_data="profile_back")],
        ]
    )
