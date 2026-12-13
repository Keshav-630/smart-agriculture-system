"""AI farming chatbot that runs locally, with no API key.

1. Find crop names (aliases, local names, small typos).
2. Classify the question with a TF-IDF similarity model over example questions (INTENTS below).
3. Write the answer from the live state: readings, model scores, fertilizer plan, forecast, history.
Follow-ups ("what about rice?") work because the browser sends back the previous crop and intent as context.
To teach it something new, add example questions to INTENTS and a function to ANSWERS."""
import difflib, re
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union
from models.crop_profiles import PROFILES
from models import crop_model
from services import chatbot_kn as kn

MIN_CONFIDENCE = .34

INTENTS = {
  "greeting": ["hi", "hello", "hey", "good morning", "good evening", "namaste", "namaskara", "how are you"],
  "thanks": ["thanks", "thank you", "ok thanks", "great", "nice", "good job", "bye", "goodbye"],
  "help": ["help", "what can you do", "who are you", "what can i ask", "how do you work", "how to use this website", "are you an ai"],
  "crop": ["suggest a crop", "which crop should i grow", "best crop for my field", "what should i plant", "crop recommendation", "what can i grow now",
           "which crop is suitable for this soil", "recommend crops", "other suitable crops", "top crops", "what to cultivate"],
  "suit": ["can i grow CROP", "is CROP suitable", "is CROP good for my soil", "should i plant CROP", "will CROP grow here", "what about CROP", "CROP", "conditions for CROP",
           "how to grow CROP", "tell me about CROP", "ideal temperature for CROP", "what does CROP need", "requirements of CROP cultivation", "i want to grow CROP", "CROP farming"],
  "compare": ["CROP or CROP", "compare CROP and CROP", "which is better CROP or CROP", "difference between CROP and CROP"],
  "why": ["why", "why this crop", "why CROP", "why did you recommend CROP", "explain the recommendation", "reason for recommendation", "how did you decide"],
  "fertilizer": ["fertilizer advice", "which fertilizer should i use", "how much urea", "how much dap", "fertilizer for CROP", "npk dose", "fertilizer quantity", "how much fertilizer", "manure recommendation",
                 "what nutrients to add", "how much fertilizer per hectare", "when to apply fertilizer", "potash dose", "how many bags of urea"],
  "nutrients": ["npk values", "nitrogen level", "what is my nitrogen", "current phosphorus", "potassium level in soil", "nutrient status", "is nitrogen low", "nutrient deficiency"],
  "nutrient_role": ["what is nitrogen used for", "why is phosphorus important", "role of potassium", "what does npk mean", "use of nitrogen in plants", "function of nutrients", "what is npk"],
  "irrigation": ["irrigation advice", "should i irrigate", "should i water today", "should i water my field", "how much water", "when to water the crop", "do i need irrigation", "water requirement for CROP", "is irrigation needed",
                 "is the field too dry", "drip irrigation", "save water", "water for CROP"],
  "moisture": ["soil moisture", "what is the moisture", "moisture level", "is the soil dry", "is soil wet"],
  "weather": ["weather forecast", "how is the weather", "weather today", "weather tomorrow", "forecast for this week", "wind speed", "is it sunny", "climate today"],
  "rain": ["will it rain", "rain tomorrow", "rain forecast", "is rain expected", "when will it rain", "rainfall", "how much rain"],
  "temperature": ["what is the temperature", "current temperature", "how hot is it", "is it too hot", "field temperature"],
  "humidity": ["humidity", "what is the humidity", "current humidity level", "air humidity"],
  "light": ["light intensity", "how much sunlight", "current light level"],
  "readings": ["current readings", "show live data", "field status", "latest data", "all values", "how is my field", "farm summary", "give me a summary", "current conditions"],
  "soil": ["soil health", "soil quality", "is my soil good", "soil score", "soil condition", "analyse my soil", "improve soil health", "how to improve soil"],
  "ph": ["soil ph", "what is the ph", "is my soil acidic", "alkaline soil", "how to increase ph", "how to reduce ph", "lime or gypsum", "fix ph"],
  "calendar": ["when to harvest", "when should i harvest", "how many days for CROP", "sowing date", "when to sow CROP", "farming calendar", "crop duration", "growing schedule", "harvest time of CROP",
               "when to plant", "how long does CROP take"],
  "pest": ["how to control pests", "insects on my crop", "pest control for CROP", "pesticide", "insects eating leaves", "leaves turning yellow", "yellow leaves", "spots on leaves", "fungus on plants",
           "disease in CROP", "worms in CROP", "aphids", "whitefly", "prevent disease", "caterpillar", "when to spray"],
  "weed": ["weed control", "how to remove weeds", "herbicide", "too many weeds", "unwanted grass in field"],
  "organic": ["organic farming", "organic options", "compost", "natural fertilizer", "how to make compost", "vermicompost", "farmyard manure", "biofertilizer", "green manure", "chemical free farming"],
  "yield": ["increase yield", "how to get more production", "improve crop yield", "low yield", "better production tips", "how to increase profit", "earn more from my farm", "make more money from farming"],
  "rotation": ["crop rotation", "what to grow after CROP", "next crop after harvest", "intercropping", "mixed cropping"],
  "alerts": ["any alerts", "any problem", "show alerts", "warnings", "what is wrong with my field", "is everything ok", "any issues", "any danger", "any risk"],
  "trend": ["is moisture decreasing", "trend", "moisture trend", "how have values changed", "history of readings", "what changed", "past data", "is temperature rising", "show changes"],
  "report": ["download report", "pdf report", "how to get report", "export data", "csv download"],
  "source": ["where does the data come from", "is this real data", "google sheet", "data source", "are these sensors", "how is data updated", "how to connect google sheet", "is this simulated"],
  "accuracy": ["how accurate are you", "model accuracy", "which algorithm", "which dataset", "machine learning model used", "can i trust the recommendation"],
  "price": ["market price", "price of CROP", "selling rate", "mandi rate", "cost of CROP", "msp of CROP", "government scheme", "loan", "subsidy"],
}
NEEDS_CROP = {"suit", "compare"}
FOLLOWUP = {"fertilizer", "irrigation", "calendar", "pest", "soil", "rotation", "nutrients", "moisture", "yield"}

_examples = [(q.lower(), name) for name, qs in INTENTS.items() for q in qs]
_vec = make_union(TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, token_pattern=r"\b\w+\b"),
                  TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 4), sublinear_tf=True))
_matrix = _vec.fit_transform([q for q, _ in _examples]).tocsr()

_names = {a.lower(): c for c, p in PROFILES.items() for a in [c, c.replace(" ", ""), *p["aliases"]]}
_phrases = re.compile(r"\b(" + "|".join(sorted(map(re.escape, _names), key=len, reverse=True)) + r")\b")
# ordinary words a typo match must never turn into a crop
_vocab = {w for q, _ in _examples for w in q.split()} | set("range ranges change changes large people apply applied supply simple rotten button program arrange".split())

_STOP = set("a an the is are am was be do does did i me my you your it its this that these there of for from to in on at with by and or so will would can could should shall must have has had "
            "what which who whom when where why how many much more any some all please tell give show need want get make go going now about if not no only best good use using put one".split())
_known = sorted({w for q, _ in _examples for w in q.split()} - _STOP)

def fix_typos(text):
    """-> (text with misspelt farming words corrected, whether it is about anything we know)"""
    out, content, hits = [], 0, 0
    for w in text.split():
        if w not in _STOP:
            content += 1
            if w in _vocab: hits += w in _known
            elif len(w) >= 4 and (close := difflib.get_close_matches(w, _known, 1, .83)): w = close[0]; hits += 1
        out.append(w)
    return " ".join(out), hits > 0 or content == 0

def find_crops(text):
    """-> (crops in order, text with each crop name replaced by 'crop')"""
    found = []
    def hit(m):
        c = _names[m.group(1)]
        if c not in found: found.append(c)
        return "crop"
    words = []
    for w in _phrases.sub(hit, text).split():
        close = difflib.get_close_matches(w, _names, 1, .82) if len(w) >= 5 and w not in _vocab else []
        if close:
            c = _names[close[0]]
            if c not in found: found.append(c)
            w = "crop"
        words.append(w)
    return found, " ".join(words)

def classify(masked, has_crop):
    sims = (_matrix @ _vec.transform([masked]).T).toarray().ravel() / 2    # two unit-length blocks -> cosine
    best, score = None, 0.0
    for (_, name), s in zip(_examples, sims):
        if name in NEEDS_CROP and not has_crop: continue
        if s > score: best, score = name, float(s)
    return best, score

# ---------- answers: each takes (state, crop, extra) ----------
def _score(s, crop): return next((c for c in s["crops"]["all"] if c["crop"] == crop), None)

def _crop(s, crop, _):
    b = s["crops"]["best"]; alts = ", ".join(f"{a['crop']} ({a['score']}%)" for a in s["crops"]["alternatives"][:3])
    return f"{b['icon']} {b['crop']} is the best match right now, with {b['score']}% suitability.\n• " + "\n• ".join(x["text"] for x in s["crops"]["reasons"][:3]) + f"\nNext best: {alts}."

def _suit(s, crop, _):
    p = PROFILES[crop]; why = crop_model.explain(crop, s["reading"]); bad = [x["text"] for x in why if not x["ok"]]; sc = _score(s, crop)
    if sc:
        verdict = "a good match" if sc["score"] >= 70 else "possible, but not ideal" if sc["score"] >= 45 else "not a good match"
        rank = [c["crop"] for c in s["crops"]["all"]].index(crop) + 1
        head = f"{p['icon']} {crop} is {verdict} for the current readings: {sc['score']}% suitability, ranked {rank} of {len(s['crops']['all'])}."
    else:
        head = f"{p['icon']} {crop} isn't in the model's training data, so I can't score it. Compared with its usual growing range, {len(why) - len(bad)} of {len(why)} conditions fit."
    body = "\nWhat doesn't fit:\n• " + "\n• ".join(bad[:4]) if bad else "\nEvery measured condition is inside its preferred range."
    tail = f"\nIt needs {p['moisture'][0]}-{p['moisture'][1]}% soil moisture and about {p['days']} days" + (" from flowering." if p["group"] == "orchard" else ".")
    best = s["crops"]["best"]
    return head + body + tail + (f" A better choice now: {best['crop']} ({best['score']}%)." if best["crop"] != crop and (not sc or sc["score"] < 70) else "")

def _compare(s, crop, extra):
    cs = extra["crops"]
    if len(cs) < 2: return _suit(s, crop, extra)
    rows = [(c, _score(s, c)) for c in cs[:3]]
    lines = [f"{PROFILES[c]['icon']} {c}: " + (f"{x['score']}% suitability" if x else "not scored by the model") +
             f", about {PROFILES[c]['days']} days, moisture {PROFILES[c]['moisture'][0]}-{PROFILES[c]['moisture'][1]}%" for c, x in rows]
    scored = sorted(((c, x["score"]) for c, x in rows if x), key=lambda t: -t[1]); end = ""
    if len(scored) > 1:
        best = s["crops"]["best"]
        end = "\nThey score equally." if scored[0][1] == scored[1][1] else f"\n{scored[0][0]} suits the current field better."
        if scored[0][1] < 45: end += f" None of them is a strong match, though; {best['crop']} scores {best['score']}%."
    return "\n".join(lines) + end

def _why(s, crop, extra):
    sc = _score(s, crop)
    if not sc: return _suit(s, crop, extra)
    return (f"{crop} scores {sc['score']}%. That is the average of the model's probability ({sc['model']}%) and the fit to its growing range ({sc['fit']}%).\n• "
            + "\n• ".join(x["text"] for x in crop_model.explain(crop, s["reading"])))

def _fert(s, crop, _):
    f = s["fertilizer"]; prod = "\n".join(f"• {p['name']}: {p['kg_ha']} kg/ha. {p['when']}" for p in f["products"]); rain = s["weather"]["rain_next_24h"]
    return f"For {crop}, apply N:P:K {f['ratio']} kg/ha. As products:\n{prod}\n{f['notes'][0]}" + (f"\nWait before applying: {rain} mm of rain is forecast in 24 hours and could wash it away." if rain >= 10 else "")

def _nutrients(s, crop, _):
    return f"Soil nutrients compared with what {crop} needs:\n" + "\n".join(f"• {i['label']}: {i['value']} kg/ha, {i['status']} (range {i['range'][0]:g}-{i['range'][1]:g})" for i in s["soil"]["items"] if i["key"] in "npk")

def _role(s, crop, _):
    r = s["reading"]
    return (f"• Nitrogen (N) drives leaf growth. Too little turns older leaves yellow. Now: {r['n']} kg/ha\n• Phosphorus (P) supports roots, flowers and seed. Now: {r['p']} kg/ha\n"
            f"• Potassium (K) helps with water balance, strength and disease resistance. Now: {r['k']} kg/ha")

def _irr(s, crop, _):
    i = s["irrigation"]; lo, hi = i["target_range"]
    return (f"💧 {i['status']} for {crop}. Soil moisture is {s['reading']['moisture']}% and the target is {lo}-{hi}%. " +
            (f"Apply about {i['suggested_mm']} mm ({i['suggested_mm'] * 10} m³ per hectare), in the early morning or evening." if i["needed"] else i["advice"]) +
            f" Rain forecast in 24 hours: {i['rain_next_24h']} mm.")

OFFLINE = "\n(The live forecast is unavailable, so this is not current.)"
def _weather(s, crop, _):
    w = s["weather"]; c = w["current"]; t = w["daily"][1]
    return (f"{c['icon']} {w['location']}: {c['label'].lower()}, {c['temperature']}°C, humidity {c['humidity']}%, wind {c['wind']} km/h.\n"
            f"Tomorrow: {t['label'].lower()}, {t['tmin']}-{t['tmax']}°C, {t['rain']} mm rain.\n{w['advice'][0]}") + ("" if w["live"] else OFFLINE)

def _rain(s, crop, _):
    w = s["weather"]; wet = [f"{d['date'][5:]} ({d['rain']} mm)" for d in w["daily"] if d["rain"] >= 1]
    return (f"Rain forecast in the next 24 hours: {w['rain_next_24h']} mm. " + (f"Rainy days this week: {', '.join(wet)}." if wet else "No meaningful rain is forecast this week.") +
            f"\nField rainfall reading (30-day total): {s['reading']['rainfall']} mm.") + ("" if w["live"] else OFFLINE)

def _one(key, name, unit):
    def f(s, crop, _):
        v = s["reading"][key]; out = f"{name} is {v}{unit}."
        if key in PROFILES[crop]:
            lo, hi = PROFILES[crop][key]
            out += f" {crop} prefers {lo:g}-{hi:g}{unit}, so it is " + ("in range." if lo <= v <= hi else "too low." if v < lo else "too high.")
        if key == "temperature": out += f" The weather service reports {s['weather']['current']['temperature']}°C outside."
        return out
    return f

def _readings(s, crop, _):
    r = s["reading"]; n = sum(a["level"] in ("critical", "warning") for a in s["alerts"])
    return (f"Field readings at {r['ts'][11:19]}:\n• Temperature {r['temperature']}°C, humidity {r['humidity']}%\n• Soil moisture {r['moisture']}%, pH {r['ph']}\n"
            f"• N {r['n']}, P {r['p']}, K {r['k']} kg/ha\n• Rainfall {r['rainfall']} mm (30 days), light {r['light']}%\n"
            f"Best crop: {s['crops']['best']['crop']}. Soil health for {crop}: {s['soil']['overall']}/100. " + (f"Alerts needing attention: {n}." if n else "No alerts."))

def _ph(s, crop, _):
    ph = s["reading"]["ph"]
    tip = ("It is acidic. Add agricultural lime in small doses and retest after a season." if ph < 5.5 else
           "It is alkaline. Gypsum, compost and ammonium sulphate help bring it down." if ph > 7.8 else
           "This suits most crops. If you ever need to change it, lime raises pH; sulphur and organic matter lower it.")
    return _one("ph", "Soil pH", "")(s, crop, _) + " " + tip

def _soil(s, crop, _):
    h = s["soil"]; weak = [i for i in h["items"] if i["status"] != "optimal"]
    return (f"Soil health for {crop} is {h['overall']}/100 ({h['grade'].lower()})." +
            ("\n" + "\n".join(f"• {i['label']} is {i['status']}: {i['value']}{i['unit']} (range {i['range'][0]:g}-{i['range'][1]:g})" for i in weak) if weak else " Every parameter is in range.") +
            "\nCompost, crop rotation and mulching improve soil over time.")

def _cal(s, crop, _):
    p = PROFILES[crop]; start = "flowering" if p["group"] == "orchard" else "sowing"
    return (f"{p['icon']} {crop} takes about {p['days']} days from {start} to harvest. Check maturity from day {int(p['days'] * .8)}.\n"
            f"Open the Farming Calendar page and enter your {start} date for exact dates.")

PESTS = {"cereal": "stem borer, fall armyworm and leaf blight", "pulse": "pod borer, aphids and wilt", "fibre": "bollworm, whitefly and semilooper",
         "fruit": "fruit fly, whitefly, thrips and mildew", "orchard": "fruit borer, hoppers, mealybug and powdery mildew"}
def _pest(s, crop, extra):
    r = s["reading"]
    risk = "High humidity raises the risk of fungal disease right now; keep leaves dry and improve airflow." if r["humidity"] >= 80 else "Current humidity does not strongly favour fungal disease."
    yellow = f"Yellow leaves are often a nitrogen shortage or too much water. Nitrogen is {r['n']} kg/ha and moisture is {r['moisture']}%.\n" if "yellow" in extra["q"] else ""
    return (f"{yellow}Common problems in crops like {crop}: {PESTS[PROFILES[crop]['group']]}.\n• Check 20 plants weekly, including under the leaves\n• Remove badly affected parts; use sticky or pheromone traps\n"
            f"• Try neem oil (about 5 ml per litre) early on; use chemicals only as the label and your agriculture officer advise\n• Spray in calm weather, early or late in the day\n{risk}\nI can't identify a disease from a description alone.")

def _trend(s, crop, _):
    h = s.get("history") or []
    if len(h) < 2: return "There isn't enough history yet to show a trend."
    a, b = h[0], h[-1]; out = []
    for k, n, u, dead in [("temperature", "Temperature", "°C", .5), ("humidity", "Humidity", "%", 2), ("moisture", "Moisture", "%", 2), ("ph", "pH", "", .1),
                          ("n", "Nitrogen", "", 3), ("p", "Phosphorus", "", 3), ("k", "Potassium", "", 3)]:
        d = b[k] - a[k]; out.append(f"• {n}: {a[k]} → {b[k]}{u} ({'steady' if abs(d) < dead else 'rising' if d > 0 else 'falling'})")
    return (f"Since {a['ts'][11:19]} (last {len(h)} readings):\n" + "\n".join(out) +
            (f"\nThe best crop changed from {a['crop']} to {b['crop']}." if a["crop"] != b["crop"] else f"\nThe best crop is {b['crop']}, as it was then."))

def _source(s, crop, _):
    src = s["source"]
    if src["mode"] == "google_sheets": return f"The readings come from your connected Google Sheet, checked every {src['interval']} seconds. Weather comes from Open-Meteo."
    return (f"Field readings are simulated, with no hardware. They update every {src['interval']} seconds and drift between real rows of the crop dataset. Weather comes from Open-Meteo. "
            "To use your own values, open the Data Source page and paste a Google Sheets link.")

def _accuracy(s, crop, _):
    m = s["crops"]["model_metrics"]
    return (f"Crops are ranked by a Random Forest trained on the {m['dataset']} dataset ({m['rows']} rows, {m['crops']} crops). It is {m['cv_accuracy_mean'] * 100:.1f}% accurate in 5-fold cross-validation. "
            f"{m['note']} Confirm with a soil test before investing.")

def _rotation(s, crop, _):
    g = PROFILES[crop]["group"]
    if g == "pulse": return f"{crop} is a legume and leaves nitrogen in the soil. Follow it with a nitrogen-hungry crop such as maize, rice or cotton."
    if g == "orchard": return f"{crop} is a long-term crop, so you don't rotate it. Grow legumes such as mung bean or black gram between the rows while the plants are young."
    return f"After {crop}, grow a legume such as chickpea, mung bean or black gram. It restores nitrogen and breaks pest cycles. Avoid growing the same crop family twice in a row."

def _yield(s, crop, _):
    weak = [f"{i['label'] if i['key'] == 'ph' else i['label'].lower()} is {i['status']}" for i in s["soil"]["items"] if i["status"] != "optimal"]
    return (f"To improve {crop} yield, " + (f"first fix what is out of range: {', '.join(weak)}." if weak else "keep the soil as it is; every parameter is in range.") +
            f"\n• Use certified seed or planting material and correct spacing\n• Split nitrogen; planned N:P:K is {s['fertilizer']['ratio']} kg/ha\n"
            f"• Keep moisture at {PROFILES[crop]['moisture'][0]}-{PROFILES[crop]['moisture'][1]}%\n• Control weeds early and scout for pests weekly")

def _text(t): return lambda s, crop, extra: t

HELP = ("I answer from your live field data. You can ask things like:\n• Which crop should I grow?\n• Can I grow rice?\n• How much fertilizer for maize?\n• Should I irrigate today?\n"
        "• Will it rain?\n• How is my soil?\n• How do I control pests in cotton?")
ANSWERS = {
  "greeting": lambda s, c, _: f"Hello! 🌱 Your field is at {s['reading']['temperature']}°C with {s['reading']['moisture']}% soil moisture, and {s['crops']['best']['crop']} is the best match now. What would you like to know?",
  "thanks": _text("You're welcome! Ask me any time. 🌾"), "help": _text(HELP), "crop": _crop, "suit": _suit, "compare": _compare, "why": _why, "fertilizer": _fert, "nutrients": _nutrients,
  "nutrient_role": _role, "irrigation": _irr, "moisture": _one("moisture", "Soil moisture", "%"), "weather": _weather, "rain": _rain,
  "temperature": _one("temperature", "Field temperature", "°C"), "humidity": _one("humidity", "Humidity", "%"), "light": _one("light", "Light intensity", "%"),
  "readings": _readings, "soil": _soil, "ph": _ph, "calendar": _cal, "pest": _pest, "yield": _yield, "rotation": _rotation, "trend": _trend, "source": _source, "accuracy": _accuracy,
  "weed": _text("Keep the field weed-free for the first 30-45 days, when weeds cost the most yield.\n• Hand weed or hoe around day 21 and again around day 40\n• Mulch to block light and save moisture\n"
                "• Use a herbicide only if it is labelled for your crop and stage"),
  "organic": _text("Organic options:\n• Compost or farmyard manure: 5-10 t/ha before sowing\n• Vermicompost: 2-3 t/ha\n• Green manure (sunn hemp, dhaincha): plough in at flowering\n"
                   "• Biofertilizers: Rhizobium for pulses, Azotobacter for cereals\nTo make compost, layer dry leaves with green waste and dung, keep it damp, and turn it every 2 weeks for 2-3 months."),
  "alerts": lambda s, c, _: "\n".join(f"• {a['title']}: {a['message']}" for a in s["alerts"]),
  "report": _text("Open Reports & Analytics and choose PDF report or CSV history. The PDF includes the latest readings, recommendations, alerts and charts."),
  "price": _text("I don't have market prices or government scheme data. For prices, check Agmarknet or your local mandi. For schemes, ask your local agriculture office."),
}
NEXT = {"crop": ["Why this crop?", "Fertilizer advice", "When to harvest?"], "suit": ["Fertilizer dose", "Should I irrigate?", "Suggest a crop"],
        "fertilizer": ["Nutrient status", "Organic options", "Will it rain?"], "irrigation": ["Will it rain?", "Moisture trend", "Any alerts?"],
        "weather": ["Should I irrigate?", "Will it rain?"], "soil": ["Fix pH", "Fertilizer advice", "Crop rotation"]}
DEFAULT_NEXT = ["Suggest a crop", "Fertilizer advice", "Should I irrigate?", "Any alerts?"]

FOLLOW = re.compile(r"(?:(?:and|what about|how about|and for|for) )?crop")
SPLIT = re.compile(r"\b(?:and|also)\b")
UNKNOWN = "I'm not sure what you mean, and I don't want to guess. I can help with farming questions.\n\n"

def reply(question, context, build_state, selected=None, lang="en"):
    """build_state(crop) -> state dict. selected = crop chosen on the website. Returns answer, intent, context, suggestions.
    The question may be typed in English or Kannada; lang ("en" or "kn") decides the language of the answer."""
    if kn.is_kannada(question):
        q = kn.clean(question); crops, masked, on_topic = kn.parse(question, _names)
        understand = lambda text, has_crop: kn.classify(text, has_crop, NEEDS_CROP); follow, split = kn.FOLLOW, kn.SPLIT
    else:
        q = re.sub(r"[^\w\s]", " ", question.lower()).strip().replace("fertilis", "fertiliz")
        crops, masked = find_crops(q); masked, on_topic = fix_typos(masked)
        understand, follow, split = classify, FOLLOW, SPLIT
    answers, following, default_next, sorry = (kn.ANSWERS, kn.NEXT, kn.DEFAULT_NEXT, kn.UNKNOWN + kn.HELP) if lang == "kn" else (ANSWERS, NEXT, DEFAULT_NEXT, UNKNOWN + HELP)
    known = lambda c: c if isinstance(c, str) and c in PROFILES else None
    ctx_crop, selected = known(context.get("crop")), known(selected)
    prev = context.get("intent") if context.get("intent") in ANSWERS.keys() else None
    intent, conf = understand(masked, bool(crops))
    if not on_topic: conf = 0.0
    wanted = [intent]
    if len(crops) > 1 and (intent in ("suit", "crop", "why", "compare") or conf < MIN_CONFIDENCE):
        wanted, conf = ["compare"], 1.0
    elif crops and prev in FOLLOWUP and follow.fullmatch(masked):
        wanted, conf = [prev], 1.0                       # "what about rice?" repeats the previous question for rice
    else:
        parts = [p.strip() for p in split.split(masked) if p.strip()]
        if len(parts) == 2:                              # "fertilizer and water for rice"
            both = [understand(p, bool(crops)) for p in parts]
            if both[0][0] != both[1][0] and all(c >= .45 and i not in ("suit", "greeting", "thanks") for i, c in both):
                wanted, conf = [i for i, _ in both], 1.0
    if conf < MIN_CONFIDENCE:
        if not crops:
            return {"answer": sorry, "intent": "unknown", "confidence": round(conf, 2), "context": {"crop": ctx_crop, "intent": prev}, "suggestions": default_next}
        wanted = ["suit"]
    about_field = wanted[0] in ("crop", "readings", "greeting")    # about the field itself, not the crop discussed before
    state = build_state(crops[0] if crops else selected if about_field else ctx_crop or selected)
    extra = {"crops": crops, "q": q + (" yellow" if "ಹಳದಿ" in q else "")}
    answer = "\n\n".join(answers[i](state, state["crop"], extra) for i in wanted)
    crop = crops[0] if crops else state["crops"]["best"]["crop"] if wanted[0] == "crop" else ctx_crop
    return {"answer": answer, "intent": wanted[0], "confidence": round(min(conf, 1), 2), "context": {"crop": crop, "intent": wanted[0]}, "suggestions": following.get(wanted[0], default_next)}
