"""Mini App (SHOP APP) web server: serves index.html + JSON API validated by Telegram initData."""
import hashlib, hmac, html, json, logging, time
from urllib.parse import parse_qsl

from aiohttp import web

from config import INDEX, PORT, SHOP, TOKEN
from db import buy, db, get, run, stock_n


def auth(request):
    """Validate Telegram WebApp initData (HMAC) -> Telegram user dict or None."""
    try:
        pairs = dict(parse_qsl(request.headers.get("X-Init-Data", ""), keep_blank_values=True))
        got = pairs.pop("hash")
        check = "\n".join(f"{k}={v}" for k, v in sorted(pairs.items()))
        secret = hmac.new(b"WebAppData", TOKEN.encode(), hashlib.sha256).digest()
        want = hmac.new(secret, check.encode(), hashlib.sha256).hexdigest()
        auth_date = int(pairs["auth_date"])
        now = int(time.time())
        # Reject expired and implausibly future-dated initData.
        if not hmac.compare_digest(want, got) or auth_date > now + 30 or now - auth_date > 86400:
            return None
        user = json.loads(pairs["user"])
        if not isinstance(user, dict) or not isinstance(user.get("id"), int):
            return None
        return user
    except Exception:
        return None


def me(u):
    name = (u.get("first_name", "") + " " + u.get("last_name", "")).strip()
    run("INSERT OR IGNORE INTO users(id,name) VALUES(?,?)", (u["id"], name))
    x = db("SELECT * FROM users WHERE id=?", (u["id"],), one=True)
    return {"id": x["id"], "name": x["name"], "balance": x["balance"]}


@web.middleware
async def errors(request, handler):
    """Any unexpected error -> JSON (the Mini App JS expects JSON), never a crash."""
    try:
        return await handler(request)
    except web.HTTPException:
        raise
    except Exception:
        logging.exception("web error on %s", request.path)
        return web.json_response({"error": "server"}, status=500)


async def w_index(request):
    page = INDEX.read_text(encoding="utf-8").replace("{{SHOP}}", html.escape(SHOP))
    return web.Response(text=page, content_type="text/html", headers={"Cache-Control": "no-cache"})


async def w_health(request):
    return web.json_response({"ok": True})


async def w_catalog(request):
    u = auth(request)
    if not u:
        return web.json_response({"error": "auth"}, status=401)
    cats = []
    for c in db("SELECT * FROM categories ORDER BY pos,id"):
        ps = [{"id": p["id"], "name": p["name"], "price": p["price"], "descr": p["descr"], "stock": stock_n(p["id"])}
              for p in db("SELECT * FROM products WHERE cat_id=? AND active=1 ORDER BY id", (c["id"],))]
        cats.append({"id": c["id"], "name": c["name"], "icon": c["icon"], "note": c["note"], "products": ps})
    return web.json_response({"user": me(u), "open": get("shop_open", "1") == "1", "categories": cats})


async def w_buy(request):
    u = auth(request)
    if not u:
        return web.json_response({"error": "auth"}, status=401)
    if get("shop_open", "1") != "1":
        return web.json_response({"error": "closed"})
    try:
        pid = int((await request.json())["product_id"])
    except Exception:
        return web.json_response({"error": "bad"}, status=400)
    me(u)
    st, content = buy(u["id"], pid)
    if st != "ok":
        return web.json_response({"error": st})
    return web.json_response({"ok": True, "content": content, "user": me(u)})


async def w_orders(request):
    u = auth(request)
    if not u:
        return web.json_response({"error": "auth"}, status=401)
    rows = db("SELECT * FROM orders WHERE user_id=? ORDER BY id DESC LIMIT 30", (u["id"],))
    return web.json_response({"orders": [{"id": o["id"], "product": o["product"], "price": o["price"],
                                          "content": o["content"], "created": o["created"]} for o in rows]})


async def start_web():
    app = web.Application(middlewares=[errors])
    app.add_routes([web.get("/", w_index), web.get("/health", w_health), web.get("/api/catalog", w_catalog),
                    web.post("/api/buy", w_buy), web.get("/api/orders", w_orders)])
    runner = web.AppRunner(app)
    await runner.setup()
    try:
        await web.TCPSite(runner, "0.0.0.0", PORT).start()
    except OSError as e:
        logging.warning("Mini App server NOT started (port %s busy?): %s", PORT, e)
        await runner.cleanup()
        return None
    logging.info("Mini App server on port %s", PORT)
    return runner
