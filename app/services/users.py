from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User
from app.database.repositories import RequestsRepository, UsersRepository


class UsersService:
    def __init__(self, session: AsyncSession) -> None:
        self.users = UsersRepository(session)
        self.requests = RequestsRepository(session)

    async def get_or_create_from_telegram(self, telegram_user, admin_ids: set[int]) -> User:
        return await self.users.upsert_from_telegram(telegram_user, admin_ids)

    async def profile_stats(self, user: User) -> tuple[int, int]:
        total = await self.requests.count_user_requests(user.id)
        active = await self.requests.count_user_active_requests(user.id)
        return total, active

    async def update_profile(self, user: User, **values: str) -> User:
        return await self.users.update_profile(user, **values)
