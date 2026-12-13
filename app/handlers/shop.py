"""Shop browsing + purchase (inline callbacks)."""
from aiogram import F, Router
from aiogram.types import CallbackQuery

from db import buy, db, get, stock_n, touch
from ui import ack, card, cats_kb, esc, kb, show, usd

router = Router()


@router.callback_query(F.data == "noop")
async def noop(cq: CallbackQuery):
    await ack(cq)


@router.callback_query(F.data == "cats")
async def cats(cq: CallbackQuery):
    await show(cq, card("🛒 ផលិតផល", "ជ្រើសរើសប្រភេទខាងក្រោម 👇"), cats_kb())


@router.callback_query(F.data.startswith("c:"))
async def cat(cq: CallbackQuery):
    c = db("SELECT * FROM categories WHERE id=?", (int(cq.data[2:]),), one=True)
    if not c:
        return await ack(cq, "រកមិនឃើញ")
    ps = db("SELECT * FROM products WHERE cat_id=? AND active=1 ORDER BY id", (c["id"],))
    rows = [[(f"{'' if stock_n(p['id']) else '❌ '}{p['name']} · {usd(p['price'])}", f"p:{p['id']}")] for p in ps] + [[("⬅️ ត្រឡប់", "cats")]]
    body = [f"📌 {esc(c['note'])}"] if c["note"] else []
    txt = card(f"{esc(c['icon'])} {esc(c['name'])}", *(body or ["ជ្រើសរើសផលិតផល 👇"]))
    if not ps:
        txt += "\n\n(មិនទាន់មានផលិតផល)"
    await show(cq, txt, kb(rows), c["banner"])


@router.callback_query(F.data.startswith("p:"))
async def product(cq: CallbackQuery):
    p = db("SELECT * FROM products WHERE id=?", (int(cq.data[2:]),), one=True)
    if not p:
        return await ack(cq, "រកមិនឃើញ")
    c = db("SELECT * FROM categories WHERE id=?", (p["cat_id"],), one=True)
    if not c:
        return await ack(cq, "រកមិនឃើញ")
    n = stock_n(p["id"])
    txt = card(f"📦 {esc(p['name'])}", f"💵 តម្លៃ: <b>{usd(p['price'])}</b>",
               f"📊 ស្តុក: <b>{n}</b>" if n else "📊 ស្តុក: ❌ អស់ស្តុក")
    if p["descr"]:
        txt += f"\n\n{esc(p['descr'])}"
    if c["note"]:
        txt += f"\n\n📌 {esc(c['note'])}"
    rows = ([[("🛒 ទិញ", f"buy:{p['id']}", "success")]] if n else []) + [[("⬅️ ត្រឡប់", f"c:{p['cat_id']}")]]
    photo = c["banner"] if c["pic_mode"] != "each" else (p["banner"] or c["banner"])
    await show(cq, txt, kb(rows), photo)


@router.callback_query(F.data.startswith("buy:"))
async def buy_ask(cq: CallbackQuery):
    if get("shop_open", "1") != "1":
        return await ack(cq, "🔒 ហាងបានបិទបណ្តោះអាសន្ន", show_alert=True)
    p = db("SELECT * FROM products WHERE id=? AND active=1", (int(cq.data[4:]),), one=True)
    if not p:
        return await ack(cq, "រកមិនឃើញ")
    u = db("SELECT balance FROM users WHERE id=?", (cq.from_user.id,), one=True)
    await show(cq, card("🧾 បញ្ជាក់ការទិញ", f"📦 {esc(p['name'])}", f"💵 តម្លៃ: <b>{usd(p['price'])}</b>",
                        f"💰 សមតុល្យ: {usd(u['balance'] if u else 0)}"),
               kb([[("✅ បញ្ជាក់", f"buyok:{p['id']}", "success"), ("❌ បោះបង់", f"p:{p['id']}", "danger")]]))


@router.callback_query(F.data.startswith("buyok:"))
async def buy_ok(cq: CallbackQuery):
    if get("shop_open", "1") != "1":
        return await ack(cq, "🔒 ហាងបិទ", show_alert=True)
    touch(cq.from_user)
    st, content = buy(cq.from_user.id, int(cq.data[6:]))
    if st == "closed":
        return await ack(cq, "🔒 ហាងបានបិទបណ្តោះអាសន្ន", show_alert=True)
    if st == "nomoney":
        return await ack(cq, "❌ សមតុល្យមិនគ្រប់គ្រាន់ — សូមបញ្ចូលទឹកប្រាក់", show_alert=True)
    if st == "nostock":
        return await ack(cq, "❌ អស់ស្តុក", show_alert=True)
    await show(cq, card("✅ ទិញជោគជ័យ!", f"<code>{esc(content)}</code>", "", "📥 រក្សាទុកក្នុង 🏪 ការបញ្ជាទិញ"),
               kb([[("🛒 ទិញបន្ត", "cats")]]))
