from datetime import datetime

from app.core.constants import STATUS_LABELS
from app.database.models import RequestMessage, RequestStatusHistory, Service, ServiceRequest, User


def format_datetime(value: datetime | None) -> str:
    return value.strftime("%d.%m.%Y %H:%M") if value else "—"


def status_label(status: str) -> str:
    return STATUS_LABELS.get(status, status)


def format_request_short(request: ServiceRequest) -> str:
    description = request.description[:120] + "..." if len(request.description) > 120 else request.description
    return (
        f"#{request.id} | {request.service.title}\n"
        f"Клиент: {request.customer_name}\n"
        f"Телефон: {request.phone}\n"
        f"Город: {request.city}\n"
        f"Статус: {status_label(request.status)}\n"
        f"Дата: {format_datetime(request.created_at)}\n"
        f"{description}"
    )


def format_user_request_card(request: ServiceRequest) -> str:
    public_comment = f"\nКомментарий: {request.public_comment}" if request.public_comment else ""
    return (
        f"Заявка #{request.id}\n\n"
        f"Услуга: {request.service.title}\n"
        f"Описание: {request.description}\n"
        f"Статус: {status_label(request.status)}\n"
        f"Имя: {request.customer_name}\n"
        f"Телефон: {request.phone}\n"
        f"Город: {request.city}\n"
        f"Удобное время: {request.preferred_contact_time or '—'}"
        f"{public_comment}\n"
        f"Создана: {format_datetime(request.created_at)}\n"
        f"Обновлена: {format_datetime(request.updated_at)}"
    )


def format_admin_request_card(request: ServiceRequest) -> str:
    attachment = "есть" if request.attachments else "нет"
    username = f"@{request.user.username}" if request.user.username else "—"
    return (
        f"Заявка #{request.id}\n\n"
        f"Услуга: {request.service.title}\n"
        f"Описание: {request.description}\n"
        f"Клиент: {request.customer_name}\n"
        f"Телефон: {request.phone}\n"
        f"Город: {request.city}\n"
        f"Удобное время: {request.preferred_contact_time or '—'}\n"
        f"Telegram ID: {request.user.telegram_id}\n"
        f"Username: {username}\n"
        f"Статус: {status_label(request.status)}\n"
        f"Внутренний комментарий: {request.admin_comment or '—'}\n"
        f"Комментарий клиенту: {request.public_comment or '—'}\n"
        f"Создана: {format_datetime(request.created_at)}\n"
        f"Обновлена: {format_datetime(request.updated_at)}\n"
        f"Вложение: {attachment}"
    )


def format_profile(user: User, total_requests: int, active_requests: int) -> str:
    username = f"@{user.username}" if user.username else "—"
    return (
        f"Профиль\n\n"
        f"Имя Telegram: {user.first_name or '—'}\n"
        f"Username: {username}\n"
        f"Telegram ID: {user.telegram_id}\n"
        f"Дата регистрации: {format_datetime(user.created_at)}\n"
        f"Сохранённое имя: {user.full_name or '—'}\n"
        f"Телефон: {user.phone or '—'}\n"
        f"Город: {user.city or '—'}\n"
        f"Всего заявок: {total_requests}\n"
        f"Активных заявок: {active_requests}"
    )


def format_service(service: Service) -> str:
    status = "активна" if service.is_active else "отключена"
    return f"#{service.id} | {service.title}\n{service.description or 'Без описания'}\nСтатус: {status}"


def format_history(history: list[RequestStatusHistory]) -> str:
    if not history:
        return "История статусов пуста."
    lines = ["История статусов:"]
    for item in history:
        lines.append(
            f"{format_datetime(item.created_at)}: {status_label(item.old_status) if item.old_status else '—'} → "
            f"{status_label(item.new_status)}"
            f"{f' | {item.comment}' if item.comment else ''}"
        )
    return "\n".join(lines)


def format_messages(messages: list[RequestMessage]) -> str:
    if not messages:
        return "История сообщений пуста."
    lines = ["История сообщений:"]
    for item in messages:
        sender = "Клиент" if item.sender_type == "user" else "Админ"
        lines.append(f"{format_datetime(item.created_at)} | {sender}: {item.message_text}")
    return "\n".join(lines)
