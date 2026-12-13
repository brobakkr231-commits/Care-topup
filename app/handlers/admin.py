"""Admin panel: categories, products, balance, broadcast, texts, shop open/close, stats."""
import asyncio
import logging
import math

from aiogram import F, Router
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMINS, B_ADM
from db import add_balance, db, get, move, put, run, stock_n
from states import Adm
from ui import T, ack, card, esc, kb, reset, show, usd

router = Router()

ASK = {"catnew": "➕ ផ្ញើឈ្មោះប្រភេទថ្មី", "ren": "✏️ ផ្ញើឈ្មោះថ្មី", "ico": "😀 ផ្ញើ emoji icon",
       "ban": "🖼 ផ្ញើរូប banner (ឬ - ដើម្បីលុប)", "note": "📌 ផ្ញើ Note under ID (ឬ - ដើម្បីលុប)",
       "pban": "🖼 ផ្ញើរូបភាពផលិតផល (ឬ - ដើម្បីលុប)",
       "pnew": "➕ ផ្ញើ៖ <code>ឈ្មោះ | តម្លៃ | ការពិពណ៌នា</code>", "pprice": "💵 ផ្ញើតម្លៃថ្មី",
       "pstock": "📥 ផ្ញើ stock — មួយបន្ទាត់ = មួយ item (account/code)",
       "bal": "💰 ផ្ញើ៖ <code>user_id ចំនួន</code> ឧ. <code>123456 5.5</code> (អាចដាក់ដក)",
       "bc": "📢 ផ្ញើសារដែលចង់ broadcast", "set": "📝 ផ្ញើអត្ថបទថ្មី"}


def panel():
    op = get("shop_open", "1") == "1"
    nu = db("SELECT COUNT(*) c FROM users")[0]["c"]
    nd = db("SELECT COUNT(*) c FROM deposits WHERE status='pending'")[0]["c"]
    txt = card("⚙️ Admin Panel", f"👥 Users: <b>{nu}</b>", f"⏳ Pending deposits: <b>{nd}</b>",
               "🔓 ហាង: <b>បើក</b>" if op else "🔒 ហាង: <b>បិទ</b>")
    return txt, kb([
        [("📂 Categories", "a:cats"), ("💰 Add balance", "a:bal")],
        [("📢 Broadcast", "a:bc"), ("📝 Texts", "a:texts")],
        [("🔓 Shop: OPEN" if op else "🔒 Shop: CLOSED", "a:toggle"), ("📊 Stats", "a:stats")],
        [("✨ Premium emoji", "pe:menu")]])


def cat_menu(cid):
    c = db("SELECT * FROM categories WHERE id=?", (cid,), one=True)
    if not c:
        return "❌ រកមិនឃើញប្រភេទ", kb([[("⬅️ Categories", "a:cats")]]), None
    same = c["pic_mode"] != "each"
    rows = [[(f"{'✅' if p['active'] else '🔒'} {p['name']} · {usd(p['price'])} · [{stock_n(p['id'])}]", f"a:prod:{p['id']}")]
            for p in db("SELECT * FROM products WHERE cat_id=? ORDER BY id", (cid,))]
    rows += [
        [("➕ Add product", f"a:pnew:{cid}")],
        [("🔒 Close all", f"a:closeall:{cid}", "danger"), ("🔓 Open all", f"a:openall:{cid}", "success")],
        [(("✅ " if same else "🖼 ") + "Same picture for all", f"a:pic:same:{cid}"),
         (("🖼 " if same else "✅ ") + "Pictures one by one", f"a:pic:each:{cid}")],
        [("✏️ Rename", f"a:ren:{cid}"), ("😀 Icon", f"a:ico:{cid}"), ("🖼 Banner", f"a:ban:{cid}")],
        [("📌 Note under ID", f"a:note:{cid}")],
        [("⬆️ Move up", f"a:up:{cid}"), ("⬇️ Move down", f"a:down:{cid}")],
        [("🗑 Delete", f"a:del:{cid}", "danger")],
        [("⬅️ Categories", "a:cats")]]
    txt = f"{esc(c['icon'])} <b>{esc(c['name'])}</b>\n🆔 ID: <code>{cid}</code>\n📌 {esc(c['note'] or '-')}"
    return txt, kb(rows), c["banner"]


def prod_menu(pid):
    x = db("SELECT * FROM products WHERE id=?", (pid,), one=True)
    if not x:
        return "❌ រកមិនឃើញផលិតផល", kb([[("⬅️ Categories", "a:cats")]]), None
    txt = (f"📦 <b>{esc(x['name'])}</b>\n💵 {usd(x['price'])}\n📊 Stock: {stock_n(pid)}\n"
           f"{'✅ Visible' if x['active'] else '🔒 Hidden'}")
    return txt, kb([[("💵 Price", f"a:pprice:{pid}"), ("📥 Add stock", f"a:pstock:{pid}")],
                    [("🖼 Picture", f"a:pban:{pid}"), ("🔓 Show / 🔒 Hide", f"a:ptog:{pid}")],
                    [("🗑 Delete", f"a:pdel:{pid}", "danger")], [("⬅️ Back", f"a:cat:{x['cat_id']}")]]), x["banner"]


@router.message(T(B_ADM), F.from_user.id.in_(ADMINS))
async def adm_open(m: Message, state: FSMContext):
    await reset(m, state)
    t, k = panel()
    await m.answer(t, reply_markup=k)


@router.callback_query(F.data.startswith("a:"), F.from_user.id.in_(ADMINS))
async def admin_cb(cq: CallbackQuery, state: FSMContext):
    p = cq.data.split(":")
    if len(p) < 2:
        return await ack(cq)
    act, arg = p[1], (p[2] if len(p) > 2 else None)
    if act == "pic":
        arg = p[3]
    i = int(arg) if arg and arg.lstrip("-").isdigit() else None
    await state.clear()

    if act == "panel":
        t, k = panel()
        await show(cq, t, k)
    elif act == "cats":
        rows = [[(f"{c['icon']} {c['name']}", f"a:cat:{c['id']}")] for c in db("SELECT * FROM categories ORDER BY pos,id")]
        await show(cq, card("📂 Categories", "ជ្រើសរើស ឬបង្កើតថ្មី"), kb(rows + [[("➕ New category", "a:catnew")], [("⬅️ Panel", "a:panel")]]))
    elif act == "cat":
        t, k, banner = cat_menu(i)
        await show(cq, t, k, banner)
    elif act in ("up", "down"):
        move(i, -1 if act == "up" else 1)
        t, k, banner = cat_menu(i)
        await show(cq, t, k, banner)
    elif act == "del":
        await show(cq, "⚠️ លុបប្រភេទនេះ និងផលិតផលទាំងអស់?", kb([[("🗑 លុប", f"a:delok:{i}"), ("❌ ទេ", f"a:cat:{i}")]]))
    elif act == "delok":
        run("DELETE FROM stock WHERE product_id IN (SELECT id FROM products WHERE cat_id=?)", (i,))
        run("DELETE FROM products WHERE cat_id=?", (i,))
        run("DELETE FROM categories WHERE id=?", (i,))
        await show(cq, "✅ បានលុប", kb([[("⬅️ Categories", "a:cats")]]))
    elif act == "prod":
        t, k, banner = prod_menu(i)
        await show(cq, t, k, banner)
    elif act == "ptog":
        run("UPDATE products SET active=1-active WHERE id=?", (i,))
        t, k, banner = prod_menu(i)
        await show(cq, t, k, banner)
    elif act == "pdel":
        x = db("SELECT cat_id FROM products WHERE id=?", (i,), one=True)
        run("DELETE FROM stock WHERE product_id=?", (i,))
        run("DELETE FROM products WHERE id=?", (i,))
        t, k, banner = cat_menu(x["cat_id"]) if x else ("✅ បានលុប", kb([[("⬅️ Categories", "a:cats")]]), None)
        await show(cq, t, k, banner)
    elif act in ("closeall", "openall"):
        run("UPDATE products SET active=? WHERE cat_id=?", (0 if act == "closeall" else 1, i))
        t, k, banner = cat_menu(i)
        await show(cq, t, k, banner)
    elif act == "pic":
        run("UPDATE categories SET pic_mode=? WHERE id=?", (p[2], i))
        t, k, banner = cat_menu(i)
        await show(cq, t, k, banner)
    elif act == "toggle":
        put("shop_open", "0" if get("shop_open", "1") == "1" else "1")
        t, k = panel()
        await show(cq, t, k)
    elif act == "stats":
        u = db("SELECT COUNT(*) c FROM users")[0]["c"]
        o = db("SELECT COUNT(*) c, COALESCE(SUM(price),0) s FROM orders")[0]
        d = db("SELECT COUNT(*) c FROM deposits WHERE status='pending'")[0]["c"]
        await show(cq, card("📊 Stats", f"👥 Users: <b>{u}</b>", f"🛍 Orders: <b>{o['c']}</b>", f"💵 Revenue: <b>{usd(o['s'])}</b>",
                            f"⏳ Pending deposits: <b>{d}</b>"), kb([[("⬅️ Panel", "a:panel")]]))
    elif act == "texts":
        await show(cq, "📝 <b>Texts</b>", kb([[("👋 Welcome", "a:set:welcome")], [("💳 Payment info", "a:set:pay_info")],
                                             [("📖 How to use", "a:set:help_text")], [("⬅️ Panel", "a:panel")]]))
    elif act in ASK:
        await state.set_state(Adm.wait)
        await state.update_data(act=act, id=i if act != "set" else arg)
        await show(cq, ASK[act] + "\n\n/cancel", None)
    await ack(cq)


@router.message(Adm.wait, F.from_user.id.in_(ADMINS))
async def adm_input(m: Message, state: FSMContext):
    d = await state.get_data()
    act, i = d["act"], d.get("id")
    t = (m.text or m.caption or "").strip()
    back, msg = "a:panel", "✅ រួចរាល់"
    try:
        if act == "catnew":
            if not t:
                raise ValueError("name")
            cid = run("INSERT INTO categories(name,pos) VALUES(?,(SELECT COALESCE(MAX(pos),0)+1 FROM categories))", (t,))
            back = f"a:cat:{cid}"
        elif act == "ren":
            run("UPDATE categories SET name=? WHERE id=?", (t, i)); back = f"a:cat:{i}"
        elif act == "ico":
            run("UPDATE categories SET icon=? WHERE id=?", (t, i)); back = f"a:cat:{i}"
        elif act == "ban":
            fid = m.photo[-1].file_id if m.photo else None
            run("UPDATE categories SET banner=? WHERE id=?", (fid, i)); back = f"a:cat:{i}"
        elif act == "note":
            run("UPDATE categories SET note=? WHERE id=?", (None if t == "-" else t, i)); back = f"a:cat:{i}"
        elif act == "pnew":
            name, price, *desc = [s.strip() for s in t.split("|")]
            price = float(price)
            if not name or not math.isfinite(price) or price < 0:
                raise ValueError("product")
            run("INSERT INTO products(cat_id,name,price,descr) VALUES(?,?,?,?)", (i, name, round(price, 2), " ".join(desc)))
            back = f"a:cat:{i}"
        elif act == "pprice":
            price = float(t)
            if not math.isfinite(price) or price < 0:
                raise ValueError("price")
            run("UPDATE products SET price=? WHERE id=?", (round(price, 2), i)); back = f"a:prod:{i}"
        elif act == "pstock":
            lines = [s.strip() for s in t.splitlines() if s.strip()]
            for s in lines:
                run("INSERT INTO stock(product_id,content) VALUES(?,?)", (i, s))
            msg, back = f"✅ បន្ថែម {len(lines)} items", f"a:prod:{i}"
        elif act == "pban":
            fid = m.photo[-1].file_id if m.photo else None
            run("UPDATE products SET banner=? WHERE id=?", (fid, i)); back = f"a:prod:{i}"
        elif act == "bal":
            uid, amt = t.split()
            uid, amt = int(uid), round(float(amt), 2)
            if not math.isfinite(amt):
                raise ValueError("amount")
            if not add_balance(uid, amt):
                return await m.answer("❌ រកមិនឃើញ user ID នេះ (user ត្រូវតែធ្លាប់ /start bot)")
            try:
                await m.bot.send_message(uid, f"💰 សមតុល្យរបស់អ្នកត្រូវបានកែប្រែ {usd(amt)}")
            except Exception:
                pass
        elif act == "set":
            html_t = (m.html_text or "").strip()  # entities -> safe HTML (no parse errors)
            if not html_t:
                raise ValueError("text")
            put(i, html_t)
        elif act == "bc":
            ok = 0
            for u in db("SELECT id FROM users"):
                try:
                    await m.copy_to(u["id"]); ok += 1
                except Exception:
                    pass
                await asyncio.sleep(0.05)
            msg = f"📢 ផ្ញើបាន {ok} នាក់"
    except Exception:
        logging.exception("admin input failed (act=%s)", act)
        return await m.answer("❌ ទម្រង់មិនត្រឹមត្រូវ សូមព្យាយាមម្តងទៀត (/cancel)")
    await state.clear()
    await m.answer(msg, reply_markup=kb([[("⬅️ ត្រឡប់", back)]]))
