from aiogram.fsm.state import State, StatesGroup


class RecordStates(StatesGroup):
    waiting_quantity = State()


class ReportStates(StatesGroup):
    waiting_period = State()
    waiting_date = State()
