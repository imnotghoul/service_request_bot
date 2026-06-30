from aiogram.fsm.state import State, StatesGroup


class SupportState(StatesGroup):
    message = State()


class AdminSupportReplyState(StatesGroup):
    message = State()
