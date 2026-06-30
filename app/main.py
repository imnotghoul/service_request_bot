import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode

from app.bot.middlewares.database import DatabaseMiddleware
from app.bot.routers import setup_routers
from app.core.config import get_settings
from app.core.logging import setup_logging
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import engine, session_factory


async def init_database() -> None:
    async with engine.begin() as connection:
        await connection.run_sync(Base.metadata.create_all)
    async with session_factory() as session:
        await seed_database(session)


async def main() -> None:
    setup_logging()
    settings = get_settings()
    await init_database()
    bot = Bot(settings.bot_token, default=DefaultBotProperties(parse_mode=ParseMode.HTML))
    dispatcher = Dispatcher()
    dispatcher.update.middleware(DatabaseMiddleware())
    dispatcher.include_router(setup_routers())
    logging.getLogger(__name__).info("Bot started")
    await dispatcher.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
