from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import DEFAULT_HELP_TEXT, DEFAULT_WELCOME_TEXT
from app.database.repositories import SettingsRepository
from app.utils.validators import is_enabled


class SettingsService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = SettingsRepository(session)

    async def welcome_text(self) -> str:
        return await self.repository.get("welcome_text") or DEFAULT_WELCOME_TEXT

    async def help_text(self) -> str:
        return await self.repository.get("help_text") or DEFAULT_HELP_TEXT

    async def requests_enabled(self) -> bool:
        return is_enabled(await self.repository.get("requests_enabled"))

    async def set_welcome_text(self, value: str) -> None:
        await self.repository.set("welcome_text", value)

    async def set_help_text(self, value: str) -> None:
        await self.repository.set("help_text", value)

    async def set_requests_enabled(self, value: bool) -> None:
        await self.repository.set("requests_enabled", "true" if value else "false")
