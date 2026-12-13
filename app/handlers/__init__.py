"""Collects all routers. ORDER MATTERS: support (catch-all) must be last."""
from aiogram import Router

from . import admin, deposit, emoji, shop, support, user

router = Router()
router.include_routers(user.router, shop.router, deposit.router, admin.router, emoji.router, support.router)
