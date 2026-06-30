from enum import StrEnum


class RequestStatus(StrEnum):
    NEW = "new"
    IN_PROGRESS = "in_progress"
    WAITING_CLIENT = "waiting_client"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class AttachmentType(StrEnum):
    PHOTO = "photo"
    DOCUMENT = "document"


class SenderType(StrEnum):
    USER = "user"
    ADMIN = "admin"


STATUS_LABELS: dict[str, str] = {
    RequestStatus.NEW: "Новая",
    RequestStatus.IN_PROGRESS: "В работе",
    RequestStatus.WAITING_CLIENT: "Ожидает ответа клиента",
    RequestStatus.COMPLETED: "Завершена",
    RequestStatus.CANCELLED: "Отменена",
}

ACTIVE_STATUSES = {
    RequestStatus.NEW,
    RequestStatus.IN_PROGRESS,
    RequestStatus.WAITING_CLIENT,
}

DEFAULT_WELCOME_TEXT = "Здравствуйте. Здесь можно оставить заявку на ремонт техники и отслеживать её статус."
DEFAULT_HELP_TEXT = "Здесь вы можете оставить заявку, посмотреть её статус и связаться с поддержкой."

USER_MENU_REQUEST = "📝 Оставить заявку"
USER_MENU_MY_REQUESTS = "📋 Мои заявки"
USER_MENU_PROFILE = "👤 Профиль"
USER_MENU_SUPPORT = "💬 Поддержка"
USER_MENU_HELP = "ℹ️ Помощь"

ADMIN_MENU_NEW_REQUESTS = "📥 Новые заявки"
ADMIN_MENU_ALL_REQUESTS = "📋 Все заявки"
ADMIN_MENU_SEARCH_REQUEST = "🔎 Найти заявку"
ADMIN_MENU_SERVICES = "🛠 Услуги"
ADMIN_MENU_USERS = "👥 Пользователи"
ADMIN_MENU_STATISTICS = "📊 Статистика"
ADMIN_MENU_SETTINGS = "⚙️ Настройки"
ADMIN_MENU_USER_MENU = "↩️ Главное меню"
