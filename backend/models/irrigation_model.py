from models.crop_profiles import PROFILES

def recommend(reading, crop, rain_next_24h=0.0):
    lo, hi = PROFILES[crop]["moisture"]; m = reading["moisture"]; target = (lo + hi) / 2
    if m > hi + 15:
        status, advice, mm = "Excess moisture", "Hold irrigation and check drainage to avoid waterlogging.", 0
    elif m >= lo:
        status, advice, mm = "Moisture adequate", f"Soil moisture is within the suggested {lo}-{hi}% range. Continue monitoring.", 0
    else:
        mm = max(0, round((target - m) * 1.5 - rain_next_24h))
        status = "Irrigation needed" if mm else "Rain expected"
        advice = (f"Moisture is below the suggested {lo}-{hi}% range." if mm else
                  "Moisture is low but forecast rain should cover the deficit - re-check after the rain.")
    return {"status": status, "advice": advice, "suggested_mm": mm, "target_range": [lo, hi],
            "rain_next_24h": rain_next_24h, "needed": mm > 0}
