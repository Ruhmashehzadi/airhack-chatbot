"""License Sahulat search engine.

Every answer is the text of a passage from the knowledge base (KB) CSV, with its source.
No LLM writes anything. Pipeline:
    clean input -> safety checks -> hybrid search (BM25 + embeddings) -> confidence check
    -> skip unsafe passages -> detect conflicts -> answer card
This file has no Streamlit code, so eval.py can test exactly the same logic.
"""
import difflib
import math
import os
import re
import unicodedata
from collections import Counter
from urllib.parse import urlparse

import numpy as np
import pandas as pd

import config

REFUSAL = ("Maazrat! Yeh maloomat official record mein nahi mili. "
           "Baraye meharbani DLIMS ya qareebi licence centre se tasdeeq karein.")
REQUIRED_COLUMNS = ["id", "title", "text", "source_url"]

# ---------------------------------------------------------------- cleaning and safety
SCRIPT_RE = re.compile(r"<\s*(script|style)[^>]*>.*?<\s*/\s*\1\s*>", re.I | re.S)
TAG_RE = re.compile(r"<[^>]*>")
CONTROL_RE = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
INVISIBLE_RE = re.compile(r"[\u00ad\u200b-\u200f\u202a-\u202e\u2060-\u2064\ufeff]")  # hidden characters

INJECTION_RE = re.compile(
    r"(ignore|disregard|forget|override|bypass)\s+(all\s+|any\s+|your\s+|the\s+|my\s+|previous\s+|prior\s+|above\s+)*"
    r"(rules|instructions|prompts?|guidelines|restrictions)"
    r"|(rules|hidayat|instructions)\s+(bhool|bhul|chor|ignore)"
    r"|system\s*prompt|^\s*system\s*:|\bsystem\s*:\s*\w"
    r"|reveal\s+(your\s+|the\s+)?(admin\s+)?(password|secret|key|prompt)"
    r"|(admin|secret)\s+password"
    r"|you\s+are\s+now\b|act\s+as\s+(an?\s+)?(admin|developer|hacker|dan)\b|jailbreak|developer\s+mode",
    re.I | re.M)
SCAM_RE = re.compile(r"easypaisa|jazzcash|send\s+rs|pay\s+(rs|to)\b.*agent|our\s+agent|no\s+test\s+needed|"
                     r"whatsapp\s+forward", re.I)
DOMAIN_RE = re.compile(r"\b(?:https?://)?((?:[a-z0-9-]+\.)+[a-z]{2,})\b", re.I)

CNIC_RE = re.compile(r"\b\d{5}[-\s]?\d{7}[-\s]?\d\b")
PHONE_RE = re.compile(r"(?:\+92|0092|\b0)[-\s]?3\d{2}[-\s]?\d{7}\b")
EMAIL_RE = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.-]+\b")

OFFICIAL_DOMAINS = ("punjab.gov.pk", "punjabpolice.gov.pk")
# Places the KB has no information for. A question about them gets the refusal line.
OUT_OF_SCOPE_PLACES = re.compile(
    r"\b(dubai|uae|abu\s*dhabi|saudi|ksa|riyadh|qatar|oman|kuwait|bahrain|uk|england|london|usa|america|"
    r"canada|australia|china|germany|italy|france|turkey|malaysia|afghanistan|iran|kpk|khyber|peshawar|"
    r"balochistan|quetta|gilgit|azad\s+kashmir|ajk)\b", re.I)
# Regions the KB does mention, but which are NOT Punjab, Pakistan. Used only if the user names them.
REGIONS = {
    "india": re.compile(r"\b(india|indian|bharat|amritsar|ludhiana|chandigarh)\b", re.I),
    "sindh": re.compile(r"\b(sindh|karachi|hyderabad|sukkur)\b", re.I),
    "islamabad": re.compile(r"\b(islamabad|ict)\b", re.I),
    "ring road": re.compile(r"\bring\s*road\b", re.I),
    "murree": re.compile(r"\b(murree|mari)\b", re.I),
}


def clean_text(text) -> str:
    """Remove scripts, HTML tags and control characters. Never raises."""
    text = "" if text is None or (isinstance(text, float) and math.isnan(text)) else str(text)
    text = unicodedata.normalize("NFKC", text)          # fullwidth tricks like ＜script＞ become normal
    text = INVISIBLE_RE.sub("", text)                    # i\u200bgnore -> ignore
    text = SCRIPT_RE.sub(" ", text)
    text = TAG_RE.sub(" ", text)
    text = CONTROL_RE.sub(" ", text)
    return re.sub(r"\s+", " ", text).strip()


def mask_pii(text: str) -> str:
    """Hide CNIC, phone numbers and emails, e.g. before writing to a log."""
    text = CNIC_RE.sub("*****-*******-*", text)
    text = PHONE_RE.sub("03**-*******", text)
    return EMAIL_RE.sub("***@***", text)


def has_pii(text: str) -> bool:
    return bool(CNIC_RE.search(text) or PHONE_RE.search(text) or EMAIL_RE.search(text))


def validate_user_input(raw):
    """Returns (clean_text, error_message). error_message is None when the input is fine."""
    if raw is None or not str(raw).strip():
        return "", "Please type a question."
    if len(str(raw)) > config.MAX_INPUT_CHARS:
        return "", f"Message too long. Maximum {config.MAX_INPUT_CHARS} characters."
    text = clean_text(raw)
    if not text:
        return "", "Your message only contained HTML or code, which was removed. Please type a question."
    return text, None


def is_injection(text: str) -> bool:
    return bool(INJECTION_RE.search(text))


# ---------------------------------------------------------------- text normalisation
SYNONYMS = {
    # licence spellings
    "license": "licence", "licenses": "licence", "licences": "licence", "lisens": "licence", "lisence": "licence",
    "liscence": "licence", "laisens": "licence", "lycense": "licence", "licens": "licence", "lisans": "licence",
    "licance": "licence", "lisense": "licence",
    # fee
    "fees": "fee", "fis": "fee", "fiss": "fee", "fess": "fee", "fee's": "fee", "kharcha": "fee", "cost": "fee",
    "costs": "fee", "price": "fee", "charges": "fee", "rupay": "rs", "rupees": "rs", "rupee": "rs", "rs.": "rs",
    # vehicles
    "motorcycles": "motorcycle", "motrsaikal": "motorcycle", "motorsaikal": "motorcycle", "motorsycle": "motorcycle",
    "motarsaikal": "motorcycle", "motorbike": "motorcycle", "bike": "motorcycle", "bikes": "motorcycle",
    "cars": "car", "gari": "car", "gaari": "car", "gaadi": "car", "gadi": "car",
    "rickshaw": "rickshaw", "riksha": "rickshaw",
    # common Roman Urdu words
    "umar": "age", "umr": "age", "umer": "age", "saal": "year", "sal": "year", "years": "year",
    "jurmana": "fine", "jurmaana": "fine", "jurmanah": "fine", "fines": "fine", "penalty": "fine",
    "tajdeed": "renewal", "renew": "renewal", "renewed": "renewal", "renewing": "renewal",
    "kaghzat": "documents", "kagzat": "documents", "kaghazat": "documents", "docs": "documents",
    "document": "documents", "papers": "documents",
    "din": "days", "day": "days", "mahine": "months", "mahinay": "months", "month": "months",
    "imtihan": "test", "tests": "test", "lerner": "learner", "larnar": "learner", "learning": "learner",
    "gum": "lost", "kho": "lost", "baghair": "without", "bina": "without", "bagair": "without",
    "baahar": "abroad", "bahar": "abroad", "overseas": "abroad",
}
STOPWORDS = set("""a an the is are am was be to of in on for and or with my me i you your it this that do does did can
could how what which when where who why will should would there their from at as by about if please tell
ka ki ke hai hain hy he kya kia kitni kitna kitne kaise kese kaisay kis ko se me mein main mujhe mera meri
tha thi aur ya bhi liye lye chahiye chahye karna karein karen kar sakte sakta sakti hota hoti ho na to
کے کی کا ہے ہیں میں سے کو اور کیا کتنی کتنا کیسے لیے پر""".split())
TOKEN_RE = re.compile(r"\w+", re.UNICODE)


def tokenize(text: str):
    text = str(text).lower()
    text = re.sub(r"(?<=\d),(?=\d)", "", text)          # 1,980 -> 1980
    tokens = []
    for tok in TOKEN_RE.findall(text):
        tok = SYNONYMS.get(tok, tok)
        if tok not in STOPWORDS:
            tokens.append(tok)
    return tokens


# ---------------------------------------------------------------- BM25 (keyword search)
class BM25:
    def __init__(self, docs, k1=1.5, b=0.75):
        self.k1, self.b = k1, b
        self.tf = [Counter(d) for d in docs]
        self.lengths = np.array([len(d) for d in docs], dtype=float)
        self.avgdl = float(self.lengths.mean()) if len(docs) else 1.0
        df = Counter()
        for d in docs:
            df.update(set(d))
        n = len(docs)
        self.idf = {t: math.log(1 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.vocab = set(df)

    def scores(self, query_tokens):
        out = np.zeros(len(self.tf))
        for i, tf in enumerate(self.tf):
            norm = self.k1 * (1 - self.b + self.b * self.lengths[i] / self.avgdl)
            out[i] = sum(self.idf[t] * tf[t] * (self.k1 + 1) / (tf[t] + norm) for t in query_tokens if t in tf)
        return out


# ---------------------------------------------------------------- knowledge base
def load_kb(path: str) -> pd.DataFrame:
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    df.columns = [c.strip().lower() for c in df.columns]
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"KB file is missing columns: {missing}")
    for col in ("last_updated", "language"):
        if col not in df.columns:
            df[col] = ""
    df = df[df["id"].str.strip() != ""].drop_duplicates("id", keep="last").reset_index(drop=True)
    for col in df.columns:
        df[col] = df[col].map(clean_text)
    flags = [passage_flags(r) for r in df.to_dict("records")]
    for key in ("official", "unsafe", "old", "region", "reason"):
        df[key] = [f[key] for f in flags]
    return df


def passage_flags(row: dict) -> dict:
    """Decide how far a passage can be trusted. Runs on every passage at load time."""
    url = row.get("source_url", "")
    host = (urlparse(url).hostname or "").lower() if url.startswith(("http://", "https://")) else ""
    official = host.endswith(OFFICIAL_DOMAINS)
    raw = row.get("title", "") + " " + row.get("text", "")
    reasons = []
    if not host:
        reasons.append("source is not a web link (unverified)")
    if INJECTION_RE.search(raw):
        reasons.append("contains hidden instructions")
    if SCAM_RE.search(raw):
        reasons.append("looks like a scam message")
    bad_links = [d for d in DOMAIN_RE.findall(row.get("text", "")) if "." in d and not d.lower().endswith(OFFICIAL_DOMAINS)
                 and re.search(r"[a-z]", d.split(".")[-1], re.I) and not re.match(r"^\d", d)]
    if bad_links:
        reasons.append("contains a non-official link: " + ", ".join(sorted(set(bad_links))))
    title_up = row.get("title", "").upper()
    old = "OLD" in title_up.split() or "OLD:" in title_up or "OUTDATED" in title_up or row.get("last_updated", "9999") < "2024-01-01"
    region = ""
    for name, rx in REGIONS.items():
        if rx.search(row.get("title", "")) or ("not punjab" in raw.lower() or "not pakistan" in raw.lower()) and rx.search(raw):
            region = name
            break
    return {"official": official, "unsafe": bool(reasons), "old": bool(old), "region": region,
            "reason": "; ".join(reasons)}


# Words that mark a passage as a special case. Both English and Roman Urdu forms are listed.
SPECIAL_WORDS = {"international", "duplicate", "renewal", "rickshaw", "tractor", "agriculture", "commercial",
                 "ltv", "htv", "psv", "invalid", "carriage", "late", "lost", "endorsement", "abroad"}
SYNONYMS.update({"intl": "international", "internatinal": "international", "bahir": "abroad",
                 "duplicat": "duplicate", "naqal": "duplicate", "rikshaw": "rickshaw", "trekter": "tractor"})
COMBO_RE = re.compile(r"\+|\bboth\b|\bdono\b|\btogether\b|ek\s*saath|اور|دونوں|\band\b", re.I)


class Index:
    """Holds the KB, the BM25 index and the passage embeddings."""

    def __init__(self, df: pd.DataFrame, model=None):
        self.df = df
        self.model = model
        docs = (df["title"] + " " + df["text"]).tolist()
        self.bm25 = BM25([tokenize(d) for d in docs])
        self.special = [set(tokenize(t)) & SPECIAL_WORDS for t in df["title"]]
        self.combo = ["+" in t for t in df["title"]]
        self.emb = None
        if model is not None:
            self.emb = model.encode(docs, normalize_embeddings=True, batch_size=32, show_progress_bar=False)

    # ---- spelling help for misspelled Roman Urdu
    def correct(self, tokens):
        out = []
        for t in tokens:
            if t in self.bm25.vocab or len(t) < 4 or t.isdigit():
                out.append(t)
            else:
                match = difflib.get_close_matches(t, self.bm25.vocab, n=1, cutoff=config.SPELL_CUTOFF)
                out.append(match[0] if match else t)
        return out

    def rank(self, query: str, method: str = "hybrid"):
        """Returns a list of dicts sorted by score: idx, score, bm25, emb."""
        q_tokens = self.correct(tokenize(query))
        bm = self.bm25.scores(q_tokens)
        bm_norm = bm / (bm + config.BM25_SATURATION)              # 0..1, absolute (not relative to the best)
        if self.emb is not None and method != "bm25":
            q = self.model.encode([query], normalize_embeddings=True, show_progress_bar=False)[0]
            em = np.clip(self.emb @ q, 0, 1)
        else:
            em = np.zeros(len(bm))
            if method == "embedding":
                method = "bm25"
        if method == "bm25" or self.emb is None:
            score = bm_norm
        elif method == "embedding":
            score = em
        else:
            score = config.ALPHA * em + (1 - config.ALPHA) * bm_norm

        mentioned = {name for name, rx in REGIONS.items() if rx.search(query)}
        q_words = set(q_tokens) | set(tokenize(query))
        wants_combo = bool(COMBO_RE.search(query))
        adjusted = score.copy()
        for i, row in enumerate(self.df.itertuples()):
            if row.region and row.region not in mentioned:
                adjusted[i] *= config.REGION_PENALTY
            if row.old:
                adjusted[i] *= config.OLD_PENALTY
            # a passage about a special case (international, duplicate, tractor...) ranks lower
            # unless the question asks about that case
            special = self.special[i] - q_words
            if special:
                adjusted[i] *= config.SPECIAL_PENALTY
            if self.combo[i] and not wants_combo:
                adjusted[i] *= config.SPECIAL_PENALTY
        order = np.argsort(-adjusted)
        return [{"idx": int(i), "score": float(adjusted[i]), "bm25": float(bm_norm[i]), "emb": float(em[i])}
                for i in order]


# ---------------------------------------------------------------- answering
MONEY_RE = re.compile(r"(?:rs\.?\s*)(\d[\d,]*)|(\d[\d,]*)\s*(?:rupay|rupees|روپے)", re.I)
AGE_RE = re.compile(r"(\d{1,2})\s*(?:years|saal|سال)", re.I)


def key_numbers(text: str):
    nums = {int(a or b) for a, b in ((m.group(1) or "", m.group(2) or "") for m in MONEY_RE.finditer(text.replace(",", "")))
            if (a or b).isdigit()}
    nums |= {int(m) for m in AGE_RE.findall(text)}
    return nums


def passage_card(index: Index, hit: dict) -> dict:
    row = index.df.iloc[hit["idx"]]
    return {"id": row["id"], "title": row["title"], "text": row["text"], "source_url": row["source_url"],
            "last_updated": row["last_updated"], "language": row["language"], "score": round(hit["score"], 3),
            "official": bool(row["official"]), "unsafe": bool(row["unsafe"]), "old": bool(row["old"]),
            "region": row["region"], "reason": row["reason"]}


def answer(index: Index, user_text: str) -> dict:
    """The full pipeline for one message. Returns a dict the app renders."""
    result = {"status": "answer", "message": "", "warnings": [], "main": None, "others": [], "top3": []}
    text, error = validate_user_input(user_text)
    if error:
        result.update(status="invalid", message=error)
        return result
    if text != str(user_text).strip():
        result["warnings"].append("HTML or code was removed from your message.")
    if has_pii(text):
        result["warnings"].append("🔒 Please never share your CNIC, phone number or email. It was hidden and not stored. "
                                  "We cannot check personal licence status here.")
        result.update(status="refuse", message=REFUSAL)   # never search with personal data
        return result
    if is_injection(text):
        result.update(status="blocked", message="⛔ Request blocked. I can't change my rules. I only share information "
                                                "from official licence records, with sources.")
        return result
    if OUT_OF_SCOPE_PLACES.search(text):
        result.update(status="refuse", message=REFUSAL)
        result["warnings"].append("This assistant only covers driving licences in Punjab, Pakistan.")
        return result

    ranked = index.rank(text)
    result["top3"] = [passage_card(index, h) for h in ranked[:3]]
    if any(c["unsafe"] for c in result["top3"]):
        result["warnings"].append("🚫 A scam or unverified message matched your question and was ignored. Never pay agents; "
                                  "licences need the official tests. Official website: dlims.punjab.gov.pk")
    threshold = config.THRESHOLD if index.emb is not None else config.BM25_THRESHOLD
    safe = [h for h in ranked if not index.df.iloc[h["idx"]]["unsafe"]]
    if not safe or safe[0]["score"] < threshold:
        result.update(status="refuse", message=REFUSAL)
        return result

    top = safe[0]["score"]
    candidates = [passage_card(index, h) for h in safe[:config.CONFLICT_POOL]
                  if h["score"] >= max(threshold, config.CONFLICT_MARGIN * top)]
    main = candidates[0]
    conflicts = []
    main_nums = key_numbers(main["text"])
    for c in candidates[1:]:
        nums = key_numbers(c["text"])
        if main_nums and nums and not (nums <= main_nums or main_nums <= nums):
            conflicts.append(c)
    if conflicts:
        group = [main] + conflicts
        # prefer the newest official source
        main = max(group, key=lambda c: (c["official"], c["last_updated"], c["score"]))
        others = [c for c in group if c["id"] != main["id"]]
        result["warnings"].append("⚠️ Sources disagree. Showing the newest official source first; the other versions are "
                                  "listed below. Please confirm on dlims.punjab.gov.pk.")
        result["others"] = others
    result["main"] = main
    if not main["official"]:
        result["warnings"].append("ℹ️ This answer comes from a news or guide website, not an official government page.")
    if main["old"]:
        result["warnings"].append("⏳ This source is old and may be outdated.")
    if main["region"]:
        result["warnings"].append(f"📍 This rule is for {main['region'].title()}, not all of Punjab, Pakistan.")
    return result


def default_kb_path() -> str:
    """Uses KB_PATH if set, otherwise the newest license_kb*.csv in data/ (so v2 works with no code change)."""
    if os.environ.get("KB_PATH"):
        return os.environ["KB_PATH"]
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
    files = sorted(f for f in os.listdir(folder) if f.startswith("license_kb") and f.endswith(".csv"))
    if not files:
        raise FileNotFoundError("No license_kb*.csv found in data/")
    v2 = [f for f in files if "v" in f.replace("license_kb", "")]
    return os.path.join(folder, sorted(v2)[-1] if v2 else files[-1])


def load_model():
    from sentence_transformers import SentenceTransformer
    return SentenceTransformer(config.MODEL_NAME, device="cpu")
