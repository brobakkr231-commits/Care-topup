"""Entry point:  python main.py"""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.types import BotCommand, ErrorEvent, MenuButtonWebApp, WebAppInfo

from config import ADMINS, SHOP, TOKEN, WEBAPP
from db import init_db
from handlers import router
from premium import PremiumEmoji, pe_load
from webapp.server import start_web


async def on_error(event: ErrorEvent):
    """Never let one bad update crash the bot: log it and tell the user."""
    logging.error("Unhandled error", exc_info=event.exception)
    upd = event.update
    try:
        if upd.callback_query:
            await upd.callback_query.answer("❌ មានបញ្ហា សូមព្យាយាមម្តងទៀត", show_alert=True)
        elif upd.message:
            await upd.message.answer("❌ មានបញ្ហា សូមព្យាយាមម្តងទៀត")
    except Exception:
        pass
    return True


async def main():
    logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
    if not TOKEN:
        raise SystemExit("❌ Set BOT_TOKEN in .env")
    if not ADMINS:
        logging.warning("ADMIN_IDS is empty - nobody can use the admin panel or approve deposits")
    init_db()
    pe_load()
    runner = await start_web()  # None if the port is busy (bot still runs)
    bot = Bot(TOKEN, default=DefaultBotProperties(parse_mode="HTML"))
    bot.session.middleware(PremiumEmoji())
    try:
        me = await bot.get_me()
        logging.info("Bot started: @%s", me.username)
    except Exception as e:
        if runner:
            await runner.cleanup()
        await bot.session.close()
        raise SystemExit(f"❌ BOT_TOKEN invalid or no internet: {e}")
    try:
        await bot.set_my_commands([BotCommand(command="start", description="🏠 ម៉ឺនុយមេ"),
                                   BotCommand(command="cancel", description="❌ បោះបង់")])
    except Exception as e:
        logging.warning("commands not set: %s", e)
    if WEBAPP:
        try:
            await bot.set_chat_menu_button(menu_button=MenuButtonWebApp(text=f"🛍 {SHOP}", web_app=WebAppInfo(url=WEBAPP)))
        except Exception as e:
            logging.warning("menu button not set: %s", e)
    dp = Dispatcher()
    dp.errors.register(on_error)
    dp.include_router(router)
    try:
        await bot.delete_webhook(drop_pending_updates=True)
        await dp.start_polling(bot, allowed_updates=dp.resolve_used_update_types())
    finally:
        if runner:
            await runner.cleanup()
        await bot.session.close()


def run():
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit) as e:
        if isinstance(e, SystemExit) and e.code:
            print(e.code)


if __name__ == "__main__":
    run()
