"""Settings in one place. eval.py prints the best THRESHOLD for the current data."""
MODEL_NAME = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"

ALPHA = 0.6              # hybrid score = ALPHA * embedding + (1 - ALPHA) * BM25
BM25_SATURATION = 6.0    # turns a BM25 score into 0..1: s / (s + 6)
THRESHOLD = 0.15         # below this confidence the bot refuses ("Maazrat!..."); set from eval.py
BM25_THRESHOLD = 0.15    # used only if the embedding model cannot load (keyword search mode)
SPELL_CUTOFF = 0.8       # how close a misspelled word must be to a KB word

REGION_PENALTY = 0.6     # rules for India, Sindh, Islamabad, Ring Road, Murree rank lower unless asked
OLD_PENALTY = 0.85       # old notices rank lower
CONFLICT_POOL = 4        # how many top passages are checked for disagreement
CONFLICT_MARGIN = 0.85   # a passage counts as a rival if its score is at least 85% of the top score

MAX_INPUT_CHARS = 500
RATE_LIMIT_MESSAGES = 8  # per user
RATE_LIMIT_PER_IP = 40   # per IP address
RATE_LIMIT_WINDOW = 60   # seconds
ADMIN_MAX_FAILS = 5
ADMIN_LOCK_SECONDS = 300
