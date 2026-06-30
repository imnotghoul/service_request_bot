from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DEFAULT_HELP_TEXT, DEFAULT_WELCOME_TEXT
from app.database.models import Service, Setting


DEFAULT_SERVICES = [
    ("Ремонт телефона", "Диагностика и ремонт смартфонов."),
    ("Ремонт ноутбука", "Аппаратный и программный ремонт ноутбуков."),
    ("Ремонт ПК", "Обслуживание и ремонт стационарных компьютеров."),
    ("Настройка Windows", "Установка, настройка и восстановление Windows."),
    ("Установка программ", "Установка и настройка прикладного ПО."),
    ("Консультация", "Консультация по ремонту и настройке техники."),
]


async def seed_database(session: AsyncSession) -> None:
    services_count = len(list(await session.scalars(select(Service))))
    if services_count == 0:
        session.add_all([Service(title=title, description=description, is_active=True) for title, description in DEFAULT_SERVICES])

    defaults = {
        "welcome_text": DEFAULT_WELCOME_TEXT,
        "help_text": DEFAULT_HELP_TEXT,
        "requests_enabled": "true",
    }
    for key, value in defaults.items():
        setting = await session.scalar(select(Setting).where(Setting.key == key))
        if setting is None:
            session.add(Setting(key=key, value=value))

    await session.commit()
