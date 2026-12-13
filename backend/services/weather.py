"""Open-Meteo forecast (no API key). Cached; falls back to a clearly-labelled offline sample."""
import time, requests
import config

_cache = {"until": 0, "data": None}
CODES = {0: ("Clear sky", "☀️"), 1: ("Mainly clear", "🌤️"), 2: ("Partly cloudy", "⛅"), 3: ("Overcast", "☁️"),
         45: ("Fog", "🌫️"), 48: ("Fog", "🌫️"), 51: ("Light drizzle", "🌦️"), 53: ("Drizzle", "🌦️"), 55: ("Drizzle", "🌦️"),
         61: ("Light rain", "🌧️"), 63: ("Rain", "🌧️"), 65: ("Heavy rain", "🌧️"), 80: ("Showers", "🌦️"),
         81: ("Showers", "🌦️"), 82: ("Heavy showers", "⛈️"), 95: ("Thunderstorm", "⛈️"), 96: ("Thunderstorm", "⛈️"), 99: ("Thunderstorm", "⛈️")}

def _desc(code):
    return CODES.get(code, ("Unsettled", "🌤️"))

def _offline():
    days = [{"date": f"Day {i+1}", "tmax": 28 + i % 3, "tmin": 20, "rain": 0, "label": "Partly cloudy", "icon": "🌤️"} for i in range(7)]
    return {"source": "offline-sample", "live": False, "location": config.FARM_NAME,
            "current": {"temperature": 28, "humidity": 70, "wind": 10, "rain": 0, "label": "Partly cloudy", "icon": "🌤️"},
            "daily": days, "rain_next_24h": 0.0}

def get_weather():
    if _cache["data"] and time.time() < _cache["until"]:
        return _cache["data"]
    try:
        r = requests.get("https://api.open-meteo.com/v1/forecast", timeout=6, params={
            "latitude": config.FARM_LAT, "longitude": config.FARM_LON, "timezone": "auto", "forecast_days": 7,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m,precipitation,weather_code,is_day",
            "hourly": "precipitation", "forecast_hours": 24,
            "daily": "temperature_2m_max,temperature_2m_min,precipitation_sum,weather_code"})
        r.raise_for_status()
        j = r.json(); c = j["current"]; d = j["daily"]
        label, icon = _desc(c["weather_code"])
        if not c["is_day"] and c["weather_code"] <= 2: icon = "🌙"
        daily = []
        for i, day in enumerate(d["time"]):
            lb, ic = _desc(d["weather_code"][i])
            daily.append({"date": day, "tmax": round(d["temperature_2m_max"][i]), "tmin": round(d["temperature_2m_min"][i]),
                          "rain": d["precipitation_sum"][i] or 0, "label": lb, "icon": ic})
        data = {"source": "open-meteo", "live": True, "location": config.FARM_NAME,
                "current": {"temperature": c["temperature_2m"], "humidity": c["relative_humidity_2m"],
                            "wind": c["wind_speed_10m"], "rain": c["precipitation"], "label": label, "icon": icon},
                "daily": daily, "rain_next_24h": round(sum(v or 0 for v in j["hourly"]["precipitation"]), 1)}
        ttl = 600
    except Exception as e:
        print("Weather API unavailable:", e)
        data, ttl = {**(_cache["data"] or _offline()), "live": False}, 60   # retry soon
    _cache.update(until=time.time() + ttl, data=data)
    return data

def weather_advice(w):
    tips = []
    if w["rain_next_24h"] >= 10: tips.append("Heavy rain expected within 24 h - postpone irrigation, spraying and fertilizer application.")
    elif w["rain_next_24h"] >= 2: tips.append("Light rain expected - reduce today's irrigation.")
    if w["current"]["temperature"] >= 35: tips.append("High temperature - irrigate in early morning or evening to cut evaporation loss.")
    if sum(d["rain"] for d in w["daily"]) < 5: tips.append("A dry week is forecast - plan irrigation and avoid sowing without a water source.")
    return tips or ["Conditions look stable. Continue routine monitoring."]
