"""Kannada for the chatbot: understanding questions typed in Kannada, and writing every answer in Kannada.

chatbot.py decides what is being asked; the intent names here are the same as there.
Kannada adds endings to words (ಭತ್ತ -> ಭತ್ತಕ್ಕೆ), so crops are found by their stem and questions by character similarity."""
import re, unicodedata
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.pipeline import make_union
from models.crop_profiles import PROFILES
from models import crop_model

KN = "ಀ-೿"
TOKEN = rf"[\w{KN}]+"
def is_kannada(text): return bool(re.search(f"[{KN}]", text))

# display name, then the stems it is recognised by
CROPS = {
  "Rice": ("ಭತ್ತ", "ಭತ್ತ,ಅಕ್ಕಿ"), "Maize": ("ಮೆಕ್ಕೆಜೋಳ", "ಮೆಕ್ಕೆಜೋಳ,ಮೆಕ್ಕೆ ಜೋಳ,ಗೋವಿನಜೋಳ,ಗೋವಿನ ಜೋಳ,ಮುಸುಕಿನ ಜೋಳ,ಮುಸುಕಿನಜೋಳ"), "Chickpea": ("ಕಡಲೆ", "ಕಡಲೆ"),
  "Kidney Beans": ("ರಾಜ್ಮಾ", "ರಾಜ್ಮಾ,ರಾಜ್‌ಮಾ,ಕಿಡ್ನಿ ಬೀನ್ಸ್"), "Pigeon Peas": ("ತೊಗರಿ", "ತೊಗರಿ"), "Moth Beans": ("ಮಡಕೆ ಕಾಳು", "ಮಡಕೆ ಕಾಳ,ಮಡಕೆಕಾಳ"),
  "Mung Bean": ("ಹೆಸರು ಕಾಳು", "ಹೆಸರು ಕಾಳ,ಹೆಸರುಕಾಳ,ಹೆಸರು ಬೇಳೆ,ಹೆಸರುಬೇಳೆ"), "Black Gram": ("ಉದ್ದು", "ಉದ್ದು,ಉದ್ದಿನ,ಉದ್ದಿಗೆ"), "Lentil": ("ಮಸೂರ", "ಮಸೂರ"),
  "Pomegranate": ("ದಾಳಿಂಬೆ", "ದಾಳಿಂಬೆ"), "Banana": ("ಬಾಳೆ", "ಬಾಳೆ"), "Mango": ("ಮಾವು", "ಮಾವು,ಮಾವಿನ,ಮಾವಿಗೆ"), "Grapes": ("ದ್ರಾಕ್ಷಿ", "ದ್ರಾಕ್ಷಿ"),
  "Watermelon": ("ಕಲ್ಲಂಗಡಿ", "ಕಲ್ಲಂಗಡಿ"), "Muskmelon": ("ಕರಬೂಜ", "ಕರಬೂಜ,ಖರ್ಬೂಜ,ಕರ್ಬೂಜ"), "Apple": ("ಸೇಬು", "ಸೇಬು,ಸೇಬಿ"), "Orange": ("ಕಿತ್ತಳೆ", "ಕಿತ್ತಳೆ"),
  "Papaya": ("ಪಪ್ಪಾಯಿ", "ಪಪ್ಪಾಯ,ಪರಂಗಿ"), "Coconut": ("ತೆಂಗು", "ತೆಂಗ"), "Cotton": ("ಹತ್ತಿ", "ಹತ್ತಿ(?!ರ)"), "Jute": ("ಸೆಣಬು", "ಸೆಣಬ"), "Coffee": ("ಕಾಫಿ", "ಕಾಫಿ"),
  "Ragi": ("ರಾಗಿ", "ರಾಗಿ"), "Groundnut": ("ಕಡಲೆಕಾಯಿ", "ಕಡಲೆಕಾಯಿ,ಕಡಲೇಕಾಯಿ,ಶೇಂಗಾ,ನೆಲಗಡಲೆ"), "Millets": ("ಸಿರಿಧಾನ್ಯ", "ಸಿರಿಧಾನ್ಯ,ಸಜ್ಜೆ,ಜೋಳ"), "Sugarcane": ("ಕಬ್ಬು", "ಕಬ್ಬು,ಕಬ್ಬಿನ,ಕಬ್ಬಿಗೆ"),
  "Tomato": ("ಟೊಮೆಟೊ", "ಟೊಮೆಟೊ,ಟೊಮೆಟೋ,ಟೊಮೇಟೊ,ಟೊಮ್ಯಾಟೊ,ಟೊಮ್ಯಾಟೋ,ಟೊಮಾಟೊ"),
}
def name(crop): return CROPS[crop][0]

INTENTS = {
  "greeting": ["ನಮಸ್ಕಾರ", "ನಮಸ್ತೆ", "ಹಲೋ", "ಹಾಯ್", "ಶುಭೋದಯ", "ಹೇಗಿದ್ದೀರಿ"],
  "thanks": ["ಧನ್ಯವಾದ", "ಧನ್ಯವಾದಗಳು", "ತುಂಬಾ ಧನ್ಯವಾದ", "ಥ್ಯಾಂಕ್ಸ್"],
  "help": ["ಸಹಾಯ", "ಸಹಾಯ ಮಾಡಿ", "ನೀವು ಏನು ಮಾಡಬಹುದು", "ನೀವು ಯಾರು", "ನಾನು ಏನು ಕೇಳಬಹುದು"],
  "crop": ["ಯಾವ ಬೆಳೆ ಬೆಳೆಯಬೇಕು", "ಯಾವ ಬೆಳೆ ಸೂಕ್ತ", "ಬೆಳೆ ಸಲಹೆ", "ಉತ್ತಮ ಬೆಳೆ ಯಾವುದು", "ನನ್ನ ಹೊಲಕ್ಕೆ ಯಾವ ಬೆಳೆ ಒಳ್ಳೆಯದು", "ಈಗ ಏನು ಬೆಳೆಯಬಹುದು", "ಬೆಳೆ ಶಿಫಾರಸು", "ಯಾವ ಬೆಳೆ ಹಾಕಬೇಕು", "ಈ ಮಣ್ಣಿಗೆ ಯಾವ ಬೆಳೆ"],
  "suit": ["crop", "crop ಬೆಳೆಯಬಹುದೇ", "crop ಬೆಳೆಯಬಹುದಾ", "crop ಸೂಕ್ತವೇ", "crop ಬಗ್ಗೆ ಹೇಳಿ", "crop ಬೆಳೆಯುವುದು ಹೇಗೆ", "ನಾನು crop ಬೆಳೆಯಬೇಕು", "crop ನನ್ನ ಹೊಲಕ್ಕೆ ಸೂಕ್ತವೇ", "crop ಹಾಕಬಹುದೇ", "crop ಕೃಷಿ", "crop ಬೆಳೆ"],
  "compare": ["crop ಅಥವಾ crop", "crop ಮತ್ತು crop ಯಾವುದು ಉತ್ತಮ", "crop ಮತ್ತು crop ಹೋಲಿಸಿ"],
  "why": ["ಏಕೆ", "ಯಾಕೆ", "ಏಕೆ ಈ ಬೆಳೆ", "ಈ ಬೆಳೆ ಏಕೆ", "ಯಾಕೆ ಈ ಬೆಳೆ", "crop ಏಕೆ", "ಕಾರಣ ಏನು", "ಶಿಫಾರಸಿಗೆ ಕಾರಣ"],
  "fertilizer": ["ಗೊಬ್ಬರ ಸಲಹೆ", "ಯಾವ ಗೊಬ್ಬರ ಹಾಕಬೇಕು", "ಎಷ್ಟು ಗೊಬ್ಬರ ಹಾಕಬೇಕು", "crop ಗೊಬ್ಬರ", "crop ಎಷ್ಟು ಗೊಬ್ಬರ ಬೇಕು", "ಯೂರಿಯಾ ಎಷ್ಟು ಹಾಕಬೇಕು", "ಡಿಎಪಿ ಎಷ್ಟು", "ರಸಗೊಬ್ಬರ ಪ್ರಮಾಣ", "ಗೊಬ್ಬರ ಯಾವಾಗ ಹಾಕಬೇಕು", "ಗೊಬ್ಬರ"],
  "nutrients": ["ಪೋಷಕಾಂಶ ಮಟ್ಟ", "ಸಾರಜನಕ ಎಷ್ಟಿದೆ", "ರಂಜಕ ಎಷ್ಟಿದೆ", "ಪೊಟ್ಯಾಷ್ ಎಷ್ಟಿದೆ", "ಪೊಟ್ಯಾಸಿಯಂ ಮಟ್ಟ", "npk ಎಷ್ಟಿದೆ", "ಸಾರಜನಕ ಕಡಿಮೆ ಇದೆಯೇ", "ಪೋಷಕಾಂಶ ಕೊರತೆ"],
  "nutrient_role": ["ಸಾರಜನಕದ ಉಪಯೋಗ ಏನು", "ರಂಜಕ ಏಕೆ ಬೇಕು", "ಪೊಟ್ಯಾಷ್ ಉಪಯೋಗ", "npk ಎಂದರೇನು", "ಪೋಷಕಾಂಶಗಳ ಪಾತ್ರ"],
  "irrigation": ["ನೀರಾವರಿ ಸಲಹೆ", "ಇಂದು ನೀರು ಹಾಕಬೇಕೇ", "ನೀರು ಹಾಕಬೇಕಾ", "ಎಷ್ಟು ನೀರು ಹಾಕಬೇಕು", "ಯಾವಾಗ ನೀರು ಹಾಯಿಸಬೇಕು", "ನೀರು ಕೊಡಬೇಕೇ", "crop ಎಷ್ಟು ನೀರು ಬೇಕು", "ಹನಿ ನೀರಾವರಿ", "ನೀರಾವರಿ ಬೇಕೇ", "ನೀರು"],
  "moisture": ["ಮಣ್ಣಿನ ತೇವಾಂಶ", "ತೇವಾಂಶ ಎಷ್ಟಿದೆ", "ಮಣ್ಣು ಒಣಗಿದೆಯೇ", "ಮಣ್ಣಿನ ತೇವ ಎಷ್ಟು"],
  "weather": ["ಹವಾಮಾನ ಹೇಗಿದೆ", "ಇಂದಿನ ಹವಾಮಾನ", "ನಾಳೆಯ ಹವಾಮಾನ", "ಹವಾಮಾನ ಮುನ್ಸೂಚನೆ", "ಈ ವಾರದ ಹವಾಮಾನ", "ಗಾಳಿಯ ವೇಗ"],
  "rain": ["ಮಳೆ ಬರುತ್ತದೆಯೇ", "ನಾಳೆ ಮಳೆ ಬರುತ್ತಾ", "ಮಳೆ ಯಾವಾಗ ಬರುತ್ತದೆ", "ಎಷ್ಟು ಮಳೆ", "ಮಳೆ ಮುನ್ಸೂಚನೆ", "ಮಳೆ"],
  "temperature": ["ತಾಪಮಾನ ಎಷ್ಟಿದೆ", "ಈಗಿನ ತಾಪಮಾನ", "ಉಷ್ಣಾಂಶ ಎಷ್ಟು", "ತುಂಬಾ ಬಿಸಿ ಇದೆಯೇ"],
  "humidity": ["ಗಾಳಿಯ ಆರ್ದ್ರತೆ", "ಆರ್ದ್ರತೆ ಎಷ್ಟಿದೆ", "ಗಾಳಿಯ ತೇವಾಂಶ"],
  "light": ["ಬೆಳಕಿನ ತೀವ್ರತೆ", "ಬೆಳಕು ಎಷ್ಟಿದೆ", "ಸೂರ್ಯನ ಬೆಳಕು"],
  "readings": ["ಹೊಲದ ಸ್ಥಿತಿ", "ಈಗಿನ ಮಾಹಿತಿ", "ಎಲ್ಲಾ ಮೌಲ್ಯಗಳು", "ನನ್ನ ಹೊಲ ಹೇಗಿದೆ", "ಇತ್ತೀಚಿನ ಮಾಹಿತಿ ತೋರಿಸಿ", "ಹೊಲದ ಸಾರಾಂಶ"],
  "soil": ["ಮಣ್ಣಿನ ಆರೋಗ್ಯ", "ಮಣ್ಣು ಹೇಗಿದೆ", "ನನ್ನ ಮಣ್ಣು ಚೆನ್ನಾಗಿದೆಯೇ", "ಮಣ್ಣಿನ ಗುಣಮಟ್ಟ", "ಮಣ್ಣಿನ ಫಲವತ್ತತೆ ಹೆಚ್ಚಿಸುವುದು ಹೇಗೆ"],
  "ph": ["ಮಣ್ಣಿನ ph", "ph ಎಷ್ಟಿದೆ", "ಪಿಎಚ್ ಎಷ್ಟಿದೆ", "ಮಣ್ಣಿನ ಪಿಎಚ್", "ಪಿಹೆಚ್", "ಆಮ್ಲೀಯ ಮಣ್ಣು", "ಮಣ್ಣು ಆಮ್ಲೀಯವೇ", "ಕ್ಷಾರೀಯ ಮಣ್ಣು", "ಸುಣ್ಣ ಹಾಕಬೇಕೇ", "ಪಿಎಚ್ ಸರಿಪಡಿಸುವುದು ಹೇಗೆ"],
  "calendar": ["ಕೊಯ್ಲು ಯಾವಾಗ", "ಯಾವಾಗ ಕೊಯ್ಲು ಮಾಡಬೇಕು", "crop ಎಷ್ಟು ದಿನ ಬೇಕು", "ಬಿತ್ತನೆ ಯಾವಾಗ", "ಯಾವಾಗ ಬಿತ್ತಬೇಕು", "ಕೃಷಿ ಕ್ಯಾಲೆಂಡರ್", "ಬೆಳೆ ಅವಧಿ", "ಕಟಾವು ಯಾವಾಗ"],
  "pest": ["ಕೀಟ ನಿಯಂತ್ರಣ", "ಕೀಟಗಳನ್ನು ನಿಯಂತ್ರಿಸುವುದು ಹೇಗೆ", "crop ಕೀಟ", "ಹುಳು ಕಾಟ", "ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತಿವೆ", "ಹಳದಿ ಎಲೆ", "ಎಲೆಗಳ ಮೇಲೆ ಚುಕ್ಕೆ", "crop ರೋಗ", "ರೋಗ ತಡೆಯುವುದು ಹೇಗೆ", "ಕೀಟನಾಶಕ", "ಔಷಧ ಯಾವಾಗ ಸಿಂಪಡಿಸಬೇಕು"],
  "weed": ["ಕಳೆ", "ಕಳೆ ನಿಯಂತ್ರಣ", "ಕಳೆ ತೆಗೆಯಲು ಏನು ಮಾಡಬೇಕು", "ಕಳೆ ತೆಗೆಯುವುದು ಹೇಗೆ", "ಕಳೆನಾಶಕ", "ತುಂಬಾ ಕಳೆ ಇದೆ"],
  "organic": ["ಸಾವಯವ ಕೃಷಿ", "ಸಾವಯವ ಗೊಬ್ಬರ", "ಕಾಂಪೋಸ್ಟ್ ಮಾಡುವುದು ಹೇಗೆ", "ಎರೆಹುಳು ಗೊಬ್ಬರ", "ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ", "ಹಸಿರೆಲೆ ಗೊಬ್ಬರ", "ಜೈವಿಕ ಗೊಬ್ಬರ"],
  "yield": ["ಇಳುವರಿ ಹೆಚ್ಚಿಸುವುದು ಹೇಗೆ", "ಹೆಚ್ಚು ಇಳುವರಿ", "ಇಳುವರಿ ಕಡಿಮೆ ಇದೆ", "ಹೆಚ್ಚು ಲಾಭ ಪಡೆಯುವುದು ಹೇಗೆ"],
  "rotation": ["ಬೆಳೆ ಪರಿವರ್ತನೆ", "ಬೆಳೆ ಸರದಿ", "crop ನಂತರ ಯಾವ ಬೆಳೆ", "ಮುಂದಿನ ಬೆಳೆ ಯಾವುದು", "ಮಿಶ್ರ ಬೆಳೆ", "ಅಂತರ ಬೆಳೆ"],
  "alerts": ["ಎಚ್ಚರಿಕೆಗಳು ಇವೆಯೇ", "ಎಚ್ಚರಿಕೆ ತೋರಿಸಿ", "ಏನಾದರೂ ಸಮಸ್ಯೆ ಇದೆಯೇ", "ಹೊಲದಲ್ಲಿ ಸಮಸ್ಯೆ", "ಅಪಾಯ ಇದೆಯೇ"],
  "trend": ["ಏನು ಬದಲಾಗಿದೆ", "ತೇವಾಂಶ ಬದಲಾವಣೆ", "ಹಿಂದಿನ ಮಾಹಿತಿ", "ತಾಪಮಾನ ಹೆಚ್ಚುತ್ತಿದೆಯೇ", "ತೇವಾಂಶ ಕಡಿಮೆಯಾಗುತ್ತಿದೆಯೇ", "ಬದಲಾವಣೆ ತೋರಿಸಿ"],
  "report": ["ವರದಿ ಡೌನ್‌ಲೋಡ್", "ವರದಿ ಪಡೆಯುವುದು ಹೇಗೆ", "ವರದಿ ಬೇಕು", "pdf ವರದಿ"],
  "source": ["ಮಾಹಿತಿ ಎಲ್ಲಿಂದ ಬರುತ್ತದೆ", "ಇದು ನಿಜವಾದ ಮಾಹಿತಿಯೇ", "ಗೂಗಲ್ ಶೀಟ್", "google sheet ಜೋಡಿಸುವುದು ಹೇಗೆ", "ಸೆನ್ಸರ್ ಇದೆಯೇ"],
  "accuracy": ["ಎಷ್ಟು ನಿಖರ", "ನಿಖರತೆ ಎಷ್ಟು", "ಯಾವ ಮಾದರಿ ಬಳಸಲಾಗಿದೆ", "ಶಿಫಾರಸನ್ನು ನಂಬಬಹುದೇ"],
  "price": ["ಮಾರುಕಟ್ಟೆ ಬೆಲೆ", "crop ಬೆಲೆ ಎಷ್ಟು", "crop ದರ", "ಸರ್ಕಾರಿ ಯೋಜನೆ", "ಸಾಲ", "ಸಬ್ಸಿಡಿ", "ಬೆಂಬಲ ಬೆಲೆ"],
}

# ---------- understanding ----------
def clean(text):
    text = unicodedata.normalize("NFC", text.lower()).replace("‌", "").replace("‍", "")
    return " ".join(re.findall(TOKEN, text))

_examples = [(clean(q), i) for i, qs in INTENTS.items() for q in qs]
_vec = make_union(TfidfVectorizer(token_pattern=TOKEN, ngram_range=(1, 2), sublinear_tf=True), TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5), sublinear_tf=True))
_matrix = _vec.fit_transform([q for q, _ in _examples]).tocsr()
_stems = {s.replace("‌", ""): c for c, (_, stems) in CROPS.items() for s in stems.split(",")}
# longest stem first (ಕಡಲೆಕಾಯಿ before ಕಡಲೆ), then any ending
_finders = [(re.compile(rf"(?<![{KN}]){s}[{KN}]*"), c) for s, c in sorted(_stems.items(), key=lambda t: -len(t[0]))]
_STOP = set("ಏನು ಯಾವ ಯಾವುದು ಯಾರು ಎಷ್ಟು ಎಷ್ಟಿದೆ ಹೇಗೆ ಹೇಗಿದೆ ಯಾವಾಗ ಎಲ್ಲಿ ಎಲ್ಲಿಂದ ನಾನು ನನ್ನ ನನಗೆ ನೀವು ನಿಮ್ಮ ಈ ಆ ಇದು ಅದು ಈಗ ಇಂದು ನಾಳೆ ಇದೆ ಇದೆಯೇ ಇವೆಯೇ ಮತ್ತು ಅಥವಾ ಬೇಕು ಬೇಕೇ ಮಾಡಿ ಮಾಡಬೇಕು ಮಾಡುವುದು ಮಾಡಬಹುದು ಹೇಳಿ ತೋರಿಸಿ ಬಗ್ಗೆ ತುಂಬಾ ಹೆಚ್ಚು "
            "ಎಲ್ಲಾ ಏನಾದರೂ ಮೇಲೆ ನಂತರ ಇತ್ತೀಚಿನ ಹಿಂದಿನ ಮುಂದಿನ ಬರುತ್ತದೆ ಬರುತ್ತದೆಯೇ ಬರುತ್ತಾ ಉತ್ತಮ ಒಳ್ಳೆಯದು ಪಡೆಯುವುದು ಕೇಳಬಹುದು ಏಕೆ ಯಾಕೆ".split())
_known = {w for q, _ in _examples for w in q.split()} - _STOP

def _familiar(w):
    """True when w is a farming word we know, allowing for a different Kannada ending."""
    if w in _known: return True
    for k in _known:
        n = 0
        for a, b in zip(w, k):
            if a != b: break
            n += 1
        if n >= 4 and n >= .6 * len(k): return True
    return False

def parse(question, english_names):
    """-> (crops, question with crop names replaced by 'crop', whether it is about farming)"""
    text = clean(question); hits = []
    def take(crop):
        def f(m):
            hits.append((m.start(), crop)); return " crop "
        return f
    for rx, crop in _finders: text = rx.sub(take(crop), text)
    for m in re.finditer(r"[a-z]+", text):
        if m.group() in english_names: hits.append((m.start(), english_names[m.group()]))
    text = " ".join("crop" if w in english_names else w for w in text.split())
    crops = list(dict.fromkeys(c for _, c in sorted(hits, key=lambda t: t[0])))
    content = [w for w in text.split() if w not in _STOP]
    return crops, text, not content or any(_familiar(w) for w in content)

def classify(masked, has_crop, needs_crop):
    sims = (_matrix @ _vec.transform([masked]).T).toarray().ravel() / 2; best, score = None, 0.0
    for (_, i), s in zip(_examples, sims):
        if i in needs_crop and not has_crop: continue
        if s > score: best, score = i, float(s)
    return best, score

FOLLOW = re.compile(r"(ಮತ್ತು |ಹಾಗಾದರೆ )?crop( ಬೆಳೆ| ಬೆಳೆಗೆ)?( ಹೇಗೆ| ಬಗ್ಗೆ| ಆದರೆ| ಏನು)?")
SPLIT = re.compile(r"(?:^|\s)(?:ಮತ್ತು|ಹಾಗೂ)(?=\s|$)")

# ---------- words for values the rest of the app produces in English ----------
LABEL = {"rainfall": ("ಮಳೆ", " ಮಿ.ಮೀ"), "humidity": ("ಗಾಳಿಯ ಆರ್ದ್ರತೆ", "%"), "k": ("ಪೊಟ್ಯಾಷ್", " ಕೆಜಿ/ಹೆ"), "p": ("ರಂಜಕ", " ಕೆಜಿ/ಹೆ"), "n": ("ಸಾರಜನಕ", " ಕೆಜಿ/ಹೆ"),
         "temperature": ("ತಾಪಮಾನ", "°C"), "ph": ("ಮಣ್ಣಿನ pH", ""), "moisture": ("ಮಣ್ಣಿನ ತೇವಾಂಶ", "%"), "light": ("ಬೆಳಕಿನ ತೀವ್ರತೆ", "%")}
STATUS = {"low": "ಕಡಿಮೆ", "high": "ಹೆಚ್ಚು", "optimal": "ಸರಿಯಾಗಿದೆ"}
GRADE = {"Good": "ಉತ್ತಮ", "Fair": "ಸಾಧಾರಣ", "Needs attention": "ಗಮನ ಬೇಕು"}
SKY = {"Clear sky": "ತಿಳಿ ಆಕಾಶ", "Mainly clear": "ಬಹುತೇಕ ತಿಳಿ ಆಕಾಶ", "Partly cloudy": "ಭಾಗಶಃ ಮೋಡ", "Overcast": "ಮೋಡ ಕವಿದ ವಾತಾವರಣ", "Fog": "ಮಂಜು", "Light drizzle": "ಹಗುರ ತುಂತುರು ಮಳೆ", "Drizzle": "ತುಂತುರು ಮಳೆ",
       "Light rain": "ಹಗುರ ಮಳೆ", "Rain": "ಮಳೆ", "Heavy rain": "ಭಾರಿ ಮಳೆ", "Showers": "ಮಳೆಯ ಸುರಿತ", "Heavy showers": "ಭಾರಿ ಮಳೆಯ ಸುರಿತ", "Thunderstorm": "ಗುಡುಗು ಸಹಿತ ಮಳೆ", "Unsettled": "ಅಸ್ಥಿರ ಹವಾಮಾನ"}
WATER = {"Excess moisture": "ತೇವಾಂಶ ಅತಿಯಾಗಿದೆ. ನೀರು ಹಾಕಬೇಡಿ; ನೀರು ಹರಿದು ಹೋಗುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ.", "Moisture adequate": "ತೇವಾಂಶ ಸಾಕಷ್ಟಿದೆ. ಈಗ ನೀರು ಹಾಕುವ ಅಗತ್ಯವಿಲ್ಲ.",
         "Rain expected": "ತೇವಾಂಶ ಕಡಿಮೆ ಇದೆ, ಆದರೆ ಮಳೆ ನಿರೀಕ್ಷೆ ಇದೆ. ಮಳೆಯ ನಂತರ ಮತ್ತೆ ಪರೀಕ್ಷಿಸಿ.", "Irrigation needed": "ನೀರು ಹಾಕಬೇಕು."}
PRODUCT = {"DAP": "ಡಿಎಪಿ", "Urea": "ಯೂರಿಯಾ", "MOP (potash)": "ಪೊಟ್ಯಾಷ್ (MOP)"}
WHEN = {"All at sowing": "ಪೂರ್ತಿ ಬಿತ್ತನೆ ಸಮಯದಲ್ಲಿ", "Half at sowing, half as top-dressing": "ಅರ್ಧ ಬಿತ್ತನೆ ಸಮಯದಲ್ಲಿ, ಅರ್ಧ ಮೇಲುಗೊಬ್ಬರವಾಗಿ"}
OFFLINE = "\n(ನೇರ ಹವಾಮಾನ ಮಾಹಿತಿ ಸಿಗುತ್ತಿಲ್ಲ; ಇದು ಇತ್ತೀಚಿನದಲ್ಲ.)"

def _range(lo, hi, u=""): return f"{lo:g}-{hi:g}{u}"
def _fits(crop, reading):
    out = []
    for x in crop_model.explain(crop, reading):
        label, u = LABEL[x["key"]]; lo, hi = x["range"]
        out.append((x["ok"], f"{label} {x['value']:g}{u}: " + ("ಸರಿಯಾಗಿದೆ" if x["ok"] else STATUS["low" if x["value"] < lo else "high"]) + f" (ಬೇಕಾದದ್ದು {_range(lo, hi, u)})"))
    return out
def _score(s, crop): return next((c for c in s["crops"]["all"] if c["crop"] == crop), None)

def _tip(w):
    """Same thresholds as weather.weather_advice."""
    if w["rain_next_24h"] >= 10: return "ಭಾರಿ ಮಳೆ ನಿರೀಕ್ಷೆ ಇದೆ. ನೀರು ಹಾಕುವುದು, ಸಿಂಪಡಣೆ ಮತ್ತು ಗೊಬ್ಬರ ಹಾಕುವುದನ್ನು ಮುಂದೂಡಿ."
    if w["rain_next_24h"] >= 2: return "ಹಗುರ ಮಳೆ ನಿರೀಕ್ಷೆ ಇದೆ. ಇಂದು ಕಡಿಮೆ ನೀರು ಹಾಕಿ."
    if w["current"]["temperature"] >= 35: return "ಬಿಸಿಲು ಹೆಚ್ಚಿದೆ. ಬೆಳಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ನೀರು ಹಾಕಿ."
    if sum(d["rain"] for d in w["daily"]) < 5: return "ಈ ವಾರ ಮಳೆ ಕಡಿಮೆ. ನೀರಾವರಿಯನ್ನು ಮೊದಲೇ ಯೋಜಿಸಿ."
    return "ಹವಾಮಾನ ಸ್ಥಿರವಾಗಿದೆ. ಎಂದಿನಂತೆ ಗಮನಿಸುತ್ತಿರಿ."

ALERTS = {
  "Google Sheet not updating": lambda r, w, p: "Google Sheet ಓದಲು ಆಗುತ್ತಿಲ್ಲ. ಕೊನೆಯ ಮೌಲ್ಯಗಳನ್ನು ತೋರಿಸಲಾಗುತ್ತಿದೆ.",
  "Very low soil moisture": lambda r, w, p: f"ಮಣ್ಣಿನ ತೇವಾಂಶ ತುಂಬಾ ಕಡಿಮೆ: {r['moisture']}% (ಬೇಕಾದದ್ದು {_range(*p['moisture'])}%). ಮಳೆ ಇಲ್ಲದಿದ್ದರೆ ಬೇಗ ನೀರು ಹಾಕಿ.",
  "Low soil moisture": lambda r, w, p: f"ಮಣ್ಣಿನ ತೇವಾಂಶ ಕಡಿಮೆ: {r['moisture']}% (ಬೇಕಾದದ್ದು {_range(*p['moisture'])}%). ನೀರು ಹಾಕಲು ಯೋಜಿಸಿ.",
  "Waterlogging risk": lambda r, w, p: f"ನೀರು ನಿಲ್ಲುವ ಅಪಾಯ: ತೇವಾಂಶ {r['moisture']}%. ನೀರು ಹರಿದು ಹೋಗುವಂತೆ ನೋಡಿಕೊಳ್ಳಿ.",
  "Abnormal soil pH": lambda r, w, p: f"ಮಣ್ಣಿನ pH {r['ph']}. ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ 5.5-7.8 ಸೂಕ್ತ.",
  "Low nitrogen": lambda r, w, p: f"ಸಾರಜನಕ ಕಡಿಮೆ: {r['n']} ಕೆಜಿ/ಹೆ (ಕನಿಷ್ಠ {p['n'][0]:g} ಬೇಕು).",
  "Low phosphorus": lambda r, w, p: f"ರಂಜಕ ಕಡಿಮೆ: {r['p']} ಕೆಜಿ/ಹೆ (ಕನಿಷ್ಠ {p['p'][0]:g} ಬೇಕು).",
  "Low potassium": lambda r, w, p: f"ಪೊಟ್ಯಾಷ್ ಕಡಿಮೆ: {r['k']} ಕೆಜಿ/ಹೆ (ಕನಿಷ್ಠ {p['k'][0]:g} ಬೇಕು).",
  "Heat stress": lambda r, w, p: f"ಬಿಸಿಲಿನ ಒತ್ತಡ: ತಾಪಮಾನ {r['temperature']}°C.",
  "Cold stress": lambda r, w, p: f"ಚಳಿಯ ಒತ್ತಡ: ತಾಪಮಾನ {r['temperature']}°C.",
  "Heavy rain expected": lambda r, w, p: f"ಮುಂದಿನ 24 ಗಂಟೆಗಳಲ್ಲಿ ಸುಮಾರು {w['rain_next_24h']} ಮಿ.ಮೀ ಮಳೆ ನಿರೀಕ್ಷೆ ಇದೆ.",
  "Weather offline": lambda r, w, p: "ನೇರ ಹವಾಮಾನ ಮಾಹಿತಿ ಸಿಗುತ್ತಿಲ್ಲ.",
  "All clear": lambda r, w, p: "ಯಾವುದೇ ಎಚ್ಚರಿಕೆ ಇಲ್ಲ. ಎಲ್ಲವೂ ಸರಿಯಾಗಿದೆ.",
}

# ---------- answers: each takes (state, crop, extra), like chatbot.ANSWERS ----------
def _crop(s, crop, _):
    b = s["crops"]["best"]; alts = ", ".join(f"{name(a['crop'])} ({a['score']}%)" for a in s["crops"]["alternatives"][:3])
    return f"{b['icon']} ಈಗ ನಿಮ್ಮ ಹೊಲಕ್ಕೆ ಅತ್ಯುತ್ತಮ ಬೆಳೆ: {name(b['crop'])}. ಸೂಕ್ತತೆ {b['score']}%.\n• " + "\n• ".join(t for _, t in _fits(b["crop"], s["reading"])[:3]) + f"\nನಂತರದ ಆಯ್ಕೆಗಳು: {alts}."

def _suit(s, crop, _):
    p = PROFILES[crop]; fits = _fits(crop, s["reading"]); bad = [t for ok, t in fits if not ok]; sc = _score(s, crop); best = s["crops"]["best"]
    if sc:
        verdict = "ಚೆನ್ನಾಗಿ ಹೊಂದುತ್ತದೆ" if sc["score"] >= 70 else "ಬೆಳೆಯಬಹುದು, ಆದರೆ ಅಷ್ಟು ಸೂಕ್ತವಲ್ಲ" if sc["score"] >= 45 else "ಸೂಕ್ತವಲ್ಲ"
        head = f"{p['icon']} {name(crop)}: ಈಗಿನ ಪರಿಸ್ಥಿತಿಗೆ {verdict}. ಸೂಕ್ತತೆ {sc['score']}%, {len(s['crops']['all'])} ಬೆಳೆಗಳಲ್ಲಿ {[c['crop'] for c in s['crops']['all']].index(crop) + 1}ನೇ ಸ್ಥಾನ."
    else:
        head = f"{p['icon']} {name(crop)}: ಈ ಬೆಳೆ ಮಾದರಿಯ ತರಬೇತಿ ಮಾಹಿತಿಯಲ್ಲಿ ಇಲ್ಲ, ಆದ್ದರಿಂದ ಅಂಕ ನೀಡಲು ಆಗುವುದಿಲ್ಲ. {len(fits)} ಅಂಶಗಳಲ್ಲಿ {len(fits) - len(bad)} ಹೊಂದುತ್ತವೆ."
    body = "\nಹೊಂದದ ಅಂಶಗಳು:\n• " + "\n• ".join(bad[:4]) if bad else "\nಎಲ್ಲಾ ಅಂಶಗಳೂ ಸರಿಯಾಗಿವೆ."
    tail = f"\nಮಣ್ಣಿನ ತೇವಾಂಶ {_range(*p['moisture'])}% ಇರಬೇಕು. ಅವಧಿ: " + ("ಹೂಬಿಟ್ಟ ನಂತರ " if p["group"] == "orchard" else "") + f"ಸುಮಾರು {p['days']} ದಿನ."
    return head + body + tail + (f"\nಈಗ ಉತ್ತಮ ಆಯ್ಕೆ: {name(best['crop'])} ({best['score']}%)." if best["crop"] != crop and (not sc or sc["score"] < 70) else "")

def _compare(s, crop, extra):
    if len(extra["crops"]) < 2: return _suit(s, crop, extra)
    rows = [(c, _score(s, c)) for c in extra["crops"][:3]]
    lines = [f"{PROFILES[c]['icon']} {name(c)}: " + (f"ಸೂಕ್ತತೆ {x['score']}%" if x else "ಮಾದರಿಯಲ್ಲಿ ಅಂಕ ಇಲ್ಲ") + f", ಸುಮಾರು {PROFILES[c]['days']} ದಿನ, ತೇವಾಂಶ {_range(*PROFILES[c]['moisture'])}%" for c, x in rows]
    scored = sorted(((c, x["score"]) for c, x in rows if x), key=lambda t: -t[1]); best = s["crops"]["best"]
    if len(scored) > 1:
        lines.append("ಎರಡೂ ಸಮಾನವಾಗಿವೆ." if scored[0][1] == scored[1][1] else f"ಈಗಿನ ಹೊಲಕ್ಕೆ ಹೆಚ್ಚು ಸೂಕ್ತ: {name(scored[0][0])}.")
        if scored[0][1] < 45: lines.append(f"ಆದರೆ ಯಾವುದೂ ಅಷ್ಟು ಚೆನ್ನಾಗಿ ಹೊಂದುವುದಿಲ್ಲ. ಉತ್ತಮ ಆಯ್ಕೆ: {name(best['crop'])} ({best['score']}%).")
    return "\n".join(lines)

def _why(s, crop, extra):
    sc = _score(s, crop)
    if not sc: return _suit(s, crop, extra)
    return f"{name(crop)} ಬೆಳೆಯ ಸೂಕ್ತತೆ {sc['score']}%. ಇದು AI ಮಾದರಿಯ ಸಂಭವನೀಯತೆ ({sc['model']}%) ಮತ್ತು ಬೆಳೆಯ ಅಗತ್ಯಗಳಿಗೆ ಹೊಂದಾಣಿಕೆ ({sc['fit']}%) ಇವುಗಳ ಸರಾಸರಿ.\n• " + "\n• ".join(t for _, t in _fits(crop, s["reading"]))

def _fert(s, crop, _):
    f = s["fertilizer"]; rain = s["weather"]["rain_next_24h"]
    low, high = ([LABEL[n["key"]][0] for n in f["nutrients"] if n["status"] == st] for st in ("low", "high"))
    out = [f"{name(crop)} ಬೆಳೆಗೆ N:P:K {f['ratio']} ಕೆಜಿ/ಹೆಕ್ಟೇರ್ ಹಾಕಿ:"] + [f"• {PRODUCT[p['name']]}: {p['kg_ha']} ಕೆಜಿ/ಹೆ. {WHEN[p['when']]}" for p in f["products"]]
    if low: out.append(f"ಮಣ್ಣಿನಲ್ಲಿ ಕಡಿಮೆ ಇರುವುದು: {', '.join(low)}. ಪ್ರಮಾಣವನ್ನು 25% ಹೆಚ್ಚಿಸಲಾಗಿದೆ.")
    if high: out.append(f"ಮಣ್ಣಿನಲ್ಲಿ ಹೆಚ್ಚು ಇರುವುದು: {', '.join(high)}. ಪ್ರಮಾಣವನ್ನು ಅರ್ಧಕ್ಕೆ ಇಳಿಸಲಾಗಿದೆ.")
    if rain >= 10: out.append(f"24 ಗಂಟೆಗಳಲ್ಲಿ {rain} ಮಿ.ಮೀ ಮಳೆ ನಿರೀಕ್ಷೆ ಇದೆ. ಮಳೆಯ ನಂತರ ಗೊಬ್ಬರ ಹಾಕಿ.")
    return "\n".join(out + ["ಗೊಬ್ಬರ ಕೊಳ್ಳುವ ಮೊದಲು ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ."])

def _item(i): return f"• {LABEL[i['key']][0]}: {i['value']}{LABEL[i['key']][1]}, {STATUS[i['status']]} (ಬೇಕಾದದ್ದು {_range(*i['range'])})"
def _nutrients(s, crop, _): return f"{name(crop)} ಬೆಳೆಗೆ ಹೋಲಿಸಿದರೆ ಮಣ್ಣಿನ ಪೋಷಕಾಂಶಗಳು:\n" + "\n".join(_item(i) for i in s["soil"]["items"] if i["key"] in "npk")

def _role(s, crop, _):
    r = s["reading"]
    return (f"• ಸಾರಜನಕ (N): ಎಲೆಗಳ ಬೆಳವಣಿಗೆಗೆ. ಕಡಿಮೆಯಾದರೆ ಹಳೆಯ ಎಲೆಗಳು ಹಳದಿಯಾಗುತ್ತವೆ. ಈಗ: {r['n']} ಕೆಜಿ/ಹೆ\n• ರಂಜಕ (P): ಬೇರು, ಹೂವು ಮತ್ತು ಬೀಜಕ್ಕೆ. ಈಗ: {r['p']} ಕೆಜಿ/ಹೆ\n"
            f"• ಪೊಟ್ಯಾಷ್ (K): ಗಿಡದ ಶಕ್ತಿ ಮತ್ತು ರೋಗ ನಿರೋಧಕತೆಗೆ. ಈಗ: {r['k']} ಕೆಜಿ/ಹೆ")

def _irr(s, crop, _):
    i = s["irrigation"]
    return (f"💧 {name(crop)} ಬೆಳೆ: {WATER[i['status']]}\nಮಣ್ಣಿನ ತೇವಾಂಶ {s['reading']['moisture']}%, ಬೇಕಾದದ್ದು {_range(*i['target_range'])}%." +
            (f"\nಸುಮಾರು {i['suggested_mm']} ಮಿ.ಮೀ ನೀರು ಹಾಕಿ (ಹೆಕ್ಟೇರ್‌ಗೆ {i['suggested_mm'] * 10} ಘನ ಮೀಟರ್). ಬೆಳಗ್ಗೆ ಅಥವಾ ಸಂಜೆ ಹಾಕುವುದು ಒಳ್ಳೆಯದು." if i["needed"] else "") +
            f"\n24 ಗಂಟೆಗಳ ಮಳೆ ಮುನ್ಸೂಚನೆ: {i['rain_next_24h']} ಮಿ.ಮೀ.")

def _weather(s, crop, _):
    w = s["weather"]; c = w["current"]; t = w["daily"][1]
    return (f"{c['icon']} {w['location']}: {SKY[c['label']]}, {c['temperature']}°C, ಆರ್ದ್ರತೆ {c['humidity']}%, ಗಾಳಿ ಗಂಟೆಗೆ {c['wind']} ಕಿ.ಮೀ.\n"
            f"ನಾಳೆ: {SKY[t['label']]}, {t['tmin']}-{t['tmax']}°C, ಮಳೆ {t['rain']} ಮಿ.ಮೀ.\n{_tip(w)}") + ("" if w["live"] else OFFLINE)

def _rain(s, crop, _):
    w = s["weather"]; wet = [f"{d['date'][5:]} ({d['rain']} ಮಿ.ಮೀ)" for d in w["daily"] if d["rain"] >= 1]
    return (f"ಮುಂದಿನ 24 ಗಂಟೆಗಳ ಮಳೆ ಮುನ್ಸೂಚನೆ: {w['rain_next_24h']} ಮಿ.ಮೀ. " + (f"ಈ ವಾರ ಮಳೆಯ ದಿನಗಳು: {', '.join(wet)}." if wet else "ಈ ವಾರ ಹೇಳಿಕೊಳ್ಳುವಂಥ ಮಳೆ ಇಲ್ಲ.") +
            f"\nಹೊಲದ 30 ದಿನಗಳ ಒಟ್ಟು ಮಳೆ: {s['reading']['rainfall']} ಮಿ.ಮೀ.") + ("" if w["live"] else OFFLINE)

def _one(key):
    def f(s, crop, _):
        v = s["reading"][key]; label, u = LABEL[key]; out = f"{label}: {v}{u}."
        if key in PROFILES[crop]:
            lo, hi = PROFILES[crop][key]
            out += f" {name(crop)} ಬೆಳೆಗೆ {_range(lo, hi, u)} ಬೇಕು, ಆದ್ದರಿಂದ ಇದು " + ("ಸರಿಯಾಗಿದೆ." if lo <= v <= hi else "ಕಡಿಮೆ." if v < lo else "ಹೆಚ್ಚು.")
        if key == "temperature": out += f" ಹವಾಮಾನ ಸೇವೆಯ ಪ್ರಕಾರ ಹೊರಗೆ {s['weather']['current']['temperature']}°C."
        return out
    return f

def _alerting(s): return sum(a["level"] in ("critical", "warning") for a in s["alerts"])
def _readings(s, crop, _):
    r = s["reading"]; n = _alerting(s)
    return (f"ಹೊಲದ ಮಾಹಿತಿ ({r['ts'][11:19]}):\n• ತಾಪಮಾನ {r['temperature']}°C, ಆರ್ದ್ರತೆ {r['humidity']}%\n• ಮಣ್ಣಿನ ತೇವಾಂಶ {r['moisture']}%, pH {r['ph']}\n• N {r['n']}, P {r['p']}, K {r['k']} ಕೆಜಿ/ಹೆ\n"
            f"• ಮಳೆ {r['rainfall']} ಮಿ.ಮೀ (30 ದಿನ), ಬೆಳಕು {r['light']}%\nಅತ್ಯುತ್ತಮ ಬೆಳೆ: {name(s['crops']['best']['crop'])}. ಮಣ್ಣಿನ ಆರೋಗ್ಯ: {s['soil']['overall']}/100. " + (f"ಗಮನಿಸಬೇಕಾದ ಎಚ್ಚರಿಕೆಗಳು: {n}." if n else "ಎಚ್ಚರಿಕೆ ಇಲ್ಲ."))

def _ph(s, crop, extra):
    ph = s["reading"]["ph"]
    return _one("ph")(s, crop, extra) + ("\nಮಣ್ಣು ಆಮ್ಲೀಯವಾಗಿದೆ. ಸ್ವಲ್ಪ ಸ್ವಲ್ಪವಾಗಿ ಕೃಷಿ ಸುಣ್ಣ ಹಾಕಿ, ಒಂದು ಹಂಗಾಮಿನ ನಂತರ ಮತ್ತೆ ಪರೀಕ್ಷಿಸಿ." if ph < 5.5 else
        "\nಮಣ್ಣು ಕ್ಷಾರೀಯವಾಗಿದೆ. ಜಿಪ್ಸಂ ಮತ್ತು ಕಾಂಪೋಸ್ಟ್ ಸಹಾಯ ಮಾಡುತ್ತವೆ." if ph > 7.8 else "\nಇದು ಹೆಚ್ಚಿನ ಬೆಳೆಗಳಿಗೆ ಸೂಕ್ತ. ಸುಣ್ಣ pH ಹೆಚ್ಚಿಸುತ್ತದೆ; ಗಂಧಕ ಮತ್ತು ಸಾವಯವ ಗೊಬ್ಬರ ಕಡಿಮೆ ಮಾಡುತ್ತವೆ.")

def _soil(s, crop, _):
    h = s["soil"]; weak = [_item(i) for i in h["items"] if i["status"] != "optimal"]
    return f"{name(crop)} ಬೆಳೆಗೆ ಮಣ್ಣಿನ ಆರೋಗ್ಯ: {h['overall']}/100 ({GRADE[h['grade']]}).\n" + ("\n".join(weak) if weak else "ಎಲ್ಲಾ ಅಂಶಗಳೂ ಸರಿಯಾಗಿವೆ.") + "\nಕಾಂಪೋಸ್ಟ್, ಬೆಳೆ ಪರಿವರ್ತನೆ ಮತ್ತು ಹೊದಿಕೆಯಿಂದ ಮಣ್ಣು ಸುಧಾರಿಸುತ್ತದೆ."

def _cal(s, crop, _):
    p = PROFILES[crop]; start = "ಹೂಬಿಟ್ಟ" if p["group"] == "orchard" else "ಬಿತ್ತನೆಯ"
    return f"{p['icon']} {name(crop)}: {start} ನಂತರ ಸುಮಾರು {p['days']} ದಿನಗಳಲ್ಲಿ ಕೊಯ್ಲಿಗೆ ಬರುತ್ತದೆ. {int(p['days'] * .8)}ನೇ ದಿನದಿಂದ ಬೆಳೆ ಮಾಗಿದೆಯೇ ನೋಡಿ.\nನಿಖರ ದಿನಾಂಕಗಳಿಗೆ Farming Calendar ಪುಟ ತೆರೆಯಿರಿ."

PESTS = {"cereal": "ಕಾಂಡ ಕೊರಕ, ಸೈನಿಕ ಹುಳು, ಎಲೆ ಅಂಗಮಾರಿ", "pulse": "ಕಾಯಿ ಕೊರಕ, ಸಸ್ಯಹೇನು, ಸೊರಗು ರೋಗ", "fibre": "ಕಾಯಿ ಕೊರಕ, ಬಿಳಿ ನೊಣ, ಎಲೆ ತಿನ್ನುವ ಹುಳು",
         "fruit": "ಹಣ್ಣಿನ ನೊಣ, ಬಿಳಿ ನೊಣ, ಥ್ರಿಪ್ಸ್, ಬೂದಿ ರೋಗ", "orchard": "ಹಣ್ಣು ಕೊರಕ, ಜಿಗಿಹುಳು, ಹಿಟ್ಟು ತಿಗಣೆ, ಬೂದಿ ರೋಗ"}
def _pest(s, crop, extra):
    r = s["reading"]; yellow = "yellow" in extra["q"] or "ಹಳದಿ" in extra["q"]
    return ((f"ಎಲೆ ಹಳದಿಯಾಗಲು ಸಾಮಾನ್ಯ ಕಾರಣ ಸಾರಜನಕದ ಕೊರತೆ ಅಥವಾ ಅತಿಯಾದ ನೀರು. ಈಗ ಸಾರಜನಕ {r['n']} ಕೆಜಿ/ಹೆ, ತೇವಾಂಶ {r['moisture']}%.\n" if yellow else "") +
            f"{name(crop)} ರೀತಿಯ ಬೆಳೆಗಳ ಸಾಮಾನ್ಯ ಸಮಸ್ಯೆಗಳು: {PESTS[PROFILES[crop]['group']]}.\n• ವಾರಕ್ಕೊಮ್ಮೆ 20 ಗಿಡಗಳನ್ನು, ಎಲೆಯ ಕೆಳಭಾಗವನ್ನೂ ಪರೀಕ್ಷಿಸಿ\n• ಹೆಚ್ಚು ಹಾನಿಯಾದ ಭಾಗ ತೆಗೆಯಿರಿ; ಅಂಟು ಬಲೆ ಅಥವಾ ಮೋಹಕ ಬಲೆ ಬಳಸಿ\n"
            "• ಆರಂಭದಲ್ಲಿ ಬೇವಿನ ಎಣ್ಣೆ ಸಿಂಪಡಿಸಿ (ಲೀಟರ್‌ಗೆ ಸುಮಾರು 5 ಮಿ.ಲೀ); ರಾಸಾಯನಿಕವನ್ನು ಕೃಷಿ ಅಧಿಕಾರಿಯ ಸಲಹೆಯಂತೆ ಮಾತ್ರ ಬಳಸಿ\n" +
            ("ಈಗ ಆರ್ದ್ರತೆ ಹೆಚ್ಚಿದೆ, ಶಿಲೀಂಧ್ರ ರೋಗದ ಅಪಾಯವಿದೆ." if r["humidity"] >= 80 else "ಈಗಿನ ಆರ್ದ್ರತೆಯಿಂದ ಶಿಲೀಂಧ್ರ ರೋಗದ ಅಪಾಯ ಹೆಚ್ಚಿಲ್ಲ.") + "\nವಿವರಣೆಯಿಂದ ಮಾತ್ರ ರೋಗವನ್ನು ಗುರುತಿಸಲು ನನಗೆ ಆಗುವುದಿಲ್ಲ.")

def _trend(s, crop, _):
    h = s.get("history") or []
    if len(h) < 2: return "ಬದಲಾವಣೆ ತೋರಿಸಲು ಇನ್ನೂ ಸಾಕಷ್ಟು ಮಾಹಿತಿ ಇಲ್ಲ."
    a, b = h[0], h[-1]; out = [f"{a['ts'][11:19]} ರಿಂದ ಆದ ಬದಲಾವಣೆ (ಕೊನೆಯ {len(h)} ದಾಖಲೆಗಳು):"]
    for k, dead in [("temperature", .5), ("humidity", 2), ("moisture", 2), ("ph", .1), ("n", 3), ("p", 3), ("k", 3)]:
        d = b[k] - a[k]; out.append(f"• {LABEL[k][0]}: {a[k]} → {b[k]}{LABEL[k][1]} ({'ಸ್ಥಿರ' if abs(d) < dead else 'ಏರಿಕೆ' if d > 0 else 'ಇಳಿಕೆ'})")
    return "\n".join(out + [f"ಅತ್ಯುತ್ತಮ ಬೆಳೆ: ಮೊದಲು {name(a['crop'])}, ಈಗ {name(b['crop'])}." if a["crop"] != b["crop"] else f"ಅತ್ಯುತ್ತಮ ಬೆಳೆ ಈಗಲೂ {name(b['crop'])}."])

def _source(s, crop, _):
    n = s["source"]["interval"]
    if s["source"]["mode"] == "google_sheets": return f"ಮಾಹಿತಿ ನಿಮ್ಮ Google Sheet ನಿಂದ ಬರುತ್ತದೆ. ಪ್ರತಿ {n} ಸೆಕೆಂಡಿಗೆ ಪರೀಕ್ಷಿಸಲಾಗುತ್ತದೆ. ಹವಾಮಾನ Open-Meteo ಸೇವೆಯಿಂದ ಬರುತ್ತದೆ."
    return f"ಹೊಲದ ಮಾಹಿತಿ ನಿಜವಾದ ಸೆನ್ಸರ್‌ಗಳದ್ದಲ್ಲ; ಇದು ಕಂಪ್ಯೂಟರ್ ಅನುಕರಣೆ (simulation). ಪ್ರತಿ {n} ಸೆಕೆಂಡಿಗೆ ಬದಲಾಗುತ್ತದೆ. ಹವಾಮಾನ Open-Meteo ಸೇವೆಯಿಂದ ಬರುತ್ತದೆ.\nನಿಮ್ಮದೇ ಮಾಹಿತಿ ಬಳಸಲು Data Source ಪುಟದಲ್ಲಿ Google Sheets ಲಿಂಕ್ ಹಾಕಿ."

def _accuracy(s, crop, _):
    m = s["crops"]["model_metrics"]
    return (f"Random Forest ಎಂಬ AI ಮಾದರಿ {m['crops']} ಬೆಳೆಗಳಿಗೆ ಅಂಕ ನೀಡುತ್ತದೆ. {m['rows']} ಸಾಲುಗಳ ಮಾಹಿತಿಯಿಂದ ತರಬೇತಿ ನೀಡಲಾಗಿದೆ. ಆ ಮಾಹಿತಿಯ ಮೇಲೆ ಪರೀಕ್ಷಿಸಿದಾಗ ನಿಖರತೆ {m['cv_accuracy_mean'] * 100:.1f}%.\n"
            "ನಿಜವಾದ ಹೊಲದಲ್ಲಿ ನಿಖರತೆ ಇದಕ್ಕಿಂತ ಕಡಿಮೆ ಇರಬಹುದು. ಹಣ ಹೂಡುವ ಮೊದಲು ಮಣ್ಣು ಪರೀಕ್ಷೆ ಮಾಡಿಸಿ.")

def _rotation(s, crop, _):
    g = PROFILES[crop]["group"]
    if g == "pulse": return f"{name(crop)} ದ್ವಿದಳ ಬೆಳೆ; ಮಣ್ಣಿಗೆ ಸಾರಜನಕ ಸೇರಿಸುತ್ತದೆ. ಇದರ ನಂತರ ಮೆಕ್ಕೆಜೋಳ, ಭತ್ತ ಅಥವಾ ಹತ್ತಿ ಬೆಳೆಯಿರಿ."
    if g == "orchard": return f"{name(crop)} ದೀರ್ಘಕಾಲದ ಬೆಳೆ; ಪರಿವರ್ತನೆ ಮಾಡುವುದಿಲ್ಲ. ಗಿಡಗಳು ಚಿಕ್ಕದಿರುವಾಗ ಸಾಲುಗಳ ನಡುವೆ ಹೆಸರು ಕಾಳು ಅಥವಾ ಉದ್ದು ಬೆಳೆಯಿರಿ."
    return f"{name(crop)} ನಂತರ ಕಡಲೆ, ಹೆಸರು ಕಾಳು ಅಥವಾ ಉದ್ದು ಬೆಳೆಯಿರಿ. ಇವು ಸಾರಜನಕ ಹೆಚ್ಚಿಸಿ ಕೀಟಗಳನ್ನು ಕಡಿಮೆ ಮಾಡುತ್ತವೆ. ಒಂದೇ ಜಾತಿಯ ಬೆಳೆಯನ್ನು ಸತತವಾಗಿ ಬೆಳೆಯಬೇಡಿ."

def _yield(s, crop, _):
    weak = [f"{LABEL[i['key']][0]} {STATUS[i['status']]}" for i in s["soil"]["items"] if i["status"] != "optimal"]
    return (f"{name(crop)} ಇಳುವರಿ ಹೆಚ್ಚಿಸಲು:\n" + (f"• ಮೊದಲು ಇವುಗಳನ್ನು ಸರಿಪಡಿಸಿ: {', '.join(weak)}\n" if weak else "• ಮಣ್ಣು ಸರಿಯಾಗಿದೆ; ಹೀಗೆಯೇ ಕಾಪಾಡಿ\n") +
            f"• ಪ್ರಮಾಣೀಕೃತ ಬೀಜ ಮತ್ತು ಸರಿಯಾದ ಅಂತರ ಬಳಸಿ\n• ಸಾರಜನಕವನ್ನು ಕಂತುಗಳಲ್ಲಿ ಹಾಕಿ; N:P:K {s['fertilizer']['ratio']} ಕೆಜಿ/ಹೆ\n• ತೇವಾಂಶ {_range(*PROFILES[crop]['moisture'])}% ಇರಲಿ\n• ಕಳೆ ಬೇಗ ತೆಗೆಯಿರಿ; ವಾರಕ್ಕೊಮ್ಮೆ ಕೀಟ ಪರೀಕ್ಷಿಸಿ")

def _alerts(s, crop, _): return "\n".join("• " + ALERTS[a["title"]](s["reading"], s["weather"], PROFILES[crop]) for a in s["alerts"])
def _text(t): return lambda s, crop, extra: t

HELP = ("ನಿಮ್ಮ ಹೊಲದ ಇತ್ತೀಚಿನ ಮಾಹಿತಿಯಿಂದ ನಾನು ಉತ್ತರಿಸುತ್ತೇನೆ. ನೀವು ಹೀಗೆ ಕೇಳಬಹುದು:\n• ಯಾವ ಬೆಳೆ ಬೆಳೆಯಬೇಕು?\n• ಭತ್ತ ಬೆಳೆಯಬಹುದೇ?\n• ಮೆಕ್ಕೆಜೋಳಕ್ಕೆ ಎಷ್ಟು ಗೊಬ್ಬರ ಬೇಕು?\n• ಇಂದು ನೀರು ಹಾಕಬೇಕೇ?\n"
        "• ಮಳೆ ಬರುತ್ತದೆಯೇ?\n• ಮಣ್ಣು ಹೇಗಿದೆ?\n• ಹತ್ತಿ ಕೀಟ ನಿಯಂತ್ರಣ ಹೇಗೆ?")
UNKNOWN = "ಕ್ಷಮಿಸಿ, ನಿಮ್ಮ ಪ್ರಶ್ನೆ ನನಗೆ ಅರ್ಥವಾಗಲಿಲ್ಲ. ಕೃಷಿಗೆ ಸಂಬಂಧಿಸಿದ ಪ್ರಶ್ನೆ ಕೇಳಿ.\n\n"
ANSWERS = {
  "greeting": lambda s, c, _: f"ನಮಸ್ಕಾರ! 🌱 ನಿಮ್ಮ ಹೊಲದ ತಾಪಮಾನ {s['reading']['temperature']}°C, ಮಣ್ಣಿನ ತೇವಾಂಶ {s['reading']['moisture']}%. ಈಗ ಅತ್ಯುತ್ತಮ ಬೆಳೆ: {name(s['crops']['best']['crop'])}. ನಿಮಗೆ ಏನು ತಿಳಿಯಬೇಕು?",
  "thanks": _text("ಧನ್ಯವಾದಗಳು! ಯಾವಾಗ ಬೇಕಾದರೂ ಕೇಳಿ. 🌾"), "help": _text(HELP), "crop": _crop, "suit": _suit, "compare": _compare, "why": _why, "fertilizer": _fert, "nutrients": _nutrients, "nutrient_role": _role,
  "irrigation": _irr, "moisture": _one("moisture"), "weather": _weather, "rain": _rain, "temperature": _one("temperature"), "humidity": _one("humidity"), "light": _one("light"), "readings": _readings, "soil": _soil, "ph": _ph,
  "calendar": _cal, "pest": _pest, "yield": _yield, "rotation": _rotation, "trend": _trend, "source": _source, "accuracy": _accuracy, "alerts": _alerts,
  "weed": _text("ಮೊದಲ 30-45 ದಿನ ಹೊಲದಲ್ಲಿ ಕಳೆ ಇರದಂತೆ ನೋಡಿಕೊಳ್ಳಿ.\n• ಸುಮಾರು 21ನೇ ಮತ್ತು 40ನೇ ದಿನ ಕಳೆ ತೆಗೆಯಿರಿ\n• ಹೊದಿಕೆ ಹಾಕಿದರೆ ಕಳೆ ಕಡಿಮೆಯಾಗಿ ತೇವಾಂಶ ಉಳಿಯುತ್ತದೆ\n• ನಿಮ್ಮ ಬೆಳೆಗೆ ಅನುಮೋದಿತ ಕಳೆನಾಶಕ ಮಾತ್ರ ಬಳಸಿ"),
  "organic": _text("ಸಾವಯವ ಆಯ್ಕೆಗಳು:\n• ಕಾಂಪೋಸ್ಟ್ ಅಥವಾ ಕೊಟ್ಟಿಗೆ ಗೊಬ್ಬರ: ಬಿತ್ತನೆಗೆ ಮೊದಲು ಹೆಕ್ಟೇರ್‌ಗೆ 5-10 ಟನ್\n• ಎರೆಹುಳು ಗೊಬ್ಬರ: ಹೆಕ್ಟೇರ್‌ಗೆ 2-3 ಟನ್\n• ಹಸಿರೆಲೆ ಗೊಬ್ಬರ: ಹೂಬಿಡುವಾಗ ಉಳುಮೆ ಮಾಡಿ ಮಣ್ಣಿಗೆ ಸೇರಿಸಿ\n"
                   "• ಜೈವಿಕ ಗೊಬ್ಬರ: ದ್ವಿದಳಕ್ಕೆ ರೈಜೋಬಿಯಂ, ಏಕದಳಕ್ಕೆ ಅಜೋಟೋಬ್ಯಾಕ್ಟರ್\nಕಾಂಪೋಸ್ಟ್ ಮಾಡಲು ಒಣ ಎಲೆ, ಹಸಿರು ತ್ಯಾಜ್ಯ ಮತ್ತು ಸಗಣಿಯನ್ನು ಪದರಗಳಾಗಿ ಹಾಕಿ, ತೇವವಾಗಿಡಿ, 2 ವಾರಕ್ಕೊಮ್ಮೆ ತಿರುವಿ. 2-3 ತಿಂಗಳಲ್ಲಿ ಸಿದ್ಧವಾಗುತ್ತದೆ."),
  "report": _text("Reports & Analytics ಪುಟ ತೆರೆದು PDF report ಅಥವಾ CSV history ಆಯ್ಕೆ ಮಾಡಿ. ವರದಿ ಇಂಗ್ಲಿಷ್‌ನಲ್ಲಿ ಇರುತ್ತದೆ."),
  "price": _text("ಮಾರುಕಟ್ಟೆ ಬೆಲೆ ಅಥವಾ ಸರ್ಕಾರಿ ಯೋಜನೆಗಳ ಮಾಹಿತಿ ನನ್ನ ಬಳಿ ಇಲ್ಲ. ಬೆಲೆಗೆ Agmarknet ಅಥವಾ ಹತ್ತಿರದ ಎಪಿಎಂಸಿ ನೋಡಿ. ಯೋಜನೆಗಳಿಗೆ ರೈತ ಸಂಪರ್ಕ ಕೇಂದ್ರದಲ್ಲಿ ಕೇಳಿ."),
}
NEXT = {"crop": ["ಈ ಬೆಳೆ ಏಕೆ?", "ಗೊಬ್ಬರ ಸಲಹೆ", "ಕೊಯ್ಲು ಯಾವಾಗ?"], "suit": ["ಎಷ್ಟು ಗೊಬ್ಬರ ಹಾಕಬೇಕು?", "ನೀರು ಹಾಕಬೇಕೇ?", "ಬೆಳೆ ಸಲಹೆ"], "fertilizer": ["ಪೋಷಕಾಂಶ ಮಟ್ಟ", "ಸಾವಯವ ಗೊಬ್ಬರ", "ಮಳೆ ಬರುತ್ತದೆಯೇ?"],
        "irrigation": ["ಮಳೆ ಬರುತ್ತದೆಯೇ?", "ತೇವಾಂಶ ಬದಲಾವಣೆ", "ಎಚ್ಚರಿಕೆಗಳು ಇವೆಯೇ?"], "weather": ["ನೀರು ಹಾಕಬೇಕೇ?", "ಮಳೆ ಬರುತ್ತದೆಯೇ?"], "soil": ["ಮಣ್ಣಿನ ಪಿಎಚ್", "ಗೊಬ್ಬರ ಸಲಹೆ", "ಬೆಳೆ ಪರಿವರ್ತನೆ"]}
DEFAULT_NEXT = ["ಬೆಳೆ ಸಲಹೆ", "ಗೊಬ್ಬರ ಸಲಹೆ", "ನೀರು ಹಾಕಬೇಕೇ?", "ಎಚ್ಚರಿಕೆಗಳು ಇವೆಯೇ?"]
