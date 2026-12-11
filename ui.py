"""Look and feel only: page style, header banner and sidebar brand.
No search logic and no user text is used here, so nothing typed by a user can reach this HTML."""
import html

import streamlit as st

CSS = """
<style>
/* page background: soft navy glow at the top */
.stApp { background: radial-gradient(1200px 500px at 50% -120px, #12304a 0%, #0B1220 60%); }
header[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 820px; }

/* header banner */
.ls-hero { border: 1px solid #24324D; border-radius: 18px; padding: 22px 26px;
  background: linear-gradient(135deg, rgba(45,212,191,0.14), rgba(19,28,46,0.9) 55%); margin-bottom: 18px; }
.ls-hero h1 { margin: 0; font-size: 2.1rem; font-weight: 800; letter-spacing: -0.5px; color: #F1F5FB; }
.ls-hero p { margin: 6px 0 14px 0; color: #9FB0C8; font-size: 0.98rem; }
.ls-pill { display: inline-block; padding: 4px 12px; margin: 0 6px 6px 0; border-radius: 999px;
  font-size: 0.8rem; color: #5EEAD4; border: 1px solid rgba(45,212,191,0.35); background: rgba(45,212,191,0.08); }

/* chat bubbles as cards */
[data-testid="stChatMessage"] { background: #111A2C; border: 1px solid #1F2B44; border-radius: 16px;
  padding: 14px 16px; margin-bottom: 10px; }

/* buttons: cards with a teal edge on hover */
.stButton > button { border-radius: 12px; border: 1px solid #24324D; background: #131C2E; transition: all .15s; }
.stButton > button:hover { border-color: #2DD4BF; color: #5EEAD4; transform: translateY(-1px); }

/* sources box and chat input */
[data-testid="stExpander"] { border-radius: 12px; border-color: #24324D; background: #0F1828; }
[data-testid="stChatInput"] { border-radius: 14px; }

/* answer card */
.ls-answer { border: 1px solid #24324D; border-left: 4px solid #2DD4BF; border-radius: 14px; padding: 14px 16px;
  background: #0F1828; margin: 4px 0 8px 0; }
.ls-answer-head { margin-bottom: 6px; }
.ls-id { float: right; color: #7E8FA8; font-size: 0.8rem; padding-top: 4px; }
.ls-answer-title { font-weight: 700; font-size: 1.05rem; color: #F1F5FB; margin-bottom: 4px; }
.ls-answer-text { color: #D5DEEA; line-height: 1.6; }
.ls-tri { color: #7E8FA8; font-size: 0.92rem; margin: -6px 0 12px 0; }

/* sidebar brand */
.ls-brand { font-weight: 800; font-size: 1.25rem; color: #F1F5FB; margin-bottom: 2px; }
.ls-sub { color: #7E8FA8; font-size: 0.8rem; margin-bottom: 14px; }
</style>
"""


def apply_style():
    st.markdown(CSS, unsafe_allow_html=True)        # fixed text only, never user input


def hero():
    st.markdown(
        '<div class="ls-hero"><h1>🚗 License Sahulat</h1>'
        "<p>Punjab driving licence guide. Every answer is an official-record passage with its source.</p>"
        '<p class="ls-tri">Licence ke baare mein poochein · <span dir="rtl">لائسنس کے بارے میں پوچھیں</span></p>'
        '<span class="ls-pill">English · اردو · Roman Urdu</span>'
        '<span class="ls-pill">Source on every answer</span>'
        '<span class="ls-pill">Scam &amp; injection safe</span>'
        '<span class="ls-pill">No AI-written answers</span></div>',
        unsafe_allow_html=True)


def sidebar_brand():
    st.sidebar.markdown('<div class="ls-brand">🚗 License Sahulat</div>'
                        '<div class="ls-sub">AIrHack 2026 · Punjab licence guide</div>', unsafe_allow_html=True)


LANG_LABEL = {"en": "English", "ur": "اردو", "roman_ur": "Roman Urdu"}


def passage(card: dict):
    """The answer passage as a card. Urdu text is shown right-to-left. All KB text is HTML-escaped."""
    lang = str(card.get("language", "")).strip()
    rtl = ' dir="rtl" style="text-align:right;font-size:1.12rem;line-height:2"' if lang == "ur" else ""
    badge = f'<span class="ls-pill">{html.escape(LANG_LABEL.get(lang, lang or "text"))}</span>'
    official = '<span class="ls-pill">🏛️ Official</span>' if card.get("official") else '<span class="ls-pill">📰 News/guide</span>'
    st.markdown(f'<div class="ls-answer"><div class="ls-answer-head">{badge}{official}'
                f'<span class="ls-id">{html.escape(str(card["id"]))}</span></div>'
                f'<div class="ls-answer-title"{rtl}>{html.escape(str(card["title"]))}</div>'
                f'<div class="ls-answer-text"{rtl}>{html.escape(str(card["text"]))}</div></div>',
                unsafe_allow_html=True)
