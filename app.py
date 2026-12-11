"""License Sahulat: Punjab driving licence guide (Streamlit app).

Run locally:  python -m streamlit run app.py
"""
import hmac
import json
import logging
import os
import threading
import time
from collections import defaultdict, deque

import pandas as pd
import streamlit as st

import config
import search

try:                                    # .env is for local runs only; it is never committed
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

st.set_page_config(page_title="License Sahulat", page_icon="🚗", layout="centered")

os.makedirs("logs", exist_ok=True)
logging.basicConfig(filename="logs/chat.log", level=logging.INFO, format="%(asctime)s %(message)s")
log = logging.getLogger("sahulat")


# ---------------------------------------------------------------- cached resources
@st.cache_resource(show_spinner="Loading the language model...")
def get_model():
    try:
        return search.load_model()
    except Exception as e:                      # app still works with keyword search
        log.warning("model failed to load: %s", type(e).__name__)
        return None


@st.cache_resource(show_spinner="Reading the licence records...", max_entries=3)
def get_index(path: str, mtime: float):        # mtime in the key: a new or edited CSV rebuilds the index
    return search.Index(search.load_kb(path), get_model())


def current_index():
    path = search.default_kb_path()
    return get_index(path, os.path.getmtime(path))


@st.cache_resource
def shared_state():
    """Kept on the server, so refreshing the page does not reset limits."""
    return {"lock": threading.Lock(), "msgs": defaultdict(deque), "fails": defaultdict(int), "locked_until": {}}


def client_ip() -> str:
    try:
        ip = st.context.ip_address
    except Exception:
        ip = None
    return ip or "unknown"


def session_id() -> str:
    if "sid" not in st.session_state:
        st.session_state.sid = os.urandom(16).hex()
    return st.session_state.sid


def _over_limit(q, limit, now) -> bool:
    while q and now - q[0] > config.RATE_LIMIT_WINDOW:
        q.popleft()
    return len(q) >= limit


def rate_limited() -> bool:
    """Per user: 8 messages a minute per browser session, and 40 a minute per IP address
    (so opening new tabs does not get around the limit)."""
    state, now = shared_state(), time.time()
    sq, iq = state["msgs"]["s:" + session_id()], state["msgs"]["ip:" + client_ip()]
    with state["lock"]:
        if _over_limit(sq, config.RATE_LIMIT_MESSAGES, now) or _over_limit(iq, config.RATE_LIMIT_PER_IP, now):
            return True
        sq.append(now)
        iq.append(now)
        return False


def get_admin_password():
    try:
        pw = st.secrets.get("ADMIN_PASSWORD")
    except Exception:
        pw = None
    return pw or os.environ.get("ADMIN_PASSWORD")


# ---------------------------------------------------------------- display helpers
MD_SPECIAL = "\\`*_{}[]()#+-.!|<>$~"


def md_escape(text: str) -> str:
    """KB text is shown as plain text: markdown and HTML in it cannot run or make links."""
    return "".join("\\" + ch if ch in MD_SPECIAL else ch for ch in str(text))


def source_line(c: dict) -> str:
    badge = "🏛️ Official" if c["official"] else "📰 News/guide"
    url = c["source_url"]
    link = f"[{md_escape(url)}]({url})" if url.startswith("https://") and " " not in url and ")" not in url else md_escape(url)
    return f"**Source {md_escape(c['id'])}** · {badge} · updated {md_escape(c['last_updated'])} · {link}"


def ask(question: str):
    """Button callback: queue a question so the next run answers it."""
    st.session_state.pending = question


def render(res: dict, key: str = "x"):
    for w in res["warnings"]:
        st.warning(w)
    if res["status"] != "answer":
        st.markdown(md_escape(res["message"]))
        return
    m = res["main"]
    st.markdown(f"**{md_escape(m['title'])}**")
    st.markdown(md_escape(m["text"]))
    st.caption(source_line(m))
    st.progress(min(max(m["score"], 0.0), 1.0), text=f"Match confidence: {m['score']:.2f}")
    for c in res["others"]:
        kind = "official" if c["official"] else "news/guide"
        st.info(f"Other source ({kind}, {md_escape(c['last_updated'])}): {md_escape(c['text'])}")
        st.caption(source_line(c))
    with st.expander("Top 3 sources with scores", expanded=True):
        for c in res["top3"]:
            if c["unsafe"]:
                st.markdown(f"🚫 **{md_escape(c['id'])}** · score {c['score']} · blocked: {md_escape(c['reason'])}")
            else:
                st.markdown(f"**{md_escape(c['id'])}** · score {c['score']} · {md_escape(c['title'])}")
                st.caption(source_line(c))
    related = [c for c in res["top3"] if not c["unsafe"] and c["id"] != m["id"]][:2]
    if related:
        st.caption("Related topics:")
        cols = st.columns(len(related))
        for col, c in zip(cols, related):
            col.button(md_escape(c["title"])[:60], key=f"rel-{key}-{c['id']}", on_click=ask, args=(c["title"],),
                       use_container_width=True)
    f1, f2, _ = st.columns([1, 1, 6])
    if f1.button("👍", key=f"up-{key}", help="Helpful"):
        log.info("feedback up id=%s", m["id"])
        st.toast("Thanks for the feedback!")
    if f2.button("👎", key=f"down-{key}", help="Not helpful"):
        log.info("feedback down id=%s", m["id"])
        st.toast("Thanks! We'll review this answer.")


# ---------------------------------------------------------------- pages
def chat_page():
    st.title("🚗 License Sahulat")
    st.caption("Punjab driving licence guide · English · اردو · Roman Urdu · Every answer comes from official records "
               "with its source.")
    index = current_index()
    if index.model is None:
        st.info("Running in keyword search mode.")
    if "history" not in st.session_state:
        st.session_state.history = []
    for n, (role, payload) in enumerate(st.session_state.history):
        with st.chat_message(role, avatar="🙋" if role == "user" else "🚗"):
            if role == "user":
                st.text(payload)
            else:
                render(payload, key=f"h{n}")

    if not st.session_state.history:
        st.markdown("#### What do you want to know?")
        topics = {"🪪 Get a licence": "How do I get a driving licence?",
                  "💰 Fees": "motorcycle licence ki fees kitni hai",
                  "🎂 Minimum age": "لائسنس کے لیے کم از کم عمر کیا ہے؟",
                  "📄 Documents": "learner permit ke liye kya documents chahiye",
                  "🔁 Renewal": "How do I renew my licence?",
                  "🚨 Fines": "What is the fine for driving without a licence?"}
        cols = st.columns(3)
        for i, (label, q) in enumerate(topics.items()):
            cols[i % 3].button(label, key=f"topic-{i}", on_click=ask, args=(q,), use_container_width=True)
    typed = st.chat_input(f"Ask about licences (max {config.MAX_INPUT_CHARS} characters)")
    query = typed if typed is not None else st.session_state.pop("pending", None)
    if query is None:
        return

    shown = search.mask_pii(search.clean_text(query))[:config.MAX_INPUT_CHARS] or "(empty)"
    with st.chat_message("user", avatar="🙋"):
        st.text(shown)
    if rate_limited():
        res = {"status": "invalid", "message": "Too many messages. Please wait a minute and try again.",
               "warnings": [], "main": None, "others": [], "top3": []}
    else:
        try:
            res = search.answer(index, query)
        except Exception as e:
            log.error("answer failed: %s", type(e).__name__)
            res = {"status": "invalid", "message": "Sorry, something went wrong. Please try again.",
                   "warnings": [], "main": None, "others": [], "top3": []}
    log.info("q=%r status=%s id=%s", search.mask_pii(query[:200]), res["status"], res["main"]["id"] if res["main"] else "-")
    with st.chat_message("assistant", avatar="🚗"):
        render(res, key=f"h{len(st.session_state.history) + 1}")
    st.session_state.history += [("user", shown), ("assistant", res)]
    st.session_state.history = st.session_state.history[-20:]


def admin_page():
    st.title("🔐 Admin")
    password = get_admin_password()
    if not password:
        st.error("Admin is disabled: set ADMIN_PASSWORD in Streamlit secrets or .env.")
        return
    state = shared_state()
    keys = ["s:" + session_id(), "ip:" + client_ip()]
    if not st.session_state.get("admin"):
        locked = max(state["locked_until"].get(k, 0) for k in keys) - time.time()
        if locked > 0:
            st.error(f"Too many wrong passwords. Try again in {int(locked)} seconds.")
            return
        entered = st.text_input("Password", type="password")
        if st.button("Log in") and entered:
            if hmac.compare_digest(entered.encode(), password.encode()):
                st.session_state.admin = True
                for k in keys:
                    state["fails"][k] = 0
                st.rerun()
            else:
                log.warning("admin login failed")
                with state["lock"]:
                    for k, limit in zip(keys, (config.ADMIN_MAX_FAILS, config.ADMIN_MAX_FAILS * 4)):
                        state["fails"][k] += 1
                        if state["fails"][k] >= limit:
                            state["locked_until"][k] = time.time() + config.ADMIN_LOCK_SECONDS
                            state["fails"][k] = 0
                time.sleep(1)                       # slows down password guessing
                st.error("Wrong password.")
        return

    path = search.default_kb_path()
    st.caption(f"Editing {os.path.basename(path)}. Changes on the live server last until the app restarts.")
    df = pd.read_csv(path, dtype=str, keep_default_na=False, encoding="utf-8-sig")
    edited = st.data_editor(df, num_rows="dynamic", use_container_width=True, key="kb_editor")
    c1, c2 = st.columns(2)
    if c1.button("Save changes", type="primary"):
        problems = []
        edited = edited.fillna("").astype(str)
        for col in edited.columns:
            edited[col] = edited[col].map(search.clean_text).map(lambda v: v.lstrip("=+-@\t") if col != "text" else v)
        if edited["id"].eq("").any() or edited["id"].duplicated().any():
            problems.append("Every row needs a unique id.")
        bad_url = edited[~edited["source_url"].str.startswith("https://")]
        if len(bad_url):
            problems.append("source_url must start with https:// (rows: " + ", ".join(bad_url["id"].head(5)) + ")")
        if edited["text"].str.len().gt(2000).any() or edited["text"].eq("").any():
            problems.append("text must be 1 to 2000 characters.")
        if problems:
            for p in problems:
                st.error(p)
        else:
            edited.to_csv(path, index=False, encoding="utf-8")
            log.info("admin saved KB (%d rows)", len(edited))
            st.success("Saved. The search index was rebuilt.")
    if c2.button("Log out"):
        st.session_state.admin = False
        st.rerun()


def about_page():
    st.title("ℹ️ About")
    st.markdown("""
**How it works**
1. Your question is checked: max 500 characters, HTML removed, CNIC and phone numbers hidden, rule-breaking requests blocked.
2. **Hybrid search**: BM25 keyword search plus multilingual embeddings (`paraphrase-multilingual-MiniLM-L12-v2`) score every passage.
3. If the best score is below the confidence threshold, the bot says *Maazrat!* instead of guessing.
4. Scam passages, hidden instructions and fake links in the data are never shown as answers.
5. If sources disagree, the newest official source is shown first, with a warning and the other versions.

No AI writes the answers: every answer is a passage from the licence records, with its source.
""")
    try:
        with open("eval_results.json", encoding="utf-8") as f:
            r = json.load(f)
        st.subheader(f"Evaluation on test_queries.csv ({r['kb_file']})")
        st.table(pd.DataFrame(r["retrieval"]).T)
        st.write(f"Embedding weight (ALPHA): **{r.get('best_alpha', config.ALPHA)}** · confidence threshold: "
                 f"**{r['best_threshold']}** · bot correct on **{r['bot_correct']}** test questions")
        if r.get("wrong_answers"):
            st.subheader("Error analysis: questions the bot got wrong")
            st.table(pd.DataFrame(r["wrong_answers"]))
    except (OSError, ValueError, KeyError):
        st.info("Run `python eval.py` to show evaluation results here.")


page = st.sidebar.radio("Menu", ["💬 Chat", "ℹ️ About", "🔐 Admin"])
try:
    _idx = current_index()
    st.sidebar.metric("Passages loaded", len(_idx.df))
    st.sidebar.caption(f"Data: {os.path.basename(search.default_kb_path())} · "
                       f"search: {'hybrid (BM25 + embeddings)' if _idx.model is not None else 'keyword'}")
except Exception:
    st.sidebar.caption("Data could not be loaded.")
if st.sidebar.button("🗑️ Clear chat", use_container_width=True):
    st.session_state.history = []
    st.session_state.pop("pending", None)
    st.rerun()
st.sidebar.caption("Confirm everything on dlims.punjab.gov.pk")
{"💬 Chat": chat_page, "ℹ️ About": about_page, "🔐 Admin": admin_page}[page]()
