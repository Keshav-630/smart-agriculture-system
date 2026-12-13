import os
from pathlib import Path
from dotenv import load_dotenv

BASE = Path(__file__).resolve().parent
ROOT = BASE.parent
load_dotenv(BASE / ".env")

# farm.db replaces the earlier agri.db: "rainfall" now means the 30-day total the crop model needs, so old rows don't mix in.
DB_PATH = os.getenv("DB_PATH", str(BASE / "database" / "farm.db"))
DATASET_DIR = ROOT / "datasets"
MODEL_PATH = BASE / "models" / "crop_model.joblib"
FARM_NAME = os.getenv("FARM_NAME", "Mysuru, Karnataka")
FARM_LAT = float(os.getenv("FARM_LAT", "12.2958"))
FARM_LON = float(os.getenv("FARM_LON", "76.6394"))
SIM_INTERVAL = int(os.getenv("SIM_INTERVAL_SECONDS", "10"))
# Google Sheets: the sheet is normally connected from the website's Data Source page. These are optional extras.
GOOGLE_SHEET_ID = os.getenv("GOOGLE_SHEET_ID", "")
GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")                      # official Sheets API v4
GOOGLE_SHEET_RANGE = os.getenv("GOOGLE_SHEET_RANGE", "A:Z")
GOOGLE_CREDENTIALS_FILE = os.getenv("GOOGLE_CREDENTIALS_FILE", "")    # private sheets (pip install gspread)
