from sqlalchemy.ext.asyncio import AsyncSession

from app.database.repositories import StatisticsRepository


class StatisticsService:
    def __init__(self, session: AsyncSession) -> None:
        self.repository = StatisticsRepository(session)

    async def text(self) -> str:
        data = await self.repository.collect()
        return (
            "📊 Статистика\n\n"
            f"Пользователей всего: {data['total_users']}\n"
            f"Новых пользователей сегодня: {data['new_users_today']}\n\n"
            f"Заявок всего: {data['total_requests']}\n"
            f"Новых сегодня: {data['new_requests_today']}\n"
            f"В работе: {data['in_progress']}\n"
            f"Ожидают ответа: {data['waiting']}\n"
            f"Завершено: {data['completed']}\n"
            f"Отменено: {data['cancelled']}\n\n"
            f"Самая популярная услуга: {data['popular_service']}\n"
            f"Процент завершённых заявок: {data['completed_percent']}%"
        )
