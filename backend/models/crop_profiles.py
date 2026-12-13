"""Crop reference data.

N, P, K, temperature, humidity, pH and rainfall ranges of the 22 modelled crops are NOT typed by hand: the training
script measures them from datasets/crop_recommendation.csv and writes crop_ranges.json.
Fertilizer dose (N:P2O5:K2O kg/ha), duration and moisture targets are approximate teaching values - verify locally."""
import json
from pathlib import Path

FEATURES = ["n", "p", "k", "temperature", "humidity", "ph", "rainfall"]
RANGES_PATH = Path(__file__).with_name("crop_ranges.json")

def _c(icon, dose, days, moisture, group, aliases="", label=None, **ranges):
    return dict(icon=icon, dose=dose, days=days, moisture=moisture, group=group,
                aliases=[a for a in aliases.split(",") if a], label=label, modelled=label is not None, **ranges)

# group drives the calendar and pest guidance; "orchard" durations run from flowering/pruning to harvest.
PROFILES = {
  "Rice":         _c("🍚", (100,50,50),   120, (65,90), "cereal", "paddy,dhan,bhatta", "rice"),
  "Maize":        _c("🌽", (120,60,40),   110, (50,70), "cereal", "corn,makka,jola", "maize"),
  "Chickpea":     _c("🫘", (20,50,25),    100, (35,55), "pulse", "chana,gram,bengal gram,kadale", "chickpea"),
  "Kidney Beans": _c("🫘", (100,60,30),   100, (45,65), "pulse", "rajma,kidney bean,kidneybeans", "kidneybeans"),
  "Pigeon Peas":  _c("🌿", (25,50,25),    170, (40,60), "pulse", "toor,tur,arhar,red gram,pigeon pea,pigeonpeas,togari", "pigeonpeas"),
  "Moth Beans":   _c("🌱", (15,40,20),    75,  (30,50), "pulse", "moth bean,matki,mothbeans", "mothbeans"),
  "Mung Bean":    _c("🫛", (20,40,20),    65,  (40,60), "pulse", "moong,green gram,mung,mungbean", "mungbean"),
  "Black Gram":   _c("⚫", (20,40,20),    80,  (40,60), "pulse", "urad,blackgram,uddu", "blackgram"),
  "Lentil":       _c("🟤", (20,40,20),    115, (35,55), "pulse", "masoor,lentils", "lentil"),
  "Pomegranate":  _c("🔴", (250,100,100), 180, (40,60), "orchard", "anar,dalimbe", "pomegranate"),
  "Banana":       _c("🍌", (200,100,300), 330, (60,80), "fruit", "bananas,kela,bale", "banana"),
  "Mango":        _c("🥭", (73,18,68),    130, (40,60), "orchard", "mangoes,aam,mavu", "mango"),
  "Grapes":       _c("🍇", (300,200,400), 130, (45,65), "orchard", "grape,angoor,drakshi", "grapes"),
  "Watermelon":   _c("🍉", (100,60,60),   90,  (50,70), "fruit", "tarbooz,watermelons", "watermelon"),
  "Muskmelon":    _c("🍈", (100,50,50),   90,  (50,70), "fruit", "melon,kharbuja,muskmelons", "muskmelon"),
  "Apple":        _c("🍎", (175,90,175),  150, (50,70), "orchard", "apples,seb", "apple"),
  "Orange":       _c("🍊", (165,55,85),   270, (45,65), "orchard", "oranges,citrus,kittale", "orange"),
  "Papaya":       _c("🌴", (300,300,400), 300, (50,70), "fruit", "papayas,papita", "papaya"),
  "Coconut":      _c("🥥", (88,56,210),   365, (50,70), "orchard", "coconuts,nariyal,tengu", "coconut"),
  "Cotton":       _c("☁️", (100,50,50),   170, (45,65), "fibre", "kapas,hatti", "cotton"),
  "Jute":         _c("🎍", (60,30,30),    120, (60,80), "fibre", "", "jute"),
  "Coffee":       _c("☕", (140,90,120),  270, (50,70), "orchard", "kaapi", "coffee"),
  # Not in the training dataset: usable for fertilizer, irrigation, calendar and chat, but never ranked by the model.
  "Ragi":      _c("🌾", (50,40,25),   120, (40,60), "cereal", "finger millet,nachni", n=(30,60),  p=(20,45), k=(25,50), temperature=(20,32), humidity=(50,80), ph=(5.0,7.5)),
  "Groundnut": _c("🥜", (25,50,75),   110, (45,65), "pulse", "peanut,peanuts,groundnuts,kadalekai", n=(15,40), p=(30,60), k=(30,60), temperature=(22,34), humidity=(50,80), ph=(5.5,7.0)),
  "Millets":   _c("🌿", (40,20,20),   85,  (35,55), "cereal", "millet,bajra,jowar,sorghum", n=(30,60), p=(15,40), k=(15,40), temperature=(25,36), humidity=(40,70), ph=(6.0,7.8)),
  "Sugarcane": _c("🎋", (250,80,115), 330, (60,80), "cereal", "ganna,kabbu,sugar cane", n=(80,120), p=(30,60), k=(40,80), temperature=(24,36), humidity=(65,90), ph=(6.0,7.8)),
  "Tomato":    _c("🍅", (120,60,60),  100, (55,75), "fruit", "tomatoes,tamatar", n=(60,100), p=(40,70), k=(50,90), temperature=(18,30), humidity=(55,85), ph=(5.8,7.0)),
}
if RANGES_PATH.exists():
    for _name, _ranges in json.loads(RANGES_PATH.read_text()).items():
        PROFILES[_name].update({f: tuple(r) for f, r in _ranges.items()})

MODELLED = [c for c, p in PROFILES.items() if p["modelled"]]
LABELS = {PROFILES[c]["label"]: c for c in MODELLED}   # dataset label -> display name

def fit_score(crop, x):
    """0-1: how well each parameter sits inside the crop's range (1 inside, decays linearly outside)."""
    s = []
    for f in FEATURES:
        if f not in PROFILES[crop]: continue
        lo, hi = PROFILES[crop][f]; w = (hi - lo) or 1
        s.append(max(0.0, 1 - max(lo - x[f], x[f] - hi, 0) / w))
    return sum(s) / len(s)

def status(crop, f, v):
    lo, hi = PROFILES[crop][f]
    return "low" if v < lo else "high" if v > hi else "optimal"
