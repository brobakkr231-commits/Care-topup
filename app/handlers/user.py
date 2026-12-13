"""Main menu: /start, account, orders, help, support entry."""
from aiogram import Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import Message

from config import SHOP, B_ACC, B_APP, B_HELP, B_ORD, B_PROD, B_SUP
from db import db, get
from states import SUPPORT
from ui import T, card, cats_kb, esc, main_kb, reset, usd

router = Router()


@router.message(CommandStart())
async def start(m: Message, state: FSMContext):
    await reset(m, state)
    await m.answer(get("welcome", card(f"🛍 សូមស្វាគមន៍មកកាន់ {esc(SHOP)}!", "ហាងលក់គណនី និងផលិតផលឌីជីថល", "⚡ ទទួលបានភ្លាមៗ · 🔒 សុវត្ថិភាព", "", "ចុចប៊ូតុងខាងក្រោមដើម្បីចាប់ផ្តើម 👇")), reply_markup=main_kb(m.from_user.id))


@router.message(Command("cancel"))
async def cancel(m: Message, state: FSMContext):
    await reset(m, state)
    await m.answer("បានបោះបង់", reply_markup=main_kb(m.from_user.id))


@router.message(T(B_ACC))
async def acc(m: Message, state: FSMContext):
    await reset(m, state)
    u = db("SELECT * FROM users WHERE id=?", (m.from_user.id,), one=True)
    n = db("SELECT COUNT(*) c FROM orders WHERE user_id=?", (m.from_user.id,))[0]["c"]
    await m.answer(card("👤 គណនីរបស់ខ្ញុំ", f"🆔 ID: <code>{u['id']}</code>", f"📛 ឈ្មោះ: {esc(u['name'])}",
                        f"💰 សមតុល្យ: <b>{usd(u['balance'])}</b>", f"🛍 ការបញ្ជាទិញ: <b>{n}</b>"))


@router.message(T(B_PROD))
async def prod(m: Message, state: FSMContext):
    await reset(m, state)
    if get("shop_open", "1") != "1":
        return await m.answer("🔒 ហាងបិទបណ្តោះអាសន្ន")
    await m.answer(card("🛒 ផលិតផល", "ជ្រើសរើសប្រភេទខាងក្រោម 👇"), reply_markup=cats_kb())


@router.message(T(B_ORD))
async def orders(m: Message, state: FSMContext):
    await reset(m, state)
    rows = db("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 10", (m.from_user.id,))
    if not rows:
        return await m.answer("មិនទាន់មានការបញ្ជាទិញ")
    chunks, cur = [], card("🏪 ការបញ្ជាទិញចុងក្រោយ", "")
    for o in rows:
        part = (f"\n📦 <b>#{o['id']} · {esc(o['product'])}</b>\n💵 {usd(o['price'])} · 🕒 {esc((o['created'] or '')[:16])}"
                f"\n<code>{esc(o['content'])}</code>\n")
        if len(cur) + len(part) > 3800:  # Telegram limit is 4096 chars
            chunks.append(cur)
            cur = ""
        cur += part
    chunks.append(cur)
    for c in chunks:
        await m.answer(c)


@router.message(T(B_HELP))
async def help_(m: Message, state: FSMContext):
    await reset(m, state)
    await m.answer(get("help_text", card("📖 របៀបប្រើប្រាស់", "1️⃣ 💲 បញ្ចូលទឹកប្រាក់", "2️⃣ 🛒 ជ្រើសរើសផលិតផល", "3️⃣ ចុចទិញ → ទទួលភ្លាមៗ ⚡")))


@router.message(T(B_APP))
async def app(m: Message, state: FSMContext):
    await reset(m, state)
    await m.answer("SHOP APP មិនទាន់កំណត់ (ដាក់ WEBAPP_URL ក្នុង .env)")


@router.message(T(B_SUP))
async def sup(m: Message, state: FSMContext):
    await reset(m, state)
    SUPPORT.add(m.from_user.id)
    await m.answer(card("✈️ Support", "សរសេរសាររបស់អ្នកនៅទីនេះ", "Admin នឹងឆ្លើយតបឆាប់ៗ 💬", "", "ចុចម៉ឺនុយណាមួយដើម្បីបញ្ចប់។"))
