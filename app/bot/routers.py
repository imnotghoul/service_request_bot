from aiogram import Router

from app.bot.handlers import common
from app.bot.handlers.admin import admin_menu, requests as admin_requests, services, settings, statistics, users
from app.bot.handlers.user import help as user_help
from app.bot.handlers.user import menu, profile, requests as user_requests, start, support


def setup_routers() -> Router:
    router = Router()
    router.include_router(common.router)
    router.include_router(start.router)
    router.include_router(menu.router)
    router.include_router(user_help.router)
    router.include_router(profile.router)
    router.include_router(user_requests.router)
    router.include_router(support.router)
    router.include_router(admin_menu.router)
    router.include_router(admin_requests.router)
    router.include_router(services.router)
    router.include_router(users.router)
    router.include_router(statistics.router)
    router.include_router(settings.router)
    return router
