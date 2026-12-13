import sqlite3
from contextlib import contextmanager
from datetime import datetime
import config

FIELDS = ["temperature", "humidity", "moisture", "ph", "n", "p", "k", "rainfall", "light"]

def now(): return datetime.now().isoformat(timespec="seconds")

@contextmanager
def conn():
    c = sqlite3.connect(config.DB_PATH, timeout=10)
    c.row_factory = sqlite3.Row
    try:
        yield c
        c.commit()
    finally:
        c.close()

def init_db():
    with conn() as c:
        c.execute("""CREATE TABLE IF NOT EXISTS readings(
            id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT NOT NULL,
            temperature REAL, humidity REAL, moisture REAL, ph REAL,
            n REAL, p REAL, k REAL, rainfall REAL, light REAL,
            source TEXT NOT NULL DEFAULT 'simulated', crop TEXT, score REAL)""")
        c.execute("CREATE TABLE IF NOT EXISTS alert_log(id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT, level TEXT, title TEXT, message TEXT)")
        c.execute("CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY, value TEXT)")

def save_reading(r, source="simulated", crop=None, score=None, ts=None):
    """Store a reading together with the crop the model recommended for it."""
    row = {"ts": ts or now(), **{f: r[f] for f in FIELDS}, "source": source, "crop": crop, "score": score}
    with conn() as c:
        c.execute(f"INSERT INTO readings({','.join(row)}) VALUES({','.join('?' * len(row))})", list(row.values()))
    return row

def latest(source=None):
    with conn() as c:
        row = c.execute("SELECT * FROM readings WHERE ? IS NULL OR source=? ORDER BY id DESC LIMIT 1", (source, source)).fetchone()
    return dict(row) if row else None

def history(limit=50, source=None):
    with conn() as c:
        rows = c.execute("SELECT * FROM readings WHERE ? IS NULL OR source=? ORDER BY id DESC LIMIT ?", (source, source, limit)).fetchall()
    return [dict(r) for r in reversed(rows)]

def log_alert(a):
    with conn() as c:
        c.execute("INSERT INTO alert_log(ts,level,title,message) VALUES(?,?,?,?)", (now(), a["level"], a["title"], a["message"]))

def alert_history(limit=30):
    with conn() as c:
        return [dict(r) for r in c.execute("SELECT * FROM alert_log ORDER BY id DESC LIMIT ?", (limit,))]

def get_setting(key, default=""):
    with conn() as c:
        row = c.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
    return row["value"] if row else default

def set_setting(key, value):
    with conn() as c:
        c.execute("INSERT INTO settings VALUES(?,?) ON CONFLICT(key) DO UPDATE SET value=excluded.value", (key, value))
