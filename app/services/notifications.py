import logging

from aiogram import Bot
from aiogram.exceptions import TelegramAPIError

from app.core.constants import STATUS_LABELS
from app.database.models import ServiceRequest, User

logger = logging.getLogger(__name__)


class NotificationService:
    def __init__(self, bot: Bot, admin_ids: set[int]) -> None:
        self.bot = bot
        self.admin_ids = admin_ids

    async def send_to_user(self, telegram_id: int, text: str, reply_markup=None) -> None:
        try:
            await self.bot.send_message(telegram_id, text, reply_markup=reply_markup)
        except TelegramAPIError:
            logger.exception("Failed to send message to user %s", telegram_id)

    async def send_to_admins(self, text: str, reply_markup=None) -> None:
        for admin_id in self.admin_ids:
            try:
                await self.bot.send_message(admin_id, text, reply_markup=reply_markup)
            except TelegramAPIError:
                logger.exception("Failed to send message to admin %s", admin_id)

    async def notify_new_request(self, request: ServiceRequest) -> None:
        await self.send_to_admins(
            f"Новая заявка #{request.id}\n"
            f"Услуга: {request.service.title}\n"
            f"Клиент: {request.customer_name}\n"
            f"Телефон: {request.phone}\n"
            f"Город: {request.city}"
        )

    async def notify_status_changed(self, request: ServiceRequest, comment: str | None = None) -> None:
        text = f"Статус заявки #{request.id} изменён: {STATUS_LABELS.get(request.status, request.status)}"
        if comment:
            text += f"\nКомментарий: {comment}"
        await self.send_to_user(request.user.telegram_id, text)

    async def notify_request_cancelled_by_user(self, request: ServiceRequest) -> None:
        await self.send_to_admins(f"Пользователь отменил заявку #{request.id}.")

    async def notify_user_message(self, request: ServiceRequest, text: str) -> None:
        await self.send_to_admins(f"Пользователь написал по заявке #{request.id}:\n{text}")

    async def notify_support_message(self, user: User, text: str, reply_markup=None) -> None:
        username = f"@{user.username}" if user.username else "—"
        await self.send_to_admins(
            f"Сообщение в поддержку\n"
            f"Пользователь: {user.first_name or '—'}\n"
            f"Username: {username}\n"
            f"Telegram ID: {user.telegram_id}\n\n"
            f"{text}",
            reply_markup=reply_markup,
        )
