"""Google Sheets as the live data source. Reads the newest complete row of the sheet.

Three ways in, picked automatically:
  service account (GOOGLE_CREDENTIALS_FILE) -> private sheets
  Sheets API v4 key (GOOGLE_API_KEY)        -> sheets shared "Anyone with the link"
  neither                                   -> the same shared sheets through Google's CSV export, no key needed"""
import csv, io, re
import requests
import config
from database import db

class SheetError(Exception):
    """Message is safe to show to the user."""

ALIASES = {"temperature": ["temperature", "temp", "airtemperature"], "humidity": ["humidity", "airhumidity", "relativehumidity"],
           "moisture": ["moisture", "soilmoisture"], "ph": ["ph", "soilph"], "n": ["n", "nitrogen"], "p": ["p", "phosphorus", "phosphorous"],
           "k": ["k", "potassium"], "rainfall": ["rainfall", "rain"], "light": ["light", "lightintensity"]}
_LOOKUP = {a: f for f, names in ALIASES.items() for a in names}

def parse_link(text):
    """Accepts a full sheet link or a bare ID. Only the ID and tab number are kept, so requests can only go to Google."""
    text = (text or "").strip()
    m = re.search(r"/spreadsheets/d/([\w-]{20,})", text) or re.fullmatch(r"([\w-]{20,})", text)
    if not m or "/d/e/" in text: raise SheetError("That isn't a Google Sheets link. Copy it from the sheet's address bar.")
    gid = re.search(r"[#?&]gid=(\d+)", text)
    return m.group(1), gid.group(1) if gid else "0"

def field_of(header):
    """'Soil Moisture (%)' -> 'moisture'"""
    return _LOOKUP.get(re.sub(r"[^a-z]", "", re.sub(r"\(.*?\)", "", str(header).lower())))

def newest_row(table):
    """table = list of rows, header first -> dict of the last row that has every field."""
    if not table: raise SheetError("The sheet is empty.")
    cols = {}
    for i, h in enumerate(table[0]):
        f = field_of(h)
        if f and f not in cols: cols[f] = i
    missing = [f for f in db.FIELDS if f not in cols]
    if missing: raise SheetError(f"The first row of the sheet is missing these columns: {', '.join(missing)}.")
    for row in reversed(table[1:]):   # a half-typed last row is skipped until it is complete
        vals = {f: str(row[i]).strip() if i < len(row) else "" for f, i in cols.items()}
        if all(vals.values()):
            out = {}
            for f, v in vals.items():
                try: out[f] = float(v.rstrip("%"))
                except ValueError: raise SheetError(f"'{v}' in the {f} column is not a number.")
            return out
    raise SheetError("The sheet has no complete row of readings yet.")

def _fetch(sheet_id, gid):
    if config.GOOGLE_CREDENTIALS_FILE:
        try: import gspread
        except ImportError: raise SheetError("Private sheets need one more package: pip install gspread")
        try: return gspread.service_account(filename=config.GOOGLE_CREDENTIALS_FILE).open_by_key(sheet_id).get_worksheet_by_id(int(gid)).get_all_values()
        except Exception as e: raise SheetError(f"The service account could not open the sheet ({type(e).__name__}).")
    denied = "Google refused access. In the sheet choose Share > General access > Anyone with the link."
    try:
        if config.GOOGLE_API_KEY:
            r = requests.get(f"https://sheets.googleapis.com/v4/spreadsheets/{sheet_id}/values/{config.GOOGLE_SHEET_RANGE}",
                             headers={"X-Goog-Api-Key": config.GOOGLE_API_KEY}, timeout=8)
            if r.status_code in (400, 401, 403, 404): raise SheetError(f"{denied} Also check GOOGLE_API_KEY in backend/.env.")
            r.raise_for_status(); return r.json().get("values", [])
        r = requests.get(f"https://docs.google.com/spreadsheets/d/{sheet_id}/export", params={"format": "csv", "gid": gid}, timeout=8)
    except requests.RequestException: raise SheetError("Could not reach Google Sheets. Check the internet connection.")
    if r.status_code == 404: raise SheetError("Google can't find that sheet or tab. Check the link.")
    if r.status_code in (400, 401, 403) or "text/csv" not in r.headers.get("content-type", ""): raise SheetError(denied)
    if not r.ok: raise SheetError(f"Google Sheets returned an error ({r.status_code}). Trying again shortly.")
    return list(csv.reader(io.StringIO(r.content.decode("utf-8-sig"))))

def read(sheet_id, gid="0"):
    return newest_row(_fetch(sheet_id, gid))
