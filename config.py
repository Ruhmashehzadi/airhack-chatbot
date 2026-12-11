"""Settings in one place. eval.py prints the best THRESHOLD for the current data."""
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

ALPHA = 0.6              # hybrid score = ALPHA * embedding + (1 - ALPHA) * BM25
BM25_SATURATION = 6.0    # turns a BM25 score into 0..1: s / (s + 6)
THRESHOLD = 0.40         # below this confidence the bot refuses ("Maazrat!..."); set from eval.py
BM25_THRESHOLD = 0.15    # used only if the embedding model cannot load (keyword search mode)
SPELL_CUTOFF = 0.8       # how close a misspelled word must be to a KB word

REGION_PENALTY = 0.6     # rules for India, Sindh, Islamabad, Ring Road, Murree rank lower unless asked
OLD_PENALTY = 0.85       # old notices rank lower
SPECIAL_PENALTY = 0.8    # special-case passages (international, duplicate, tractor...) rank lower unless asked
CONFLICT_POOL = 4        # how many top passages are checked for disagreement
CONFLICT_MARGIN = 0.85   # a passage counts as a rival if its score is at least 85% of the top score

MAX_INPUT_CHARS = 500
RATE_LIMIT_MESSAGES = 8  # per user
RATE_LIMIT_PER_IP = 40   # per IP address
RATE_LIMIT_WINDOW = 60   # seconds
ADMIN_MAX_FAILS = 5
ADMIN_LOCK_SECONDS = 300

# eval.py saves the best ALPHA and THRESHOLD for the current data in tuned.json; they override the values above.
import json as _json, os as _os
_tuned = _os.path.join(_os.path.dirname(_os.path.abspath(__file__)), "tuned.json")
if _os.path.exists(_tuned):
    with open(_tuned, encoding="utf-8") as _f:
        _t = _json.load(_f)
    ALPHA = float(_t.get("ALPHA", ALPHA))
    MODEL_NAME = _t.get("MODEL_NAME", MODEL_NAME)
    THRESHOLD = float(_t.get("THRESHOLD", THRESHOLD))
    BM25_THRESHOLD = float(_t.get("BM25_THRESHOLD", BM25_THRESHOLD))
if _os.environ.get("MODEL_NAME"):                    # lets eval.py test a fine-tuned model before it is used
    MODEL_NAME = _os.environ["MODEL_NAME"]
