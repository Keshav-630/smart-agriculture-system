import os, tempfile
os.environ["DB_PATH"] = os.path.join(tempfile.mkdtemp(), "t.db")
import pytest
import app as A
from database import db
from services import chatbot_kn, data_processor as dp, sheets, weather
from models import crop_model, fertilizer_model, irrigation_model
from models.crop_profiles import PROFILES, LABELS

ROW = dict(temperature=24, humidity=82, moisture=60, ph=6.5, n=80, p=47, k=40, rainfall=230, light=60)   # typical rice field
HEAD = "Temperature (°C),Humidity,Soil Moisture (%),Soil pH,Nitrogen,P,K,Rainfall,Light Intensity".split(",")
LINK = "https://docs.google.com/spreadsheets/d/" + "a" * 44 + "/edit#gid=7"

@pytest.fixture(scope="module")
def client():
    weather._cache.update(until=1e12, data={**weather._offline(), "live": True})   # no network in tests
    dp.ensure_data(); return A.app.test_client()

def ask(client, q, ctx=None, crop=None): return client.post("/api/chat", json={"message": q, "context": ctx or {}, "crop": crop}).get_json()

# ---------- recommendations ----------
def test_state_shape(client):
    s = client.get("/api/state").get_json()
    assert s["simulated"] and s["crops"]["best"]["score"] >= s["crops"]["alternatives"][0]["score"] and len(s["crops"]["all"]) == 22
    assert len(s["fertilizer"]["nutrients"]) == 3 and 0 <= s["soil"]["overall"] <= 100

def test_model_matches_dataset():
    df = dp.dataset().groupby("label").median(numeric_only=True)
    for label, row in df.iterrows(): assert crop_model.recommend(row.to_dict())["best"]["crop"] == LABELS[label]

def test_irrigation_rain_offsets_need():
    r = {**ROW, "moisture": 40}
    assert irrigation_model.recommend(r, "Maize")["needed"] and not irrigation_model.recommend(r, "Maize", 30)["needed"]

def test_fertilizer_products_supply_the_dose():
    f = fertilizer_model.recommend({**ROW, "n": 10}, "Maize"); n, p, k = f["nutrients"]; q = {x["name"]: x["kg_ha"] for x in f["products"]}
    assert n["status"] == "low" and n["dose_kg_ha"] > n["standard_dose"]
    assert abs(q["DAP"] * .18 + q["Urea"] * .46 - n["dose_kg_ha"]) < 1 and abs(q["DAP"] * .46 - p["dose_kg_ha"]) < 1

# ---------- changing data ----------
def test_simulation_changes_values_and_recommendations(client):
    for _ in range(150): dp.step()
    h = db.history(150)
    for f in db.FIELDS: assert len({x[f] for x in h}) > 20, f
    assert len({x["crop"] for x in h}) >= 3

def test_irrigate_raises_moisture(client):
    dp._store(dp.validate({**ROW, "moisture": 20}), "simulated")
    s = client.post("/api/simulate/irrigate?crop=Maize").get_json(); assert s["reading"]["moisture"] > 50
    assert client.post("/api/simulate/irrigate?crop=Maize").status_code == 400

def test_validation():
    with pytest.raises(ValueError): dp.validate({"temperature": 20})
    with pytest.raises(ValueError): dp.validate({**ROW, "light": 45000}, strict=True)
    assert dp.validate({**ROW, "moisture": 250})["moisture"] == 100

# ---------- Google Sheets ----------
def test_sheet_parsing():
    full = ["24", "82", "60", "6.5", "80", "47", "40", "230", "60"]
    assert sheets.newest_row([HEAD, ["1"] * 9, full, ["25", "", ""]]) == ROW       # the half-typed last row is ignored
    with pytest.raises(sheets.SheetError, match="rainfall"): sheets.newest_row([HEAD[:7], full[:7]])
    with pytest.raises(sheets.SheetError, match="not a number"): sheets.newest_row([HEAD, ["hot"] + full[1:]])
    assert sheets.parse_link(LINK) == ("a" * 44, "7")
    for bad in ["", "https://evil.example/x", "hello"]:
        with pytest.raises(sheets.SheetError): sheets.parse_link(bad)

def test_sheet_flow(client, monkeypatch):
    live = {"row": dict(ROW)}
    def read(*_):
        if isinstance(live["row"], Exception): raise live["row"]
        return live["row"]
    monkeypatch.setattr(sheets, "read", read)
    s = client.post("/api/source", json={"link": LINK}).get_json()
    assert not s["simulated"] and s["crops"]["best"]["crop"] == "Rice"
    n = len(client.get("/api/history").get_json()); dp.step()
    assert len(client.get("/api/history").get_json()) == n                        # unchanged sheet -> nothing saved
    live["row"] = {**ROW, "n": 100, "p": 82, "k": 50, "temperature": 27, "humidity": 80, "ph": 6, "rainfall": 105}; dp.step()
    assert client.get("/api/state").get_json()["crops"]["best"]["crop"] == "Banana"   # changed sheet -> new recommendation
    live["row"] = sheets.SheetError("Could not reach Google Sheets."); dp.step()
    s = client.get("/api/state").get_json()
    assert s["reading"]["source"] == "google_sheets" and s["alerts"][0]["title"] == "Google Sheet not updating"   # never replaced by simulated values
    assert client.delete("/api/source").get_json()["simulated"]

# ---------- chatbot ----------
@pytest.mark.parametrize("q,intent", [("hello", "greeting"), ("can I grow rice?", "suit"), ("which is best crop for my land", "crop"), ("how to control pests in tomato", "pest"),
    ("what is the temprature", "temperature"), ("shud i watr my field today", "irrigation"), ("how much urea should I put for corn", "fertilizer"), ("is it going to rain tomorrow", "rain"),
    ("rice or maize?", "compare"), ("how long will cotton take to grow", "calendar"), ("soil is acidic what to do", "ph"), ("what is the price of banana", "price"),
    ("who won the world cup", "unknown"), ("what is 2+2", "unknown"), ("capital of france", "unknown"), ("???", "unknown")])
def test_chat_understands(client, q, intent): assert ask(client, q)["intent"] == intent

def test_every_chat_answer_and_suggestion_works(client):
    from services import chatbot
    for crop in PROFILES:
        s = {**A.build_state(crop), "history": A.recent(30)}
        for name, f in chatbot.ANSWERS.items(): assert f(s, crop, {"crops": [crop, "Rice"], "q": "yellow"}).strip(), name
    for q in {x for v in chatbot.NEXT.values() for x in v} | set(chatbot.DEFAULT_NEXT): assert ask(client, q)["intent"] != "unknown", q

def test_chat_follow_ups_and_live_data(client):
    a = ask(client, "how much fertilizer for rice"); b = ask(client, "what about maize?", a["context"])
    assert b["intent"] == "fertilizer" and "For Maize" in b["answer"]
    assert "Maize takes" in ask(client, "and when to harvest?", b["context"])["answer"]
    both = ask(client, "how much fertiliser and watr for it", {"crop": "Rice"})["answer"]; assert "For Rice, apply" in both and "for Rice. Soil moisture" in both
    assert "Cotton" in ask(client, "should i irrigate", crop="Cotton")["answer"]
    assert str(client.get("/api/state").get_json()["reading"]["moisture"]) in ask(client, "soil moisture")["answer"]

@pytest.mark.parametrize("q,intent,crop", [("ನಮಸ್ಕಾರ", "greeting", None), ("ಭತ್ತ ಬೆಳೆಯಬಹುದೇ?", "suit", "Rice"), ("ರಾಗಿಗೆ ಎಷ್ಟು ಗೊಬ್ಬರ ಹಾಕಬೇಕು?", "fertilizer", "Ragi"), ("ಕಬ್ಬಿಗೆ ನೀರು ಎಷ್ಟು ಬೇಕು", "irrigation", "Sugarcane"),
    ("ನಾಳೆ ಮಳೆ ಬರುತ್ತಾ?", "rain", None), ("ಹತ್ತಿಯಲ್ಲಿ ಹುಳುಗಳನ್ನು ನಿಯಂತ್ರಿಸುವುದು ಹೇಗೆ?", "pest", "Cotton"), ("ಕಡಲೆಕಾಯಿ ಬೆಲೆ ಎಷ್ಟು?", "price", "Groundnut"), ("ಟೊಮೆಟೊ ಅಥವಾ ಮೆಕ್ಕೆಜೋಳ ಯಾವುದು ಉತ್ತಮ?", "compare", "Tomato"),
    ("ಕಳೆ ತೆಗೆಯಲು ಏನು ಮಾಡಬೇಕು", "weed", None), ("ಪ್ರಧಾನ ಮಂತ್ರಿ ಯಾರು?", "unknown", None), ("ಹತ್ತಿರ ಏನಿದೆ", "unknown", None)])
def test_chat_understands_kannada(client, q, intent, crop):
    r = client.post("/api/chat", json={"message": q, "lang": "kn"}).get_json()
    assert r["intent"] == intent and r["context"]["crop"] == crop and chatbot_kn.is_kannada(r["answer"])

def test_every_kannada_answer_is_complete(client):
    from services import chatbot
    assert chatbot_kn.ANSWERS.keys() == chatbot.ANSWERS.keys() == chatbot_kn.INTENTS.keys() and chatbot_kn.CROPS.keys() == PROFILES.keys()
    assert {d[0] for d in weather.CODES.values()} | {"Unsettled"} == chatbot_kn.SKY.keys()
    for crop in PROFILES:
        assert chatbot_kn.parse(chatbot_kn.name(crop), {})[0] == [crop]
        for moisture in (5, 40, 60, 99):
            r = {**ROW, "moisture": moisture, "ph": 5 if moisture < 50 else 8.5, "n": 0, "p": 0, "k": 0, "temperature": 5 if moisture < 50 else 40}
            for rain in (0, 60):
                w = {**weather._offline(), "rain_next_24h": rain}
                s = {**A.build_state(crop), "reading": {**A.build_state(crop)["reading"], **r}, "history": A.recent(30), "weather": w, "fertilizer": fertilizer_model.recommend(r, crop),
                     "irrigation": irrigation_model.recommend(r, crop, rain), "soil": A.analysis.soil_health(r, crop), "alerts": A.analysis.alerts(r, w, crop, "x")}
                for name, f in chatbot_kn.ANSWERS.items(): assert chatbot_kn.is_kannada(f(s, crop, {"crops": [crop, "Rice"], "q": "ಹಳದಿ"})), name
    for q in {x for v in chatbot_kn.NEXT.values() for x in v} | set(chatbot_kn.DEFAULT_NEXT): assert client.post("/api/chat", json={"message": q, "lang": "kn"}).get_json()["intent"] != "unknown", q

def test_chat_language_follows_the_switch(client):
    say = lambda q, lang, ctx=None: client.post("/api/chat", json={"message": q, "lang": lang, "context": ctx or {}}).get_json()
    assert "ಭತ್ತ" in say("can i grow rice", "kn")["answer"] and "Rice" in say("ಭತ್ತ ಬೆಳೆಯಬಹುದೇ?", "en")["answer"]
    a = say("ಭತ್ತಕ್ಕೆ ಎಷ್ಟು ಗೊಬ್ಬರ ಬೇಕು?", "kn"); b = say("ರಾಗಿಗೆ?", "kn", a["context"])
    assert b["intent"] == "fertilizer" and "ರಾಗಿ" in b["answer"]

# ---------- the rest ----------
def test_bad_inputs(client):
    assert client.get("/api/calendar?crop=Nope").status_code == 400 and client.get("/api/calendar?sowing=bad").status_code == 400
    for b in ({}, [], {"message": None}): assert client.post("/api/chat", json=b).status_code == 400
    assert ask(client, "hi", {"crop": ["x"], "intent": "nope"})["answer"]
    assert client.get("/api/nothing").status_code == 404 and client.get("/api/history?limit=abc").status_code == 200

def test_calendar_and_reports(client):
    for c in PROFILES:
        ev = client.get("/api/calendar", query_string={"crop": c, "sowing": "2026-12-10"}).get_json()["events"]
        assert ev == sorted(ev, key=lambda e: e["date"]) and len(ev) >= 7
    assert client.get("/api/report/pdf").data[:4] == b"%PDF" and b"crop" in client.get("/api/report/csv").data
    assert client.get("/api/source/template").status_code == 200 and isinstance(client.get("/api/alerts/history").get_json(), list)
