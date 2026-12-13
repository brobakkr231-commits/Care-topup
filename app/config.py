"""Settings + button labels."""
import os
import re
from pathlib import Path

BASE = Path(__file__).resolve().parent   # app/  (code)
ROOT = BASE.parent                        # project folder (.env, shop.db, Emoji_Premium.json)

try:
    from dotenv import load_dotenv
    load_dotenv(ROOT / ".env")
except ImportError:
    pass


def _env(k, d=""):
    return os.getenv(k, d).strip().strip("'\"").strip()


TOKEN = _env("BOT_TOKEN")
# accepts "1,2" / "1 2" / "1;2" and ignores junk
ADMINS = {int(x) for x in re.findall(r"-?\d+", _env("ADMIN_IDS"))}
WEBAPP = _env("WEBAPP_URL")
SHOP = _env("SHOP_NAME") or "Care Shop"  # shop name shown everywhere
DB = str(ROOT / (_env("DB_PATH") or "shop.db"))  # relative paths are inside the project folder (absolute paths still work)
try:
    PORT = int(_env("PORT", "8080"))
except ValueError:
    PORT = 8080
INDEX = BASE / "webapp" / "index.html"

# main menu buttons
B_ACC, B_PROD, B_SUP = "🧑‍🚀 គណនី", "🛒 ផលិតផល", "✈️ Support"
B_DEP, B_ORD, B_HELP = "💲 បញ្ចូលទឹកប្រាក់", "🏪 ការបញ្ជាទិញ", "📖 របៀបប្រើប្រាស់"
B_APP, B_ADM = "🛍 SHOP APP", "⚙️ Admin Panel"
