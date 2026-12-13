"""Telegram Premium (custom) emoji.

Sources (later wins):
  1. Emoji_Premium.json  - role -> custom emoji id (edit the file; bot reloads it automatically)
  2. /emoji (admin)      - emoji the admin added by sending a premium emoji
Every normal emoji that has a premium id is swapped automatically:
  - message text / captions -> <tg-emoji emoji-id="...">
  - button labels           -> icon_custom_emoji_id (leading emoji becomes the button icon)
"""
import json
import logging
import os
import re

from aiogram.client.session.middlewares.base import BaseRequestMiddleware
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardMarkup, ReplyKeyboardMarkup

from config import ROOT
from db import db, get, put

JSON_PATH = ROOT / "Emoji_Premium.json"

# role (key in Emoji_Premium.json) -> the normal emoji(s) this bot shows for it
ROLE_CHARS = {
    "user_account": ["🧑‍🚀", "👤"], "user_games": ["🛒"], "user_support": ["✈️"],
    "user_deposit": ["💲", "💳"], "user_orders": ["🏪"], "user_wallet": ["💰"], "user_welcome": ["🛍"],
    "admin_stats": ["📊"], "admin_deposit": ["⏳"], "admin_shop": ["🔓", "🔒"], "admin_services": ["📂", "📁"],
    "admin_welcome": ["📝"], "admin_broadcast": ["📢"], "admin_user_menu": ["👥"], "admin_premium": ["✨"],
    "admin_api": ["⚙️"], "admin_history": ["🧾", "🕒"], "admin_account": ["🆔"], "admin_sync": ["🔄"],
    "admin_support": ["💬"], "admin_qr": ["📸"], "admin_profit": ["📈"],
    "previous": ["⬅️"], "next": ["➡️"], "games_back": ["↩️"], "amount": ["💵"], "custom_amount": ["✏️"],
    "confirm": ["✅"], "cancel": ["❌"], "package": ["📦"], "page": ["📄"], "game": ["🎮"], "default": ["⭐"],
}

PE: dict = {}
PE_RE = None
PE_ON = True
_mtime = None


def norm(e): return e.replace("\ufe0f", "")


def read_json():
    try:
        d = json.loads(JSON_PATH.read_text(encoding="utf-8"))
        return {str(k): str(v) for k, v in d.items() if str(v).isdigit()} if isinstance(d, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception:
        logging.exception("Emoji_Premium.json is invalid - ignored")
        return {}


def pe_load():
    global PE, PE_RE, PE_ON, _mtime
    try:
        _mtime = JSON_PATH.stat().st_mtime
    except OSError:
        _mtime = None
    PE = {}
    for role, cid in read_json().items():
        for ch in ROLE_CHARS.get(role, []):
            PE[norm(ch)] = cid
    PE.update({x["k"][3:]: x["v"] for x in db("SELECT k,v FROM settings WHERE k LIKE 'pe:%'")})  # admin-added
    PE_ON = get("pe_on", "1") == "1"
    keys = sorted(PE, key=len, reverse=True)
    PE_RE = re.compile("(" + "|".join(re.escape(k) for k in keys) + ")\ufe0f?") if keys else None


def json_changed():
    try:
        return JSON_PATH.stat().st_mtime != _mtime
    except OSError:
        return _mtime is not None


def pe_toggle():
    put("pe_on", "0" if PE_ON else "1")
    pe_load()
    return PE_ON


def pe_save(pairs):
    for ch, i in pairs:
        put("pe:" + norm(ch), i)
    pe_load()


def set_role(role, cid):
    """Write role -> id into Emoji_Premium.json. Returns False for unknown role / bad id."""
    if role not in ROLE_CHARS or not str(cid).isdigit():
        return False
    d = read_json()
    d[role] = str(cid)
    tmp = JSON_PATH.with_suffix(".tmp")
    tmp.write_text(json.dumps(d, indent=2, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, JSON_PATH)
    pe_load()
    return True


def pe_text(t):
    return PE_RE.sub(lambda m: f'<tg-emoji emoji-id="{PE[m.group(1)]}">{m.group(0)}</tg-emoji>', t)


def pe_btn(b):
    if not hasattr(b, "icon_custom_emoji_id") or b.icon_custom_emoji_id:
        return b
    m = PE_RE.match(b.text or "")
    rest = b.text[m.end():].strip() if m else ""
    if not rest:
        return b
    return b.model_copy(update={"text": rest, "icon_custom_emoji_id": PE[m.group(1)]})


def pe_markup(mk):
    if isinstance(mk, InlineKeyboardMarkup):
        return mk.model_copy(update={"inline_keyboard": [[pe_btn(b) for b in row] for row in mk.inline_keyboard]})
    if isinstance(mk, ReplyKeyboardMarkup):
        return mk.model_copy(update={"keyboard": [[pe_btn(b) for b in row] for row in mk.keyboard]})
    return mk


class PremiumEmoji(BaseRequestMiddleware):
    async def __call__(self, make_request, bot, method):
        orig = method
        if json_changed():
            pe_load()  # Emoji_Premium.json edited -> reload live
        if PE_ON and PE_RE:
            try:
                upd = {}
                if hasattr(method, "parse_mode"):
                    pm = method.parse_mode
                    if not (pm is None or (isinstance(pm, str) and pm.upper() != "HTML")):
                        for f in ("text", "caption"):
                            v = getattr(method, f, None)
                            if isinstance(v, str) and "<tg-emoji" not in v:
                                upd[f] = pe_text(v)
                mk = getattr(method, "reply_markup", None)
                if mk is not None:
                    upd["reply_markup"] = pe_markup(mk)
                if upd:
                    method = method.model_copy(update=upd)
            except Exception:
                logging.exception("premium emoji swap failed")
        try:
            return await make_request(bot, method)
        except TelegramBadRequest as e:
            if method is not orig:  # premium emoji rejected -> resend with normal emoji
                logging.warning("premium emoji rejected (%s) - resending plain", e)
                return await make_request(bot, orig)
            raise
