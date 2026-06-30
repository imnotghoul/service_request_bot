# Telegram Service Request Bot

Telegram-бот для приёма и обработки заявок на ремонт техники. Проект построен на асинхронном стеке: aiogram 3, SQLAlchemy 2 async и SQLite.

## Возможности пользователя

- регистрация через `/start`;
- создание заявки с выбором услуги, описанием проблемы и вложением;
- автоматическая подстановка данных из профиля;
- просмотр своих заявок и статусов;
- отмена активных заявок;
- сообщения по конкретной заявке;
- обращение в поддержку;
- редактирование имени, телефона и города.

## Возможности администратора

- доступ к админ-панели через `/admin` по Telegram ID из `.env`;
- просмотр новых и всех заявок с фильтрами;
- карточка заявки с данными клиента, статусом, комментариями и вложением;
- смена статуса заявки с записью истории;
- внутренние комментарии и комментарии для клиента;
- отправка сообщений клиенту;
- поиск заявки по номеру, телефону, Telegram ID и username;
- управление услугами;
- просмотр пользователей, блокировка и разблокировка;
- отправка сообщений пользователям;
- статистика по пользователям, заявкам и популярным услугам;
- управление текстами приветствия, помощи и приёмом заявок.

## Стек

- Python 3.11+
- aiogram 3
- SQLAlchemy 2 async
- SQLite
- aiosqlite
- pydantic-settings
- python-dotenv
- APScheduler
- Docker

## Структура проекта

```text
service_request_bot/
├── app/
│   ├── bot/
│   │   ├── handlers/
│   │   ├── keyboards/
│   │   ├── middlewares/
│   │   ├── states/
│   │   └── routers.py
│   ├── core/
│   ├── database/
│   ├── services/
│   ├── utils/
│   └── main.py
├── .env.example
├── .gitignore
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── README.md
```

## Запуск

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python -m app.main
```

Для Windows:

```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
python -m app.main
```

## Пример .env

```env
BOT_TOKEN=123456789:telegram_bot_token
ADMIN_IDS=123456789,987654321
DATABASE_URL=sqlite+aiosqlite:///service_requests.db
```

Администратор определяется по Telegram ID из `ADMIN_IDS`. Можно указать один ID или несколько через запятую.

## Команды бота

- `/start` — регистрация и главное меню;
- `/menu` — главное меню;
- `/help` — помощь;
- `/cancel` — отмена текущего действия;
- `/admin` — админ-панель.

## База данных

При первом запуске создаются таблицы:

- `users`;
- `services`;
- `requests`;
- `request_attachments`;
- `request_messages`;
- `request_status_history`;
- `settings`.

Если услуг ещё нет, бот создаёт базовый набор услуг для ремонта техники. Настройки `welcome_text`, `help_text` и `requests_enabled` также создаются автоматически.

## Docker

```bash
cp .env.example .env
docker compose up --build -d
```

## Скриншоты

Раздел подготовлен для добавления скриншотов Telegram-интерфейса после запуска и настройки реального бота.

## Что можно улучшить

- добавить Alembic для миграций;
- вынести тексты в отдельный слой локализации;
- добавить PostgreSQL-профиль для production;
- добавить тесты сервисного слоя;
- добавить экспорт статистики в CSV;
- добавить web-панель администратора.
