from aiogram.fsm.state import State, StatesGroup


class ProfileState(StatesGroup):
    full_name = State()
    phone = State()
    city = State()
