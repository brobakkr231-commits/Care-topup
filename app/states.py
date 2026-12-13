"""Shared runtime state + FSM states."""
from aiogram.fsm.state import State, StatesGroup

SUPPORT = set()  # user ids currently chatting with support


class Dep(StatesGroup):
    amount = State()
    photo = State()


class Adm(StatesGroup):
    wait = State()
    reply = State()
    emoji = State()
