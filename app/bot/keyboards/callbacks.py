from aiogram.filters.callback_data import CallbackData


class RequestCallback(CallbackData, prefix="req"):
    action: str
    request_id: int
    page: int = 0


class AdminRequestCallback(CallbackData, prefix="areq"):
    action: str
    request_id: int = 0
    status: str = "all"
    page: int = 0


class ServiceCallback(CallbackData, prefix="svc"):
    action: str
    service_id: int = 0
    page: int = 0


class UserCallback(CallbackData, prefix="usr"):
    action: str
    user_id: int = 0
    page: int = 0


class SettingsCallback(CallbackData, prefix="set"):
    action: str
