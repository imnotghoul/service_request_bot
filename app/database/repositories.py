from datetime import date, datetime, time

from sqlalchemy import Select, and_, delete, func, or_, select, update
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.constants import ACTIVE_STATUSES, RequestStatus
from app.database.models import (
    RequestAttachment,
    RequestMessage,
    RequestStatusHistory,
    Service,
    ServiceRequest,
    Setting,
    User,
)


class UsersRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get_by_telegram_id(self, telegram_id: int) -> User | None:
        return await self.session.scalar(select(User).where(User.telegram_id == telegram_id))

    async def get_by_id(self, user_id: int) -> User | None:
        return await self.session.get(User, user_id)

    async def upsert_from_telegram(self, telegram_user, admin_ids: set[int]) -> User:
        user = await self.get_by_telegram_id(telegram_user.id)
        is_admin = telegram_user.id in admin_ids
        if user is None:
            user = User(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                full_name=telegram_user.full_name,
                is_admin=is_admin,
            )
            self.session.add(user)
        else:
            user.username = telegram_user.username
            user.first_name = telegram_user.first_name
            user.is_admin = is_admin
        await self.session.flush()
        return user

    async def update_profile(self, user: User, **values: str) -> User:
        for key, value in values.items():
            setattr(user, key, value)
        await self.session.flush()
        return user

    async def list_users(self, offset: int, limit: int) -> list[User]:
        result = await self.session.scalars(select(User).order_by(User.created_at.desc()).offset(offset).limit(limit))
        return list(result)

    async def count_users(self) -> int:
        return await self.session.scalar(select(func.count(User.id))) or 0

    async def set_blocked(self, user_id: int, value: bool) -> None:
        await self.session.execute(update(User).where(User.id == user_id).values(is_blocked=value))


class ServicesRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, service_id: int) -> Service | None:
        return await self.session.get(Service, service_id)

    async def list_all(self, offset: int = 0, limit: int = 100) -> list[Service]:
        result = await self.session.scalars(select(Service).order_by(Service.id.desc()).offset(offset).limit(limit))
        return list(result)

    async def list_active(self) -> list[Service]:
        result = await self.session.scalars(select(Service).where(Service.is_active.is_(True)).order_by(Service.title))
        return list(result)

    async def count(self) -> int:
        return await self.session.scalar(select(func.count(Service.id))) or 0

    async def create(self, title: str, description: str | None) -> Service:
        service = Service(title=title, description=description, is_active=True)
        self.session.add(service)
        await self.session.flush()
        return service

    async def update(self, service: Service, **values: str | bool | None) -> Service:
        for key, value in values.items():
            setattr(service, key, value)
        await self.session.flush()
        return service

    async def delete(self, service: Service) -> None:
        await self.session.delete(service)

    async def has_requests(self, service_id: int) -> bool:
        count = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.service_id == service_id))
        return bool(count)


class RequestsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    def base_query(self) -> Select[tuple[ServiceRequest]]:
        return select(ServiceRequest).options(
            selectinload(ServiceRequest.user),
            selectinload(ServiceRequest.service),
            selectinload(ServiceRequest.attachments),
        )

    async def get(self, request_id: int) -> ServiceRequest | None:
        return await self.session.scalar(self.base_query().where(ServiceRequest.id == request_id))

    async def create(
        self,
        user_id: int,
        service_id: int,
        description: str,
        customer_name: str,
        phone: str,
        city: str,
        preferred_contact_time: str,
        attachment: dict | None = None,
    ) -> ServiceRequest:
        request = ServiceRequest(
            user_id=user_id,
            service_id=service_id,
            description=description,
            customer_name=customer_name,
            phone=phone,
            city=city,
            preferred_contact_time=preferred_contact_time,
            status=RequestStatus.NEW,
        )
        self.session.add(request)
        await self.session.flush()
        if attachment:
            self.session.add(RequestAttachment(request_id=request.id, **attachment))
        self.session.add(RequestStatusHistory(request_id=request.id, old_status=None, new_status=RequestStatus.NEW, changed_by_user_id=user_id))
        await self.session.flush()
        return request

    async def list_user_requests(self, user_id: int, offset: int, limit: int) -> list[ServiceRequest]:
        result = await self.session.scalars(
            self.base_query()
            .where(ServiceRequest.user_id == user_id)
            .order_by(ServiceRequest.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        return list(result)

    async def count_user_requests(self, user_id: int) -> int:
        return await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.user_id == user_id)) or 0

    async def count_user_active_requests(self, user_id: int) -> int:
        return await self.session.scalar(
            select(func.count(ServiceRequest.id)).where(
                ServiceRequest.user_id == user_id,
                ServiceRequest.status.in_(list(ACTIVE_STATUSES)),
            )
        ) or 0

    async def list_admin_requests(self, offset: int, limit: int, status: str | None = None) -> list[ServiceRequest]:
        query = self.base_query().order_by(ServiceRequest.created_at.desc()).offset(offset).limit(limit)
        if status:
            query = query.where(ServiceRequest.status == status)
        result = await self.session.scalars(query)
        return list(result)

    async def count_admin_requests(self, status: str | None = None) -> int:
        query = select(func.count(ServiceRequest.id))
        if status:
            query = query.where(ServiceRequest.status == status)
        return await self.session.scalar(query) or 0

    async def search(self, query_text: str, offset: int, limit: int) -> list[ServiceRequest]:
        digits = "".join(ch for ch in query_text if ch.isdigit())
        conditions = [
            ServiceRequest.phone.ilike(f"%{query_text}%"),
            User.username.ilike(f"%{query_text.lstrip('@')}%"),
        ]
        if digits:
            conditions.extend([ServiceRequest.id == int(digits), User.telegram_id == int(digits)])
        query = (
            self.base_query()
            .join(ServiceRequest.user)
            .where(or_(*conditions))
            .order_by(ServiceRequest.created_at.desc())
            .offset(offset)
            .limit(limit)
        )
        result = await self.session.scalars(query)
        return list(result)

    async def update_status(self, request: ServiceRequest, new_status: str, changed_by_user_id: int | None, comment: str | None = None) -> None:
        old_status = request.status
        request.status = new_status
        self.session.add(
            RequestStatusHistory(
                request_id=request.id,
                old_status=old_status,
                new_status=new_status,
                changed_by_user_id=changed_by_user_id,
                comment=comment,
            )
        )
        await self.session.flush()

    async def update_comments(self, request: ServiceRequest, admin_comment: str | None = None, public_comment: str | None = None) -> None:
        if admin_comment is not None:
            request.admin_comment = admin_comment
        if public_comment is not None:
            request.public_comment = public_comment
        await self.session.flush()

    async def add_message(self, request_id: int, sender_type: str, sender_user_id: int | None, text: str) -> RequestMessage:
        message = RequestMessage(request_id=request_id, sender_type=sender_type, sender_user_id=sender_user_id, message_text=text)
        self.session.add(message)
        await self.session.flush()
        return message

    async def list_messages(self, request_id: int) -> list[RequestMessage]:
        result = await self.session.scalars(select(RequestMessage).where(RequestMessage.request_id == request_id).order_by(RequestMessage.created_at))
        return list(result)

    async def list_history(self, request_id: int) -> list[RequestStatusHistory]:
        result = await self.session.scalars(
            select(RequestStatusHistory).where(RequestStatusHistory.request_id == request_id).order_by(RequestStatusHistory.created_at)
        )
        return list(result)


class SettingsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def get(self, key: str) -> str | None:
        setting = await self.session.scalar(select(Setting).where(Setting.key == key))
        return setting.value if setting else None

    async def set(self, key: str, value: str) -> None:
        setting = await self.session.scalar(select(Setting).where(Setting.key == key))
        if setting is None:
            self.session.add(Setting(key=key, value=value))
        else:
            setting.value = value
        await self.session.flush()


class StatisticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self.session = session

    async def collect(self) -> dict[str, int | str]:
        today_start = datetime.combine(date.today(), time.min)
        total_users = await self.session.scalar(select(func.count(User.id))) or 0
        new_users_today = await self.session.scalar(select(func.count(User.id)).where(User.created_at >= today_start)) or 0
        total_requests = await self.session.scalar(select(func.count(ServiceRequest.id))) or 0
        new_requests_today = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.created_at >= today_start)) or 0
        in_progress = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.status == RequestStatus.IN_PROGRESS)) or 0
        waiting = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.status == RequestStatus.WAITING_CLIENT)) or 0
        completed = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.status == RequestStatus.COMPLETED)) or 0
        cancelled = await self.session.scalar(select(func.count(ServiceRequest.id)).where(ServiceRequest.status == RequestStatus.CANCELLED)) or 0
        popular = await self.session.execute(
            select(Service.title, func.count(ServiceRequest.id).label("count"))
            .join(ServiceRequest, ServiceRequest.service_id == Service.id)
            .group_by(Service.id)
            .order_by(func.count(ServiceRequest.id).desc())
            .limit(1)
        )
        popular_row = popular.first()
        completed_percent = int(completed / total_requests * 100) if total_requests else 0
        return {
            "total_users": total_users,
            "new_users_today": new_users_today,
            "total_requests": total_requests,
            "new_requests_today": new_requests_today,
            "in_progress": in_progress,
            "waiting": waiting,
            "completed": completed,
            "cancelled": cancelled,
            "popular_service": popular_row[0] if popular_row else "Нет данных",
            "completed_percent": completed_percent,
        }
