"""Pre-flight check:  python check.py   (start scripts run it automatically)."""
import importlib
import sys
from pathlib import Path

ok = True


def say(good, msg):
    global ok
    ok = ok and good
    print(("✅ " if good else "❌ ") + msg)


say(sys.version_info >= (3, 9), f"Python {sys.version.split()[0]} (need 3.9+)")

for mod, pkg in (("aiogram", "aiogram"), ("aiohttp", "aiohttp"), ("dotenv", "python-dotenv")):
    try:
        m = importlib.import_module(mod)
        say(True, f"{pkg} {getattr(m, '__version__', '')}".strip())
    except ImportError:
        say(False, f"{pkg} missing -> pip install -r requirements.txt")

if not ok:
    sys.exit(1)

from config import ADMINS, ROOT, TOKEN, WEBAPP  # noqa: E402

say((ROOT / ".env").exists(), ".env file found" if (ROOT / ".env").exists() else ".env missing -> copy .env.example to .env")
say(":" in TOKEN and "your-token" not in TOKEN, "BOT_TOKEN set" if TOKEN else "BOT_TOKEN empty -> edit .env")
say(bool(ADMINS), f"ADMIN_IDS = {sorted(ADMINS)}" if ADMINS else "ADMIN_IDS empty -> put your Telegram ID in .env")
print(("✅ WEBAPP_URL = " + WEBAPP) if WEBAPP else "ℹ️  WEBAPP_URL empty (SHOP APP button disabled - optional)")

bot_py = ROOT / "bot.py"
say(not bot_py.exists() or bot_py.stat().st_size < 2000,
    "bot.py is the small launcher" if not bot_py.exists() or bot_py.stat().st_size < 2000
    else "OLD bot.py detected (big file) -> replace it with the new bot.py from this package")

try:
    import handlers, premium, webapp.server  # noqa: F401
    from db import init_db
    init_db()
    say(True, "all modules import + database OK")
except Exception as e:
    say(False, f"import/database error: {e!r}")

print("\n🚀 READY - run: python bot.py" if ok else "\n⚠️  Fix the ❌ items above, then run check.py again")
sys.exit(0 if ok else 1)
