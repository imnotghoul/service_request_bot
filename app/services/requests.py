from sqlalchemy.ext.asyncio import AsyncSession

from app.core.constants import ACTIVE_STATUSES, RequestStatus, SenderType
from app.database.models import ServiceRequest, User
from app.database.repositories import RequestsRepository, ServicesRepository, UsersRepository


class RequestError(Exception):
    pass


class RequestsService:
    def __init__(self, session: AsyncSession) -> None:
        self.requests = RequestsRepository(session)
        self.services = ServicesRepository(session)
        self.users = UsersRepository(session)

    async def create_request(self, user: User, data: dict) -> ServiceRequest:
        if user.is_blocked:
            raise RequestError("Заблокированный пользователь не может создавать заявки.")
        service = await self.services.get(int(data["service_id"]))
        if service is None or not service.is_active:
            raise RequestError("Услуга не найдена.")
        request = await self.requests.create(
            user_id=user.id,
            service_id=service.id,
            description=data["description"],
            customer_name=data["customer_name"],
            phone=data["phone"],
            city=data["city"],
            preferred_contact_time=data["preferred_contact_time"],
            attachment=data.get("attachment"),
        )
        user.full_name = data["customer_name"]
        user.phone = data["phone"]
        user.city = data["city"]
        request.service = service
        request.user = user
        return request

    async def cancel_by_user(self, request: ServiceRequest, user: User) -> None:
        if request.user_id != user.id:
            raise RequestError("Заявка не найдена.")
        if request.status not in ACTIVE_STATUSES:
            raise RequestError("Нельзя отменить завершённую или уже отменённую заявку.")
        await self.requests.update_status(request, RequestStatus.CANCELLED, user.id, "Отменена пользователем")

    async def change_status(self, request: ServiceRequest, status: str, admin_user_id: int | None, comment: str | None = None) -> None:
        await self.requests.update_status(request, status, admin_user_id, comment)

    async def add_user_message(self, request: ServiceRequest, user: User, text: str) -> None:
        if request.user_id != user.id:
            raise RequestError("Заявка не найдена.")
        await self.requests.add_message(request.id, SenderType.USER, user.id, text)

    async def add_admin_message(self, request: ServiceRequest, admin: User, text: str) -> None:
        await self.requests.add_message(request.id, SenderType.ADMIN, admin.id, text)
