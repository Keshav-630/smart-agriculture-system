from models.crop_profiles import PROFILES, status

NUTRIENTS = [("n", "Nitrogen"), ("p", "Phosphorus"), ("k", "Potassium")]
FACTOR = {"low": 1.25, "optimal": 1.0, "high": .5}

def recommend(reading, crop):
    """Standard dose for the crop, scaled by the current soil status of each nutrient."""
    prof = PROFILES[crop]; rows = []
    for (key, name), dose in zip(NUTRIENTS, prof["dose"]):
        st = status(crop, key, reading[key])
        rows.append({"key": key, "nutrient": name, "current": reading[key], "status": st,
                     "dose_kg_ha": round(dose * FACTOR[st]), "standard_dose": dose})
    deficient = [r["nutrient"] for r in rows if r["status"] == "low"]
    excess = [r["nutrient"] for r in rows if r["status"] == "high"]
    ph = reading["ph"]; notes = []
    if deficient: notes.append(f"Low in {', '.join(deficient)} - doses raised by 25%.")
    if excess: notes.append(f"High in {', '.join(excess)} - doses halved to avoid waste and runoff.")
    if ph < 5.5: notes.append("Acidic soil: consider liming before fertilizer.")
    if ph > 7.8: notes.append("Alkaline soil: gypsum or organic matter can help; phosphorus availability may be reduced.")
    notes.append("Add 5-10 t/ha well-decomposed compost. Confirm with a laboratory soil test before buying fertilizer.")
    n, p, k = (r["dose_kg_ha"] for r in rows)
    dap = p / .46; urea = max(0, n - dap * .18) / .46; mop = k / .60   # DAP 18-46-0, urea 46% N, MOP 60% K2O
    products = [{"name": nm, "kg_ha": round(q), "when": w} for nm, q, w in [("DAP", dap, "All at sowing"),
                ("Urea", urea, "Half at sowing, half as top-dressing"), ("MOP (potash)", mop, "All at sowing")] if round(q) > 0]
    ratio = ":".join(str(r["dose_kg_ha"]) for r in rows)
    return {"crop": crop, "nutrients": rows, "ratio": ratio, "products": products, "notes": notes}
