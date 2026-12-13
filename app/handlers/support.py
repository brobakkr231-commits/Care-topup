"""Support chat: user <-> admins. Must be registered LAST (catch-all for users in SUPPORT)."""
from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMINS
from states import SUPPORT, Adm
from ui import ack, esc, kb

router = Router()


@router.callback_query(F.data.startswith("sr:"), F.from_user.id.in_(ADMINS))
async def sup_reply(cq: CallbackQuery, state: FSMContext):
    await state.set_state(Adm.reply)
    await state.update_data(uid=int(cq.data[3:]))
    await cq.bot.send_message(cq.from_user.id, "↩️ សរសេរចម្លើយ (/cancel បោះបង់)")
    await ack(cq)


@router.callback_query(F.data.startswith("se:"), F.from_user.id.in_(ADMINS))
async def sup_end(cq: CallbackQuery):
    uid = int(cq.data[3:])
    SUPPORT.discard(uid)
    try:
        await cq.bot.send_message(uid, "✅ Support បានបញ្ចប់ អរគុណ!")
    except Exception:
        pass
    try:
        await cq.message.edit_reply_markup(reply_markup=None)
    except Exception:
        pass
    await ack(cq, "Chat ended")


@router.message(Adm.reply, F.from_user.id.in_(ADMINS))
async def sup_send(m: Message, state: FSMContext):
    uid = (await state.get_data())["uid"]
    await state.clear()
    try:
        await m.copy_to(uid)
        await m.answer("✅ បានផ្ញើ")
    except Exception:
        await m.answer("❌ ផ្ញើមិនបាន")


@router.message(F.chat.type == "private", F.func(lambda m: m.from_user.id in SUPPORT))
async def sup_fwd(m: Message):
    u = m.from_user
    head = f"💬 {esc(u.full_name)} ({u.id})"
    markup = kb([[("↩️ Reply", f"sr:{u.id}", "success"), ("❌ End chat", f"se:{u.id}", "danger")]])
    for adm in ADMINS:
        try:
            if m.text:
                await m.bot.send_message(adm, f"{head}\n\n{esc(m.text)}", reply_markup=markup)
            elif m.content_type in ("photo", "video", "audio", "voice", "document", "animation"):
                cap = head + (f"\n\n{esc(m.caption)}" if m.caption else "")
                await m.copy_to(adm, caption=cap, reply_markup=markup)
            else:
                await m.bot.send_message(adm, head)
                await m.copy_to(adm, reply_markup=markup)
        except Exception:
            pass
