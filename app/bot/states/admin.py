from aiogram.fsm.state import State, StatesGroup


class AdminRequestState(StatesGroup):
    search = State()
    status_comment = State()
    admin_comment = State()
    public_comment = State()
    message_to_client = State()


class AdminServiceState(StatesGroup):
    title = State()
    description = State()
    edit_title = State()
    edit_description = State()


class AdminUserState(StatesGroup):
    message = State()


class AdminSettingsState(StatesGroup):
    welcome_text = State()
    help_text = State()
