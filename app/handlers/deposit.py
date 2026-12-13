"""Deposit flow: user sends amount + receipt, admin approves."""
import logging
import math

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMINS, B_DEP
from db import deposit_set, get, run
from states import Dep
from ui import T, ack, card, esc, kb, main_kb, reset, usd

router = Router()


@router.message(T(B_DEP))
async def dep(m: Message, state: FSMContext):
    await reset(m, state)
    await state.set_state(Dep.amount)
    await m.answer(card("💲 បញ្ចូលទឹកប្រាក់", "សរសេរចំនួនទឹកប្រាក់ (USD)", "ឧទាហរណ៍: <code>5</code>", "", "/cancel ដើម្បីបោះបង់"))


@router.message(Dep.amount)
async def dep_amount(m: Message, state: FSMContext):
    try:
        a = round(float((m.text or "").replace("$", "").replace(",", ".").strip()), 2)
    except ValueError:
        a = 0
    if not math.isfinite(a) or a <= 0 or a > 100000:
        return await m.answer("❌ សូមសរសេរលេខ ឧ. 5")
    await state.update_data(amount=a)
    await state.set_state(Dep.photo)
    await m.answer(card("💳 ព័ត៌មានទូទាត់", get("pay_info", "សូមទូទាត់ទៅគណនីរបស់ហាង"), "", f"💵 ចំនួន: <b>{usd(a)}</b>",
                        "📸 បន្ទាប់ពីទូទាត់ ផ្ញើរូបបង្កាន់ដៃមកទីនេះ"))


@router.message(Dep.photo, F.photo)
async def dep_photo(m: Message, state: FSMContext):
    a = (await state.get_data()).get("amount")
    if not a:
        await state.clear()
        return await m.answer("សូមចុច 💲 បញ្ចូលទឹកប្រាក់ ម្តងទៀត", reply_markup=main_kb(m.from_user.id))
    await state.clear()
    did = run("INSERT INTO deposits(user_id,amount) VALUES(?,?)", (m.from_user.id, a))
    cap = f"💲 Deposit #{did}\n👤 {esc(m.from_user.full_name)} (<code>{m.from_user.id}</code>)\n💵 {usd(a)}"
    for adm in ADMINS:
        try:
            await m.bot.send_photo(adm, m.photo[-1].file_id, caption=cap,
                                   reply_markup=kb([[("✅ យល់ព្រម", f"dp:ok:{did}", "success"), ("❌ បដិសេធ", f"dp:no:{did}", "danger")]]))
        except Exception as e:
            logging.warning("cannot notify admin %s: %s", adm, e)
    await m.answer("⏳ បានផ្ញើទៅ admin សូមរង់ចាំការបញ្ជាក់", reply_markup=main_kb(m.from_user.id))


@router.message(Dep.photo)
async def dep_photo_bad(m: Message):
    await m.answer("📸 សូមផ្ញើជារូបភាព")


@router.callback_query(F.data.startswith("dp:"), F.from_user.id.in_(ADMINS))
async def dp_cb(cq: CallbackQuery):
    try:
        _, decision, did = cq.data.split(":")
        did = int(did)
        if decision not in ("ok", "no"):
            raise ValueError("invalid decision")
    except (ValueError, TypeError):
        return await ack(cq, "សំណើមិនត្រឹមត្រូវ", show_alert=True)
    d = deposit_set(did, "ok" if decision == "ok" else "no")  # atomic: can never be approved twice
    if not d:
        return await ack(cq, "ដំណើរការរួចហើយ", show_alert=True)
    if decision == "ok":
        msg, mark = f"✅ ការបញ្ចូលទឹកប្រាក់ {usd(d['amount'])} ត្រូវបានយល់ព្រម", "✅ APPROVED"
    else:
        msg, mark = "❌ ការបញ្ចូលទឹកប្រាក់ត្រូវបានបដិសេធ", "❌ REJECTED"
    try:
        await cq.bot.send_message(d["user_id"], msg)
    except Exception:
        pass
    try:
        await cq.message.edit_caption(caption=(cq.message.caption or "") + f"\n\n{mark}", reply_markup=None)
    except Exception:
        try:
            await cq.message.edit_reply_markup(reply_markup=None)
        except Exception:
            pass
    await ack(cq, mark)
