"""Shared UI helpers: formatting, keyboards, message sending."""
import html
import logging

from aiogram import F
from aiogram.fsm.context import FSMContext
from aiogram.types import (InlineKeyboardButton, InlineKeyboardMarkup, KeyboardButton,
                           Message, ReplyKeyboardMarkup, WebAppInfo)

from config import (ADMINS, B_ACC, B_ADM, B_APP, B_DEP, B_HELP, B_ORD, B_PROD, B_SUP, WEBAPP)
from db import db, touch
from states import SUPPORT


LINE = "━━━━━━━━━━━━━━"


def card(title, *lines):
    """Consistent clean message layout: bold title, divider, body lines."""
    return f"<b>{title}</b>\n{LINE}\n" + "\n".join(lines)


def esc(s): return html.escape(str(s if s is not None else ""))
def usd(x): return f"${(x or 0):,.2f}"


def kb(rows):
    """rows of (text, callback_data[, style]); style = danger (red) / success (green) / primary (blue)."""
    out = []
    for row in rows:
        line = []
        for t, d, *st in row:
            extra = {"style": st[0]} if st else {}
            line.append(InlineKeyboardButton(text=t, callback_data=d, **extra))
        out.append(line)
    return InlineKeyboardMarkup(inline_keyboard=out)


def T(b):
    """Filter for a reply-keyboard button; also matches when its leading emoji became a premium icon."""
    plain = b.split(" ", 1)[-1]
    return F.func(lambda m: m.text in (b, plain))


async def ack(cq, *a, **kw):
    """Answer a callback query, ignoring 'already answered / too old' errors."""
    try:
        await cq.answer(*a, **kw)
    except Exception:
        pass


async def show(cq, text, markup=None, photo=None):
    """Replace the callback's message with a new one (photo+caption if possible, text otherwise)."""
    chat = cq.message.chat.id if cq.message else cq.from_user.id
    try:
        await cq.message.delete()
    except Exception:
        pass
    sent = False
    if photo and len(text) <= 1024:
        try:
            await cq.bot.send_photo(chat, photo, caption=text, reply_markup=markup)
            sent = True
        except Exception as e:  # bad/expired file_id etc. -> fall back to plain text
            logging.warning("send_photo failed (%s), falling back to text", e)
    if not sent:
        await cq.bot.send_message(chat, text, reply_markup=markup)
    await ack(cq)


def main_kb(uid):
    app = KeyboardButton(text=B_APP, web_app=WebAppInfo(url=WEBAPP)) if WEBAPP else KeyboardButton(text=B_APP)
    rows = [[KeyboardButton(text=B_ACC), KeyboardButton(text=B_PROD)],
            [KeyboardButton(text=B_SUP)],
            [KeyboardButton(text=B_DEP), KeyboardButton(text=B_ORD)],
            [KeyboardButton(text=B_HELP), app]]
    if uid in ADMINS:
        rows.append([KeyboardButton(text=B_ADM)])
    return ReplyKeyboardMarkup(keyboard=rows, resize_keyboard=True, input_field_placeholder="ចុចប៊ូតុងខាងក្រោម...")


def cats_kb():
    btns = [(f"{c['icon']} {c['name']}", f"c:{c['id']}") for c in db("SELECT * FROM categories ORDER BY pos,id")]
    rows = [btns[i:i + 2] for i in range(0, len(btns), 2)]  # 2 per row = tidy
    return kb(rows or [[("(គ្មានប្រភេទ)", "noop")]])


async def reset(m: Message, state: FSMContext):
    SUPPORT.discard(m.from_user.id)
    await state.clear()
    touch(m.from_user)
