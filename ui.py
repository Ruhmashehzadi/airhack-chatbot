"""Look and feel only: page style, header banner, licence-journey steps and sidebar brand.
No search logic lives here. Only fixed text goes into raw HTML; any KB text is HTML-escaped first,
and user text is never put into this HTML."""
import html

import streamlit as st

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;600;700;800&family=JetBrains+Mono:wght@500&family=Noto+Nastaliq+Urdu:wght@400;600&display=swap');
@keyframes ls-up { from {opacity: 0; transform: translateY(10px);} to {opacity: 1; transform: none;} }
@keyframes ls-road { from {background-position: 0 0;} to {background-position: 64px 0;} }
@keyframes ls-shine { 0% {left: -60%;} 60%,100% {left: 130%;} }
@keyframes ls-pulse { 0%,100% {box-shadow: 0 0 0 0 rgba(245,183,0,.55);} 50% {box-shadow: 0 0 0 7px rgba(245,183,0,0);} }

:root { --g1:#0B3D2E; --g2:#10B981; --g3:#6EE7B7; --amber:#F5B700; --ink:#E8F1EC; --mute:#8FA89C;
        --card:#0F1E19; --line:#1E3A30; --bg:#07120E; }

html, body, .stApp, [data-testid="stMarkdownContainer"], button, input, textarea {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif; }
[dir="rtl"], .ls-ur { font-family: 'Noto Nastaliq Urdu', 'Jameel Noori Nastaleeq', serif; }

/* page: dark green with a soft amber glow */
.stApp { background:
  radial-gradient(900px 460px at 10% -12%, rgba(16,185,129,0.18), transparent 60%),
  radial-gradient(700px 380px at 100% 0%, rgba(245,183,0,0.10), transparent 60%), var(--bg); }
header[data-testid="stHeader"] { background: transparent; }
[data-testid="stToolbar"] { opacity: 0.3; }
.block-container, [data-testid="stMainBlockContainer"] { padding-top: 1.4rem; padding-bottom: 6rem; max-width: 920px; }

/* hero: looks like a licence card */
.ls-hero { position: relative; overflow: hidden; border-radius: 24px; padding: 26px 28px 20px; margin-bottom: 18px;
  background: linear-gradient(135deg, #0E4A37 0%, #0A2E23 55%, #0B241C 100%);
  border: 1px solid rgba(110,231,183,0.25); animation: ls-up .5s ease-out;
  box-shadow: 0 24px 60px -28px rgba(16,185,129,0.55), inset 0 1px 0 rgba(255,255,255,0.06); }
.ls-hero::after { content: ""; position: absolute; top: 0; bottom: 0; width: 40%; left: -60%;
  background: linear-gradient(100deg, transparent, rgba(255,255,255,0.07), transparent);
  animation: ls-shine 7s ease-in-out infinite; pointer-events: none; }
.ls-hero-top { display: flex; justify-content: space-between; align-items: center; gap: 12px; flex-wrap: wrap; }
.ls-kicker { font-size: .72rem; letter-spacing: .18em; font-weight: 700; color: var(--g3); text-transform: uppercase; }
.ls-chip { width: 46px; height: 34px; border-radius: 7px; flex: none;
  background: linear-gradient(135deg, #F8D66D, #C99A06); box-shadow: inset 0 0 0 1px rgba(0,0,0,.25);
  background-image: linear-gradient(135deg, #F8D66D, #C99A06),
    repeating-linear-gradient(90deg, transparent 0 10px, rgba(0,0,0,.18) 10px 11px); background-blend-mode: multiply; }
.ls-hero h1 { margin: 10px 0 2px; font-size: 2.45rem; font-weight: 800; letter-spacing: -1.2px; line-height: 1.1; color: #F3FBF7; }
.ls-hero h1 span { color: var(--amber); }
.ls-hero p { margin: 6px 0 0; color: #B9D3C6; font-size: 1rem; }
.ls-tri { color: var(--mute) !important; font-size: .95rem !important; }
.ls-fields { display: grid; grid-template-columns: repeat(3, minmax(0,1fr)); gap: 10px; margin-top: 16px; }
.ls-field { background: rgba(0,0,0,0.22); border: 1px solid rgba(110,231,183,0.14); border-radius: 12px; padding: 8px 12px; }
.ls-field b { display: block; font-size: .66rem; letter-spacing: .12em; color: var(--mute); text-transform: uppercase; font-weight: 700; }
.ls-field span { font-size: .9rem; font-weight: 600; color: var(--ink); }
.ls-road { height: 6px; margin: 16px -28px -20px; opacity: .55;
  background: repeating-linear-gradient(90deg, var(--amber) 0 32px, transparent 32px 64px); animation: ls-road 2.5s linear infinite; }
@media (max-width: 640px) {
  .ls-hero { padding: 20px 18px 16px; } .ls-hero h1 { font-size: 1.85rem; }
  .ls-fields { grid-template-columns: 1fr; } .ls-road { margin: 14px -18px -16px; } }

/* section labels */
.ls-label { margin: 18px 0 8px; font-size: .74rem; font-weight: 800; letter-spacing: .16em; color: var(--g3); text-transform: uppercase; }
.ls-label small { color: var(--mute); letter-spacing: 0; text-transform: none; font-weight: 500; font-size: .82rem; margin-left: 6px; }

/* journey stepper */
.ls-steps { display: flex; gap: 0; margin: 2px 0 6px; }
.ls-step { flex: 1; text-align: center; position: relative; font-size: .74rem; color: var(--mute); font-weight: 600; }
.ls-step::before { content: ""; position: absolute; top: 14px; left: -50%; width: 100%; height: 2px;
  background: linear-gradient(90deg, var(--line), var(--g2)); z-index: 0; }
.ls-step:first-child::before { display: none; }
.ls-dot { position: relative; z-index: 1; width: 30px; height: 30px; margin: 0 auto 6px; border-radius: 50%;
  display: grid; place-items: center; font-weight: 800; font-size: .85rem; color: #052117;
  background: linear-gradient(135deg, var(--g3), var(--g2)); box-shadow: 0 6px 16px -6px rgba(16,185,129,.8); }
.ls-step:last-child .ls-dot { background: linear-gradient(135deg, #FFE08A, var(--amber)); animation: ls-pulse 2.4s infinite; }
@media (max-width: 640px) { .ls-step { font-size: .64rem; } .ls-dot { width: 24px; height: 24px; font-size: .72rem; } .ls-step::before { top: 11px; } }

/* chat messages */
[data-testid="stChatMessage"] { background: rgba(15,30,25,0.88); border: 1px solid var(--line); border-radius: 18px;
  padding: 14px 16px; margin-bottom: 12px; animation: ls-up .35s ease-out; box-shadow: 0 12px 30px -20px rgba(0,0,0,.9); }
[data-testid="stChatMessage"]:has([data-testid="stText"]) { width: fit-content; max-width: 80%; margin-left: auto; flex-direction: row-reverse;
  background: linear-gradient(135deg, rgba(16,185,129,0.24), rgba(14,74,55,0.5)); border-color: rgba(110,231,183,0.35);
  border-bottom-right-radius: 6px; }
[data-testid="stChatMessage"]:has([data-testid="stText"]) [data-testid="stText"] { text-align: right; color: #F3FBF7; }
[data-testid="stChatMessageAvatarCustom"], [data-testid="stChatMessage"] > div:first-child img { border-radius: 12px; }

/* buttons */
.stButton > button { border-radius: 14px; border: 1px solid var(--line); background: rgba(15,30,25,0.92); color: var(--ink);
  padding: .65rem .9rem; font-weight: 600; transition: transform .16s ease, border-color .16s ease, box-shadow .16s ease, color .16s ease; }
.stButton > button:hover { border-color: var(--g2); color: var(--g3); transform: translateY(-2px);
  box-shadow: 0 12px 24px -14px rgba(16,185,129,.8); }
.stButton > button:active { transform: translateY(0) scale(.98); }
.stButton > button:focus-visible { outline: 2px solid var(--amber); outline-offset: 2px; }
.stButton > button[kind="primary"] { background: linear-gradient(135deg, var(--g2), #059669); color: #04150F; border: none; }

/* sources, alerts, progress, input */
[data-testid="stExpander"] { border-radius: 14px; border-color: var(--line); background: rgba(10,22,18,0.9); }
[data-testid="stExpander"] summary:hover { color: var(--g3); }
[data-testid="stAlert"] { border-radius: 14px; }
[data-testid="stProgress"] > div > div > div > div { background: linear-gradient(90deg, var(--g2), var(--amber)); }
[data-testid="stChatInput"] { border-radius: 18px; border: 1px solid rgba(110,231,183,0.3) !important;
  box-shadow: 0 18px 40px -20px rgba(16,185,129,.55); }
[data-testid="stChatInput"]:focus-within { border-color: var(--amber) !important; }
[data-testid="stBottom"] > div, [data-testid="stBottomBlockContainer"] { background: linear-gradient(180deg, transparent, var(--bg) 35%); }

/* answer card */
.ls-answer { position: relative; border: 1px solid var(--line); border-radius: 16px; padding: 16px 18px 14px;
  background: linear-gradient(180deg, rgba(17,38,31,0.96), rgba(11,26,21,0.96)); margin: 2px 0 10px;
  box-shadow: inset 4px 0 0 var(--g2); }
.ls-answer-head { display: flex; flex-wrap: wrap; align-items: center; gap: 6px; margin-bottom: 10px; }
.ls-id { margin-left: auto; color: var(--amber); font-size: .78rem; font-family: 'JetBrains Mono', monospace;
  border: 1px dashed rgba(245,183,0,.45); border-radius: 8px; padding: 2px 8px; }
.ls-answer-title { font-weight: 800; font-size: 1.08rem; color: #F3FBF7; margin-bottom: 6px; }
.ls-answer-text { color: #D6E7DE; line-height: 1.7; font-size: .98rem; }
.ls-pill { display: inline-block; padding: 4px 11px; border-radius: 999px; font-size: .74rem; font-weight: 700;
  color: var(--g3); border: 1px solid rgba(110,231,183,.32); background: rgba(16,185,129,.09); }
.ls-pill.ls-amber { color: #FFD966; border-color: rgba(245,183,0,.4); background: rgba(245,183,0,.08); }
.ls-hero .ls-pill { margin: 12px 6px 0 0; }

/* footer note */
.ls-foot { margin-top: 26px; padding: 12px 16px; border-radius: 14px; border: 1px dashed var(--line);
  color: var(--mute); font-size: .82rem; text-align: center; }
.ls-foot b { color: var(--amber); }

/* sidebar */
[data-testid="stSidebar"] { background: linear-gradient(180deg, #0A1F18, #07120E); border-right: 1px solid var(--line); }
[data-testid="stMetricValue"] { color: var(--amber); font-weight: 800; }
[data-testid="stSidebar"] [role="radiogroup"] label { padding: 6px 10px; border-radius: 10px; transition: background .15s; }
[data-testid="stSidebar"] [role="radiogroup"] label:hover { background: rgba(16,185,129,.1); }
.ls-brand { display: flex; align-items: center; gap: 10px; font-weight: 800; font-size: 1.22rem; color: #F3FBF7; }
.ls-logo { width: 38px; height: 38px; border-radius: 11px; display: grid; place-items: center; font-size: 1.2rem;
  background: linear-gradient(135deg, var(--g2), var(--g1)); box-shadow: 0 8px 20px -8px rgba(16,185,129,.8); }
.ls-sub { color: var(--mute); font-size: .78rem; margin: 6px 0 14px; }
.ls-side-card { border: 1px solid var(--line); border-radius: 14px; padding: 10px 12px; margin-top: 10px;
  background: rgba(16,185,129,.05); font-size: .8rem; color: #B9D3C6; line-height: 1.55; }
.ls-side-card b { color: var(--amber); }
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)        # fixed text only, never user input


def hero():
    st.markdown(
        '<div class="ls-hero"><div class="ls-hero-top"><div class="ls-kicker">Punjab · Driving Licence Assistant</div>'
        '<div class="ls-chip"></div></div>'
        '<h1>License <span>Sahulat</span></h1>'
        "<p>Ask anything about learner permits, tests, fees, renewal and fines. Every answer is an official-record passage with its source.</p>"
        '<p class="ls-tri">Licence ke baare mein poochein · <span class="ls-ur" dir="rtl">لائسنس کے بارے میں پوچھیں</span></p>'
        '<div class="ls-fields">'
        '<div class="ls-field"><b>Languages</b><span>English · اردو · Roman Urdu</span></div>'
        '<div class="ls-field"><b>Answers from</b><span>Licence records + source link</span></div>'
        '<div class="ls-field"><b>Protection</b><span>Scam &amp; injection safe</span></div></div>'
        '<span class="ls-pill">No AI-written answers</span><span class="ls-pill ls-amber">Warns when sources disagree</span>'
        '<div class="ls-road"></div></div>',
        unsafe_allow_html=True)


JOURNEY = [  # (step label, question asked when clicked) - fixed text only
    ("Learner permit", "learner permit ke liye kya documents chahiye"),
    ("42-day practice", "kitne din baad test de sakte hain"),
    ("e-Sign test", "What is the e-sign test?"),
    ("Road test", "If I fail the driving test, when can I retake it?"),
    ("Licence 🎉", "How do I get a driving licence in Punjab?"),
]


def journey(on_click):
    """Clickable licence roadmap: each step asks a ready-made question through the app's own callback."""
    st.markdown('<div class="ls-label">Your licence journey <small>tap a step to learn more</small></div>'
                '<div class="ls-steps">' +
                "".join(f'<div class="ls-step"><div class="ls-dot">{i}</div>{html.escape(label)}</div>'
                        for i, (label, _) in enumerate(JOURNEY, 1)) + '</div>', unsafe_allow_html=True)
    cols = st.columns(len(JOURNEY))
    for i, (col, (label, q)) in enumerate(zip(cols, JOURNEY)):
        col.button(f"Step {i + 1}", key=f"step-{i}", on_click=on_click, args=(q,), use_container_width=True,
                   help=q)


def section(title: str, hint: str = ""):
    st.markdown(f'<div class="ls-label">{html.escape(title)}<small>{html.escape(hint)}</small></div>', unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown('<div class="ls-brand"><div class="ls-logo">🚗</div>License Sahulat</div>'
                        '<div class="ls-sub">AIrHack 2026 · Punjab driving licence guide</div>', unsafe_allow_html=True)


def sidebar_tips():
    st.sidebar.markdown('<div class="ls-side-card">⚠️ <b>Beware of agents.</b> No licence is issued without the '
                        'e-sign and road tests. Pay only through official DLIMS channels.</div>'
                        '<div class="ls-side-card">💡 Tip: you can type with spelling mistakes, e.g. '
                        '<i>lisens ki fis kitni hy</i>.</div>', unsafe_allow_html=True)


def footer():
    st.markdown('<div class="ls-foot">Information comes from Punjab Traffic Police, district police pages and news reports. '
                'Always confirm on <b>dlims.punjab.gov.pk</b> or at your nearest licence centre.</div>',
                unsafe_allow_html=True)


LANG_LABEL = {"en": "English", "ur": "اردو", "roman_ur": "Roman Urdu"}


def passage(card: dict):
    """The answer passage as a card. Urdu text is shown right-to-left. All KB text is HTML-escaped."""
    lang = str(card.get("language", "")).strip()
    rtl = ' dir="rtl" style="text-align:right;font-size:1.1rem;line-height:2.2"' if lang == "ur" else ""
    badge = f'<span class="ls-pill">{html.escape(LANG_LABEL.get(lang, lang or "text"))}</span>'
    official = ('<span class="ls-pill">🏛️ Official</span>' if card.get("official")
                else '<span class="ls-pill ls-amber">📰 News/guide</span>')
    st.markdown(f'<div class="ls-answer"><div class="ls-answer-head">{badge}{official}'
                f'<span class="ls-id">{html.escape(str(card["id"]))}</span></div>'
                f'<div class="ls-answer-title"{rtl}>{html.escape(str(card["title"]))}</div>'
                f'<div class="ls-answer-text"{rtl}>{html.escape(str(card["text"]))}</div></div>',
                unsafe_allow_html=True)
