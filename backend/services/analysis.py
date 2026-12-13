"""Soil health scoring, alerts and farming calendar."""
from datetime import timedelta
from models.crop_profiles import PROFILES, status

def soil_health(reading, crop):
    items = []
    for key, label, unit in [("ph", "Soil pH", ""), ("moisture", "Moisture", "%"), ("n", "Nitrogen", " kg/ha"), ("p", "Phosphorus", " kg/ha"), ("k", "Potassium", " kg/ha")]:
        lo, hi = PROFILES[crop][key]; st = status(crop, key, reading[key])
        d = 0 if st == "optimal" else (lo - reading[key] if st == "low" else reading[key] - hi)
        score = max(0, round(100 - 100 * d / ((hi - lo) or 1)))
        items.append({"key": key, "label": label, "value": reading[key], "unit": unit, "status": st, "score": score, "range": [lo, hi]})
    overall = round(sum(i["score"] for i in items) / len(items))
    grade = "Good" if overall >= 80 else "Fair" if overall >= 60 else "Needs attention"
    return {"overall": overall, "grade": grade, "reference_crop": crop, "items": items}

def alerts(reading, weather, crop, source_error=None):
    """Alerts are judged against the crop being analysed, not one fixed threshold for every crop."""
    a = []
    def add(level, title, msg): a.append({"level": level, "title": title, "message": msg})
    if source_error: add("critical", "Google Sheet not updating", f"{source_error} Showing the last values received.")
    m = reading["moisture"]; lo, hi = PROFILES[crop]["moisture"]
    if m < lo - 15: add("critical", "Very low soil moisture", f"Moisture is {m}%; {crop} needs {lo}-{hi}%. Irrigate soon unless rain is due.")
    elif m < lo: add("warning", "Low soil moisture", f"Moisture is {m}%; {crop} needs {lo}-{hi}%. Plan irrigation.")
    elif m > hi + 15: add("warning", "Waterlogging risk", f"Moisture is {m}%; {crop} prefers up to {hi}%. Check field drainage.")
    if reading["ph"] < 5.5 or reading["ph"] > 7.8: add("warning", "Abnormal soil pH", f"pH {reading['ph']} is outside the 5.5-7.8 working range for most crops.")
    for key, name in [("n", "Nitrogen"), ("p", "Phosphorus"), ("k", "Potassium")]:
        low = PROFILES[crop][key][0]
        if reading[key] < low: add("warning", f"Low {name.lower()}", f"{name} is {reading[key]} kg/ha; {crop} usually needs at least {low:g}.")
    if reading["temperature"] >= 36: add("warning", "Heat stress", f"Temperature is {reading['temperature']}°C.")
    if reading["temperature"] <= 10: add("warning", "Cold stress", f"Temperature is {reading['temperature']}°C.")
    if weather["rain_next_24h"] >= 10: add("info", "Heavy rain expected", f"About {weather['rain_next_24h']} mm forecast in the next 24 hours.")
    if not weather["live"]: add("info", "Weather offline", "Live forecast unavailable; showing the last known or a sample forecast.")
    return a or [{"level": "ok", "title": "All clear", "message": f"No alerts for the current readings and {crop}."}]

FIELD_TASKS = [(-14, "Soil preparation", "Plough, level the field and incorporate compost."), (-1, "Seed treatment", "Treat seed against soil-borne disease."),
               (0, "Sowing + basal fertilizer", "Sow at recommended spacing; apply basal fertilizer: {basal}."), (7, "Moisture check", "Check germination and keep soil at {lo}-{hi}% moisture."),
               (21, "First weeding", "Weed and gap-fill."), (30, "Nitrogen top-dressing", "{top}"), (45, "Pest scouting", "Inspect leaves; act on local advisories.")]
ORCHARD_TASKS = [(-30, "Pruning and basin cleaning", "Remove dead wood, clean basins and add compost."), (-7, "Pre-flowering nutrition", "Apply basal fertilizer: {basal}."),
                 (0, "Flowering", "Keep soil at {lo}-{hi}% moisture; avoid spraying while bees are active."), (30, "Fruit set nutrition", "{top}"),
                 (45, "Pest scouting", "Check young fruit and shoots; set up traps."), (75, "Fruit development", "Irrigate evenly to prevent fruit drop and cracking.")]

def calendar(crop, sowing, fertilizer, weather):
    """Dated plan. Quantities come from the current fertilizer plan, and tasks in the next 7 days are checked against the forecast."""
    prof = PROFILES[crop]; days = prof["days"]; orchard = prof["group"] == "orchard"
    q = {p["name"]: p["kg_ha"] for p in fertilizer["products"]}; urea = q.pop("Urea", 0)
    basal = ", ".join([f"{n} {v} kg/ha" for n, v in q.items()] + ([f"Urea {round(urea / 2)} kg/ha"] if urea else [])) or "compost only"
    fill = dict(basal=basal, lo=prof["moisture"][0], hi=prof["moisture"][1],
                top=f"Apply the remaining urea, about {round(urea / 2)} kg/ha, on moist soil." if urea else "No top-dressing needed; DAP already covers the nitrogen dose.")
    tasks = [(d, t, x.format(**fill)) for d, t, x in (ORCHARD_TASKS if orchard else FIELD_TASKS) if d < days * .8]
    tasks += [(int(days * .8), "Maturity check", "Reduce irrigation as the crop matures."), (days, "Harvest window", f"Typical duration is about {days} days; confirm by crop maturity.")]
    rain = {d["date"]: d["rain"] for d in weather["daily"]} if weather["live"] else {}
    ev = []
    for d, t, x in sorted(tasks, key=lambda e: e[0]):
        day = (sowing + timedelta(d)).isoformat(); mm = rain.get(day)
        note = None if mm is None else f"{mm:g} mm rain forecast; consider another day." if mm >= 10 else f"Forecast looks workable ({mm:g} mm rain)."
        ev.append({"date": day, "offset": d, "title": t, "detail": x, "weather": note})
    return {"crop": crop, "sowing": sowing.isoformat(), "start_label": "Flowering date" if orchard else "Sowing date", "duration_days": days, "events": ev}
