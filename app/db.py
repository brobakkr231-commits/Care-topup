"""SQLite layer (every connection is closed, WAL mode, atomic purchase)."""
import sqlite3
from contextlib import closing

from config import DB


def _conn():
    c = sqlite3.connect(DB, timeout=15)
    c.row_factory = sqlite3.Row
    c.execute("PRAGMA busy_timeout=15000")
    return c


def db(sql, args=(), one=False):
    with closing(_conn()) as c:
        rows = c.execute(sql, args).fetchall()
    return (rows[0] if rows else None) if one else rows


def run(sql, args=()):
    with closing(_conn()) as c, c:
        return c.execute(sql, args).lastrowid


def init_db():
    with closing(_conn()) as c, c:
        c.execute("PRAGMA journal_mode=WAL")
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, name TEXT, balance REAL DEFAULT 0);
        CREATE TABLE IF NOT EXISTS categories(id INTEGER PRIMARY KEY, name TEXT, icon TEXT DEFAULT '📁',
            banner TEXT, note TEXT, pos INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS products(id INTEGER PRIMARY KEY, cat_id INTEGER, name TEXT, price REAL, descr TEXT DEFAULT '');
        CREATE TABLE IF NOT EXISTS stock(id INTEGER PRIMARY KEY, product_id INTEGER, content TEXT, sold INTEGER DEFAULT 0);
        CREATE TABLE IF NOT EXISTS orders(id INTEGER PRIMARY KEY, user_id INTEGER, product TEXT, price REAL, content TEXT,
            created TEXT DEFAULT CURRENT_TIMESTAMP);
        CREATE TABLE IF NOT EXISTS deposits(id INTEGER PRIMARY KEY, user_id INTEGER, amount REAL, status TEXT DEFAULT 'pending');
        CREATE TABLE IF NOT EXISTS settings(k TEXT PRIMARY KEY, v TEXT);
        """)
        for sql in ("ALTER TABLE categories ADD COLUMN pic_mode TEXT DEFAULT 'same'",
                    "ALTER TABLE products ADD COLUMN active INTEGER DEFAULT 1",
                    "ALTER TABLE products ADD COLUMN banner TEXT"):
            try:
                c.execute(sql)
            except sqlite3.OperationalError:
                pass


def get(k, d=""):
    x = db("SELECT v FROM settings WHERE k=?", (k,), one=True)
    return x["v"] if x else d


def put(k, v):
    run("INSERT INTO settings(k,v) VALUES(?,?) ON CONFLICT(k) DO UPDATE SET v=excluded.v", (k, v))


def touch(u):
    run("INSERT OR IGNORE INTO users(id,name) VALUES(?,?)", (u.id, u.full_name))
    run("UPDATE users SET name=? WHERE id=?", (u.full_name, u.id))


def stock_n(pid):
    return db("SELECT COUNT(*) c FROM stock WHERE product_id=? AND sold=0", (pid,))[0]["c"]


def buy(uid, pid):
    """Atomic purchase -> ('ok', content) | ('nostock'|'nomoney', None)."""
    with closing(_conn()) as c:
        c.isolation_level = None
        c.execute("BEGIN IMMEDIATE")
        try:
            # Check shop status inside the same transaction as the purchase.
            # This prevents a stale product button / Mini App request buying
            # after an admin has closed the shop.
            shop = c.execute("SELECT v FROM settings WHERE k='shop_open'").fetchone()
            if shop and shop["v"] != "1":
                c.execute("ROLLBACK")
                return "closed", None
            p = c.execute("SELECT * FROM products WHERE id=?", (pid,)).fetchone()
            u = c.execute("SELECT balance FROM users WHERE id=?", (uid,)).fetchone()
            s = c.execute("SELECT * FROM stock WHERE product_id=? AND sold=0 ORDER BY id LIMIT 1", (pid,)).fetchone()
            if not p or not p["active"] or not s:
                c.execute("ROLLBACK")
                return "nostock", None
            if not u or round(u["balance"], 2) < round(p["price"], 2):
                c.execute("ROLLBACK")
                return "nomoney", None
            c.execute("UPDATE stock SET sold=1 WHERE id=?", (s["id"],))
            c.execute("UPDATE users SET balance=ROUND(balance-?,2) WHERE id=?", (p["price"], uid))
            c.execute("INSERT INTO orders(user_id,product,price,content) VALUES(?,?,?,?)",
                      (uid, p["name"], p["price"], s["content"]))
            c.execute("COMMIT")
            return "ok", s["content"]
        except Exception:
            c.execute("ROLLBACK")
            raise


def add_balance(uid, amount):
    """Add (or subtract) balance. Returns False if the user does not exist."""
    with closing(_conn()) as c, c:
        cur = c.execute("UPDATE users SET balance=ROUND(balance+?,2) WHERE id=?", (amount, uid))
        return cur.rowcount > 0


def deposit_set(did, status):
    """Atomically move a PENDING deposit to 'ok'/'no' (credits balance on 'ok').
    Returns the deposit row, or None if it was already processed / does not exist."""
    with closing(_conn()) as c:
        c.isolation_level = None
        c.execute("BEGIN IMMEDIATE")
        try:
            d = c.execute("SELECT * FROM deposits WHERE id=? AND status='pending'", (did,)).fetchone()
            if not d:
                c.execute("ROLLBACK")
                return None
            c.execute("UPDATE deposits SET status=? WHERE id=?", (status, did))
            if status == "ok":
                c.execute("INSERT OR IGNORE INTO users(id,name) VALUES(?,?)", (d["user_id"], ""))
                c.execute("UPDATE users SET balance=ROUND(balance+?,2) WHERE id=?", (d["amount"], d["user_id"]))
            c.execute("COMMIT")
            return d
        except Exception:
            c.execute("ROLLBACK")
            raise


def move(cid, d):
    ids = [x["id"] for x in db("SELECT id FROM categories ORDER BY pos,id")]
    if cid not in ids:
        return
    i = ids.index(cid)
    j = i + d
    if 0 <= j < len(ids):
        ids[i], ids[j] = ids[j], ids[i]
        for n, x in enumerate(ids):
            run("UPDATE categories SET pos=? WHERE id=?", (n, x))
