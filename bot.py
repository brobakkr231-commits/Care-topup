"""Start the bot:  python bot.py   (all code lives in the app/ folder)."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent / "app"))

from main import run  # noqa: E402

if __name__ == "__main__":
    run()
