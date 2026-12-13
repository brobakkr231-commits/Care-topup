"""Admin: manage Telegram Premium emoji - panel button '✨ Premium emoji' or /emoji."""
from aiogram import F, Router
from aiogram.filters import Command, CommandObject
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

import premium
from config import ADMINS
from db import db, run
from states import Adm
from ui import card, kb, reset, show

router = Router()

ADD_HELP = card("➕ បន្ថែម Premium emoji",
                "ផ្ញើសារមួយដែលមាន <b>premium emoji</b> (អាចច្រើនក្នុងសារតែមួយ)",
                "ឧ. ផ្ញើ premium 🛒 → គ្រប់ 🛒 ក្នុង bot ប្តូរជា premium",
                "", "ឬដាក់ដោយ ID៖ <code>/emoji 🛒 5368324170671202286</code>",
                "ឬតាម role៖ <code>/emoji user_games 5368324170671202286</code>", "", "/cancel បោះបង់")


def menu():
    on = premium.PE_ON
    learned = db("SELECT COUNT(*) c FROM settings WHERE k LIKE 'pe:%'")[0]["c"]
    txt = card("✨ Premium emoji",
               f"ស្ថានភាព: <b>{'ON ✅' if on else 'OFF ❌'}</b>",
               f"📚 ក្នុង Emoji_Premium.json: <b>{len(premium.read_json())}</b> roles",
               f"➕ បន្ថែមដោយដៃ: <b>{learned}</b>",
               f"🎯 emoji សកម្ម: <b>{len(premium.PE)}</b>", "",
               "💡 កែ ID ក្នុង Emoji_Premium.json → bot reload ដោយស្វ័យប្រវត្តិ")
    return txt, kb([[("🔴 បិទ" if on else "🟢 បើក", "pe:toggle"), ("📋 បញ្ជី", "pe:list")],
                    [("➕ បន្ថែម", "pe:add"), ("🔄 Reload", "pe:reload")],
                    [("🗑 Reset ដែលបន្ថែម", "pe:reset")],
                    [("⬅️ Panel", "a:panel")]])


def listing():
    by_role = read = premium.read_json()
    lines = [f"{' '.join(premium.ROLE_CHARS.get(r, []))} <code>{r}</code>" for r in by_role if premium.ROLE_CHARS.get(r)]
    extra = [f"{k} → <code>{v}</code>" for k, v in premium.PE.items()
             if not any(premium.norm(c) == k for r in read for c in premium.ROLE_CHARS.get(r, []))]
    txt = "\n".join(lines) or "(គ្មាន)"
    if extra:
        txt += "\n\n➕ <b>បន្ថែមដោយដៃ</b>\n" + "\n".join(extra)
    return card("📋 បញ្ជី Premium emoji", txt[:3500])


@router.callback_query(F.data.startswith("pe:"), F.from_user.id.in_(ADMINS))
async def pe_cb(cq: CallbackQuery, state: FSMContext):
    act = cq.data[3:]
    await state.clear()
    back = kb([[("⬅️ Premium emoji", "pe:menu")]])
    if act == "toggle":
        premium.pe_toggle()
    elif act == "reload":
        premium.pe_load()
    elif act == "reset":
        run("DELETE FROM settings WHERE k LIKE 'pe:%'")
        premium.pe_load()
    elif act == "list":
        return await show(cq, listing(), back)
    elif act == "add":
        await state.set_state(Adm.emoji)
        return await show(cq, ADD_HELP, back)
    t, k = menu()
    await show(cq, t, k)


@router.message(Command("emoji"), F.from_user.id.in_(ADMINS))
async def emoji_cmd(m: Message, state: FSMContext, command: CommandObject):
    await reset(m, state)
    a = (command.args or "").split()
    if a[:1] == ["list"]:
        return await m.answer(listing())
    if a[:1] == ["clear"]:
        if len(a) > 1 and a[1] != "all":
            run("DELETE FROM settings WHERE k=?", ("pe:" + premium.norm(a[1]),))
        else:
            run("DELETE FROM settings WHERE k LIKE 'pe:%'")
        premium.pe_load()
        return await m.answer("✅ រួចរាល់")
    if len(a) == 2 and a[1].isdigit():
        if a[0] in premium.ROLE_CHARS:
            ok = premium.set_role(a[0], a[1])
            return await m.answer(f"✅ {a[0]} → <code>{a[1]}</code>" if ok else "❌ មិនអាចរក្សាទុក")
        premium.pe_save([(a[0], a[1])])
        return await m.answer(f"✅ {a[0]} → <code>{a[1]}</code>")
    t, k = menu()
    await m.answer(t, reply_markup=k)


@router.message(Adm.emoji, F.from_user.id.in_(ADMINS))
async def emoji_recv(m: Message, state: FSMContext):
    src = m.text or m.caption or ""
    ents = [e for e in (m.entities or m.caption_entities or []) if e.type == "custom_emoji"]
    if not ents:
        return await m.answer("❌ មិនមាន premium emoji ក្នុងសារ — សូមផ្ញើ premium emoji (/cancel បោះបង់)")
    pairs = [(e.extract_from(src), e.custom_emoji_id) for e in ents]
    premium.pe_save(pairs)
    await state.clear()
    await m.answer(card("✅ រក្សាទុករួចរាល់", f"{len(pairs)} premium emoji", " ".join(c for c, _ in pairs)),
                   reply_markup=kb([[("⬅️ Premium emoji", "pe:menu")]]))
