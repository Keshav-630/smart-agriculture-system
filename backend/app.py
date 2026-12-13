import csv, io, os, socket, threading, time
from datetime import date
from flask import Flask, jsonify, request, send_file
from flask_cors import CORS
from werkzeug.exceptions import HTTPException
import config
from database import db
from services import data_processor, weather, analysis, report, chatbot
from services.sheets import SheetError
from models import crop_model, fertilizer_model, irrigation_model
from models.crop_profiles import PROFILES

app = Flask(__name__)
CORS(app, resources={r"/api/*": {"origins": ["http://localhost:5173", "http://127.0.0.1:5173"]}})

def build_state(crop=None):
    r = data_processor.current(); w = weather.get_weather(); w = {**w, "advice": weather.weather_advice(w)}
    crops = crop_model.recommend(r); src = data_processor.source_info()
    crop = crop if crop in PROFILES else crops["best"]["crop"]
    return {"reading": r, "simulated": r["source"] == "simulated", "source": src, "farm": config.FARM_NAME, "crop": crop,
            "crops": crops, "fertilizer": fertilizer_model.recommend(r, crop),
            "irrigation": irrigation_model.recommend(r, crop, w["rain_next_24h"]),
            "soil": analysis.soil_health(r, crop), "alerts": analysis.alerts(r, w, crop, src["error"]), "weather": w}

def recent(limit): return db.history(limit, data_processor.current()["source"])   # never mix simulated and sheet rows in one chart

def body():
    b = request.get_json(silent=True)
    return b if isinstance(b, dict) else {}

@app.get("/api/health")
def health(): return {"status": "ok", "latest": db.latest() is not None}

@app.get("/api/state")
def state(): return jsonify(build_state(request.args.get("crop")))

@app.post("/api/simulate/step")
def simulate(): data_processor.step(); return jsonify(build_state(request.args.get("crop")))

@app.post("/api/simulate/irrigate")
def irrigate():
    s = build_state(request.args.get("crop"))
    if s["source"]["mode"] != "simulated": return jsonify(error="Only available in simulation mode."), 400
    if not s["irrigation"]["needed"]: return jsonify(error="The field doesn't need irrigation right now."), 400
    data_processor.irrigate(s["irrigation"]["suggested_mm"])
    return jsonify(build_state(request.args.get("crop")))

@app.get("/api/history")
def history(): return jsonify(recent(min(max(request.args.get("limit", 50, int), 1), 500)))

@app.get("/api/alerts/history")
def alert_history(): return jsonify(db.alert_history())

@app.get("/api/crops/list")
def crop_list(): return jsonify([{"crop": c, "icon": p["icon"], "days": p["days"], "modelled": p["modelled"]} for c, p in PROFILES.items()])

@app.post("/api/source")
def connect_source():
    try: data_processor.connect_sheet(str(body().get("link", "")))
    except SheetError as e: return jsonify(error=str(e)), 400
    return jsonify(build_state())

@app.delete("/api/source")
def disconnect_source(): data_processor.disconnect_sheet(); return jsonify(build_state())

@app.get("/api/source/template")
def template(): return send_file(config.DATASET_DIR / "google_sheet_template.csv", mimetype="text/csv", as_attachment=True)

@app.get("/api/calendar")
def calendar():
    crop = request.args.get("crop", "Maize")
    if crop not in PROFILES: return jsonify(error="unknown crop"), 400
    try: sow = date.fromisoformat(request.args.get("sowing", date.today().isoformat()))
    except ValueError: return jsonify(error="sowing must be YYYY-MM-DD"), 400
    return jsonify(analysis.calendar(crop, sow, fertilizer_model.recommend(data_processor.current(), crop), weather.get_weather()))

@app.post("/api/chat")
def chat():
    b = body(); q = str(b.get("message") or "").strip(); ctx = b.get("context")
    if not q: return jsonify(error="message required"), 400
    return jsonify(chatbot.reply(q[:500], ctx if isinstance(ctx, dict) else {}, lambda c: {**build_state(c), "history": recent(30)}, b.get("crop"), "kn" if b.get("lang") == "kn" else "en"))

@app.get("/api/report/pdf")
def report_pdf():
    return send_file(report.build_pdf(build_state(request.args.get("crop")), recent(50)), mimetype="application/pdf",
                     as_attachment=True, download_name=f"farm-report-{date.today()}.pdf")

@app.get("/api/report/csv")
def report_csv():
    rows = recent(500); out = io.StringIO()
    if rows:
        w = csv.DictWriter(out, fieldnames=rows[0].keys()); w.writeheader(); w.writerows(rows)
    return send_file(io.BytesIO(out.getvalue().encode()), mimetype="text/csv", as_attachment=True, download_name="readings.csv")

@app.errorhandler(Exception)
def fail(e):
    if isinstance(e, HTTPException): return jsonify(error=e.description), e.code
    app.logger.exception(e); return jsonify(error="internal error"), 500

def _loop():
    while True:
        time.sleep(config.SIM_INTERVAL)
        try: data_processor.step()
        except Exception as e: print("simulation tick failed:", e)

if __name__ == "__main__":
    port = int(os.getenv("PORT", "5000"))
    # Windows lets two copies share a port and may keep sending requests to the old one, so check first.
    with socket.socket() as s:
        s.settimeout(1)
        if s.connect_ex(("127.0.0.1", port)) == 0:
            raise SystemExit(f"Port {port} is already in use, probably by an older copy of this backend. "
                             "Close the old 'Smart Agriculture' windows, then run start.bat again.")
    data_processor.ensure_data()
    crop_model._model()  # train on first run if needed
    threading.Thread(target=_loop, daemon=True).start()
    app.run(host="127.0.0.1", port=port, debug=False)
