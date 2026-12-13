# Care Shop — Telegram Shop Bot (aiogram 3 + SQLite + Mini App)

Open `app/webapp/preview.html` in a browser to see how the bot looks (no setup needed).

## Structure
```
care_bot/
├─ bot.py                 run the bot  (python bot.py)
├─ .env                   your token + admin IDs (copy from .env.example)
├─ Emoji_Premium.json     premium emoji IDs (edit -> auto reload)
├─ shop.db                database (created automatically)
├─ requirements.txt, README.md, .env.example, .gitignore
└─ app/                   ALL code is here
    ├─ main.py  config.py  db.py  states.py  ui.py  premium.py  check.py
    ├─ handlers/          user, shop, deposit, admin, emoji, support
    └─ webapp/            Mini App (server.py, index.html, preview.html)
```

## Setup and run
1. Install Python 3.9 or newer.
2. Create a bot with @BotFather and copy its token.
3. Copy `.env.example` to `.env`, then fill in `BOT_TOKEN` and `ADMIN_IDS` (your Telegram ID).
4. Install dependencies: `python -m pip install -r requirements.txt`
5. Run the bot: `python bot.py` (bot + Mini App server on PORT, default 8080).

On Windows, run these commands in Command Prompt or PowerShell from the project folder. On Linux/macOS/VPS, run them in a terminal. Keep the terminal open while the bot runs.

## SHOP APP (Mini App) + blue "Shop" button
Telegram needs a public HTTPS URL pointing at port 8080.
- Quick test: `cloudflared tunnel --url http://localhost:8080` -> put the https URL in WEBAPP_URL, restart.
- VPS: nginx/Caddy + domain + HTTPS in front of port 8080, WEBAPP_URL=https://your-domain
Then send /start again.

## Admin Panel
Categories (products, close/open all, pictures, rename, icon, banner, note, move, delete), products
(price, stock, picture, show/hide, delete), deposits approval, balance, broadcast, texts, open/close shop, stats.
Support chat: each user message reaches admins with green Reply / red End chat.

## ✨ Telegram Premium emoji
Admin sends `/emoji`, then one message containing premium emoji (they replace the normal ones).
Every matching normal emoji in the bot is then swapped automatically (text, captions, buttons).
Also: `/emoji list`, `/emoji clear 🛒`, `/emoji clear all`, `/emoji 🛒 <custom_emoji_id>`.
Notes: button icons need the bot owner to have Telegram Premium; premium emoji inside message text
need the bot to own a Fragment username. Otherwise users just see the normal emoji (safe fallback).

## Troubleshooting
- `❌ Set BOT_TOKEN in .env` → create `.env` (copy `.env.example`) and put the token from @BotFather.
- Port busy → change `PORT` in `.env` (the bot still runs, only the Mini App is skipped).
- Errors are logged in the console; users just see "❌ មានបញ្ហា" and the bot keeps running.

## ✨ Premium emoji (easy setup)
- IDs live in `Emoji_Premium.json` (role -> custom emoji id). Edit the file and the bot reloads it by itself - no restart.
- Admin: `⚙️ Admin Panel` -> `✨ Premium emoji` (or `/emoji`): ON/OFF, list, add, reload, reset.
- Add by sending a premium emoji, or `/emoji 🛒 <id>`, or by role: `/emoji user_games <id>`.
- If Telegram rejects a premium emoji, the bot resends the same message with normal emoji (never fails).
- Note: premium emoji in the persistent reply keyboard depends on your aiogram/Bot API version; inline buttons and message text always work.
