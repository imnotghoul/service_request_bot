from aiogram.fsm.state import State, StatesGroup


class CreateRequestState(StatesGroup):
    service = State()
    description = State()
    attachment_choice = State()
    attachment = State()
    customer_name = State()
    phone = State()
    city = State()
    preferred_contact_time = State()
    confirmation = State()


class UserRequestMessageState(StatesGroup):
    text = State()
