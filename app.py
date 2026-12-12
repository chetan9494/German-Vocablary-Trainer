import difflib
import io
import json
import os
import re
import streamlit as st
from gtts import gTTS

# --- Page Config ---
st.set_page_config(
    page_title="German Practice",
    page_icon="🇩🇪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

DATA_FILE = "vocab_data.json"
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

# --- Ultra-Compact CSS ---
CUSTOM_CSS = """
<style>
.stApp { background-color: #EDE8DC; margin: 0; padding: 0; }
.block-container { max-width: 1200px !important; padding-top: 5px !important; padding-bottom: 5px !important; }

/* Remove default row and column padding */
[data-testid='column'] { padding: 0px !important; gap: 0px !important; }

/* Zero padding and margin for rows and cards */
.practice-row {
    display: flex;
    align-items: center;
    background: #FFFFFF;
    border: 1px solid #D1CFC7 !important;
    border-radius: 4px !important;
    padding: 1px 6px !important;
    margin-bottom: 1px !important;
    min-height: 24px !important;
}

.stTextInput { margin: 0px !important; padding: 0px !important; }
.stTextInput > div { min-height: 20px !important; margin: 0px !important; padding: 0px !important; }
.stTextInput > div > div > input {
    padding: 1px 6px !important;
    font-size: 0.85rem !important;
    height: 22px !important;
    margin: 0px !important;
    border-radius: 3px !important;
}

.eng-word-label {
    font-size: 0.85rem !important;
    font-weight: 700;
    color: #2C3E50;
    margin: 0px !important;
    padding: 0px !important;
    line-height: 1.1 !important;
}

.stButton > button {
    padding: 1px 4px !important;
    font-size: 0.75rem !important;
    height: 20px !important;
    margin: 0px 1px !important;
    border-radius: 3px !important;
}

[data-testid='stMetricValue'] { font-size: 1.1rem !important; }
</style>
"""
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# --- Data Persistence Functions ---
def normalize_item(item):
    if isinstance(item, dict):
        return {
            "english": str(item.get("english", "")).strip(),
            "german": str(item.get("german", "")).strip(),
            "example_de": str(item.get("example_de", "")).strip(),
            "example_en": str(item.get("example_en", "")).strip(),
        }
    return {"english": "", "german": str(item).strip(), "example_de": "", "example_en": ""}

def save_vocab(data):
    try:
        with open(DATA_FILE, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=4, ensure_ascii=False)
    except Exception as e:
        st.error(f"Error saving data: {e}")

def load_vocab():
    default_data = {
        lvl: {
            "Chapter 1 - Basics": [
                {"english": "Good day", "german": "Guten Tag", "example_de": "Guten Tag, wie geht es Ihnen?", "example_en": "Good day, how are you?"},
                {"english": "Thank you", "german": "Danke", "example_de": "Danke für deine Hilfe!", "example_en": "Thank you for your help!"}
            ]
        } if lvl == "A1" else {}
        for lvl in LEVELS
    }
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                raw = json.load(f)
            if isinstance(raw, dict):
                cleaned = {lvl: {} for lvl in LEVELS}
                for lvl in LEVELS:
                    lvl_val = raw.get(lvl, {})
                    if not isinstance(lvl_val, dict): continue
                    for chap, words in lvl_val.items():
                        if isinstance(words, list):
                            cleaned[lvl][chap] = [normalize_item(w) for w in words if normalize_item(w)["english"] or normalize_item(w)["german"]]
                return cleaned
        except Exception as e:
            st.warning("Resetting corrupted data file.")
    save_vocab(default_data)
    return default_data

def evaluate_answer(user_input, target_german):
    clean_user = re.sub(r"[^a-zA-ZäöüÄÖÜß]", "", user_input.lower()).strip()
    clean_target = re.sub(r"[^a-zA-ZäöüÄÖÜß]", "", target_german.lower()).strip()
    if not clean_user: return "empty", 0.0
    ratio = difflib.SequenceMatcher(None, clean_user, clean_target).ratio()
    return ("correct" if ratio >= 0.6 else "wrong"), ratio

@st.cache_data(show_spinner=False)
def get_tts_audio(text, lang="de"):
    tts = gTTS(text=text, lang=lang)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()

# --- Session State Management ---
if "vocab_data" not in st.session_state: st.session_state.vocab_data = load_vocab()
if "screen" not in st.session_state: st.session_state.screen = "TitleScreen"
if "selected_level" not in st.session_state: st.session_state.selected_level = "A1"
if "selected_chapter" not in st.session_state: st.session_state.selected_chapter = None
if "current_page" not in st.session_state: st.session_state.current_page = 0
if "active_audio" not in st.session_state: st.session_state.active_audio = None

def go_to(screen_name, level=None, chapter=None):
    st.session_state.screen = screen_name
    if level is not None: st.session_state.selected_level = level
    if chapter is not None: st.session_state.selected_chapter = chapter
    st.session_state.active_audio = None

# --- Screen Navigation ---
if st.session_state.screen == "TitleScreen":
    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    st.markdown("<h2 style='text-align:center;'>German Vocabulary Practice</h2>", unsafe_allow_html=True)
    if st.button("START PRACTICE", type="primary", use_container_width=True):
        go_to("LevelScreen")
        st.rerun()

elif st.session_state.screen == "LevelScreen":
    st.markdown("<h3 style='text-align:center;'>Select a Level</h3>", unsafe_allow_html=True)
    for lvl in LEVELS:
        if st.button(f"{lvl}", key=f"lvl_{lvl}", use_container_width=True):
            go_to("ChapterScreen", level=lvl)
            st.rerun()
    if st.button("Back", use_container_width=True):
        go_to("TitleScreen")
        st.rerun()

elif st.session_state.screen == "ChapterScreen":
    lvl = st.session_state.selected_level
    st.markdown(f"<h3 style='text-align:center;'>Chapters: {lvl}</h3>", unsafe_allow_html=True)
    chapters = list(st.session_state.vocab_data.get(lvl, {}).keys())
    for chap in chapters:
        if st.button(f"📖 {chap}", key=f"chap_{chap}", use_container_width=True):
            go_to("PracticeScreen", level=lvl, chapter=chap)
            st.rerun()
    if st.button("Back", use_container_width=True):
        go_to("LevelScreen")
        st.rerun()

elif st.session_state.screen == "PracticeScreen":
    lvl = st.session_state.selected_level
    chap = st.session_state.selected_chapter
    words = st.session_state.vocab_data.get(lvl, {}).get(chap, [])

    PAGE_SIZE = 20
    total_pages = max(1, (len(words) + PAGE_SIZE - 1) // PAGE_SIZE)
    start_idx = st.session_state.current_page * PAGE_SIZE
    page_words = words[start_idx : start_idx + PAGE_SIZE]

    c_top_l, c_top_r = st.columns([4, 1])
    with c_top_l:
        st.markdown(f"<h4>🎯 Interactive Practice — {lvl}: {chap}</h4>", unsafe_allow_html=True)
    with c_top_r:
        if st.button("⬅ Back", use_container_width=True):
            go_to("ChapterScreen")
            st.rerun()

    # Play active audio if triggered
    if st.session_state.active_audio:
        st.audio(get_tts_audio(st.session_state.active_audio, lang="de"), format="audio/mp3", autoplay=True)

    # Ultra-Compact Row Loop
    for offset, item in enumerate(page_words):
        actual_idx = start_idx + offset
        input_key = f"ans_{lvl}_{chap}_{actual_idx}"
        if input_key not in st.session_state: st.session_state[input_key] = ""

        st.markdown('<div class="practice-row">', unsafe_allow_html=True)
        c1, c2, c3, c4, c5 = st.columns([2.5, 3.5, 0.5, 0.4, 0.4])
        with c1:
            st.markdown(f"<div class='eng-word-label'>{actual_idx + 1}. {item['english']}</div>", unsafe_allow_html=True)
        with c2:
            st.text_input("", key=input_key, label_visibility="collapsed", placeholder="Type German word...")
        with c3:
            status, _ = evaluate_answer(st.session_state[input_key], item["german"])
            if status == "correct":
                st.markdown(f"<div style='text-align:center; font-weight:800; color:#2ECC71;'>✓</div>", unsafe_allow_html=True)
            elif status == "wrong":
                st.markdown(f"<div style='text-align:center; font-weight:800; color:#E74C3C;'>✗</div>", unsafe_allow_html=True)
        with c4:
            if st.button("👁️", key=f"eye_{actual_idx}", help="Reveal", use_container_width=True):
                st.session_state[input_key] = item["german"]
                st.rerun()
        with c5:
            if st.button("👄", key=f"lip_{actual_idx}", help="Pronounce", use_container_width=True):
                st.session_state.active_audio = item["german"]
                st.rerun()
        st.markdown('</div>', unsafe_allow_html=True)

    st.markdown("---")
    page_tabs = [f"Page {i+1}" for i in range(total_pages)]
    selected_tab = st.radio("Jump to Page:", page_tabs, index=st.session_state.current_page, horizontal=True)
    new_page = int(selected_tab.split()[1]) - 1
    if new_page != st.session_state.current_page:
        st.session_state.current_page = new_page
        st.rerun()