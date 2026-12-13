"""Keeps the field data moving: reads the connected Google Sheet, or simulates a field from real dataset rows."""
import math, random, threading
from datetime import datetime, timedelta
import pandas as pd
import config
from database import db
from services import analysis, sheets, weather
from models import crop_model

LIMITS = {"temperature": (0, 55), "humidity": (5, 100), "moisture": (0, 100), "ph": (3, 10),
          "n": (0, 300), "p": (0, 200), "k": (0, 300), "rainfall": (0, 500), "light": (0, 100)}
NOISE = {"temperature": .5, "humidity": 1.2, "ph": .05, "n": 1.5, "p": 1.2, "k": 1.2, "rainfall": 2.0}
DRIFT = .22                # share of the gap to the target closed on each tick
HOLD = (14, 22)            # ticks spent on one field condition before moving to the next

_lock = threading.RLock()
_sim = {"target": None, "left": 0, "label": None}
_status = {"error": None, "checked": None}
_active_alerts = set()

def validate(r, strict=False):
    """Reject missing/NaN values. Simulated values are clamped to plausible limits; sheet values (strict) are refused instead."""
    out = {}
    for f, (lo, hi) in LIMITS.items():
        v = r.get(f)
        if v is None or not math.isfinite(float(v)): raise ValueError(f"missing or invalid value for '{f}'")
        v = float(v)
        if strict and not lo <= v <= hi: raise ValueError(f"{f} = {v:g} is outside the possible range {lo}-{hi}")
        out[f] = round(min(hi, max(lo, v)), 2 if f == "ph" else 1)
    return out

# ---------- simulation ----------
_rows = None
def dataset():
    global _rows
    if _rows is None:
        _rows = pd.read_csv(config.DATASET_DIR / "crop_recommendation.csv").rename(columns=str.lower)
    return _rows

def _new_target():
    df = dataset(); row = df[df["label"] != _sim["label"]].sample(1).iloc[0]
    _sim.update(target={f: float(row[f]) for f in NOISE}, label=row["label"], left=random.randint(*HOLD))

def seed_reading():
    return validate({**dataset().sample(1).iloc[0].to_dict(), "moisture": random.uniform(45, 70), "light": random.uniform(45, 85)})

def simulate(prev):
    """Next reading: drift toward a real dataset row, so N, P, K, climate and pH stay a realistic combination."""
    if _sim["left"] <= 0: _new_target()
    _sim["left"] -= 1
    r = {f: prev[f] + (_sim["target"][f] - prev[f]) * DRIFT + random.gauss(0, sd) for f, sd in NOISE.items()}
    r["light"] = prev["light"] + (65 - prev["light"]) * .1 + random.gauss(0, 6)
    # soil dries faster in heat and dry air; now and then a shower wets it again
    drying = .25 + max(0, r["temperature"] - 20) * .025 + (100 - r["humidity"]) * .004
    shower = random.uniform(8, 25) if random.random() < (.12 if prev["moisture"] < 35 else .03 if prev["moisture"] < 60 else 0) else 0   # no shower on wet soil, or it would drift to 100%
    r["moisture"] = prev["moisture"] - drying + shower + random.gauss(0, .4)
    return validate(r)

# ---------- source ----------
def sheet_config():
    """(sheet_id, gid) or None. The website's choice wins over .env; 'off' means the user disconnected it."""
    saved = db.get_setting("sheet")
    if saved == "off": return None
    if saved: return tuple(saved.split("|"))
    return (config.GOOGLE_SHEET_ID, "0") if config.GOOGLE_SHEET_ID else None

def source_info():
    cfg = sheet_config()
    return {"mode": "google_sheets" if cfg else "simulated", "sheet_id": cfg[0] if cfg else None, "interval": config.SIM_INTERVAL, **_status}

def connect_sheet(link):
    """Only switches over once the sheet has really been read."""
    sid, gid = sheets.parse_link(link)
    try: r = validate(sheets.read(sid, gid), strict=True)
    except ValueError as e: raise sheets.SheetError(f"{str(e).capitalize()}.")
    with _lock:
        db.set_setting("sheet", f"{sid}|{gid}"); _status.update(error=None, checked=db.now())
        return _store(r, "google_sheets")

def disconnect_sheet():
    with _lock:
        db.set_setting("sheet", "off"); _status.update(error=None, checked=None)
        return step()

# ---------- ticks ----------
def _store(r, source, ts=None):
    best = crop_model.recommend(r)["best"]
    row = db.save_reading(r, source, best["crop"], best["score"], ts)
    if ts is None:   # log each alert once, when it starts
        now_on = {a["title"]: a for a in analysis.alerts(r, weather.get_weather(), best["crop"]) if a["level"] in ("critical", "warning")}
        for title in now_on.keys() - _active_alerts: db.log_alert(now_on[title])
        _active_alerts.clear(); _active_alerts.update(now_on)
    return row

def step():
    """One tick. Sheet mode stores a row only when the sheet changed, and never fills a gap with simulated values."""
    with _lock:
        cfg = sheet_config()
        if not cfg:
            return _store(simulate(db.latest("simulated") or seed_reading()), "simulated")
        prev = db.latest("google_sheets")
        try: r = validate(sheets.read(*cfg), strict=True)
        except (sheets.SheetError, ValueError) as e:
            _status.update(error=str(e), checked=db.now()); return prev
        _status.update(error=None, checked=db.now())
        if prev and all(prev[f] == r[f] for f in db.FIELDS): return prev
        return _store(r, "google_sheets")

def irrigate(mm):
    """Simulation only: apply water to the simulated field (about 1 mm -> 0.67 % moisture, as the irrigation model assumes)."""
    with _lock:
        r = db.latest("simulated")
        return _store(validate({**r, "moisture": r["moisture"] + mm / 1.5}), "simulated")

def current():
    """Latest reading of the active source (or the last one known while a newly configured sheet can't be read)."""
    return db.latest(source_info()["mode"]) or db.latest()

def ensure_data():
    db.init_db()
    if not db.latest():
        r, n = seed_reading(), 30
        for i in range(n, 0, -1):
            r = simulate(r); _store(r, "simulated", (datetime.now() - timedelta(seconds=i * config.SIM_INTERVAL)).isoformat(timespec="seconds"))
    step()
