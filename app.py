import difflib
import io
import json
import os
import re
import urllib.parse
import streamlit as st
import streamlit.components.v1 as components
from gtts import gTTS
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

# --- Page Config & Study-Friendly Color Palette ---

st.set_page_config(
    page_title="German Practice",
    page_icon="🇩🇪",
    layout="wide",
    initial_sidebar_state="collapsed",
)

BG_COLOR = "#F4F1EA"
OUTER_BG = "#EDE8DC"
GRID_LINE = "#E4DEC9"
CARD_BG = "#FFFFFF"
PRIMARY_COLOR = "#2C3E50"
SECONDARY_COLOR = "#7F8C8D"
ACCENT_COLOR = "#3498DB"
SUCCESS_COLOR = "#2ECC71"
ERROR_COLOR = "#E74C3C"
TEXT_COLOR = "#2C3E50"

DATA_FILE = "vocab_data.json"
LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]
SCREENS = {
    "TitleScreen",
    "LevelScreen",
    "ChapterScreen",
    "LevelMenuScreen",
    "PracticeScreen",
    "VocabListScreen",
    "AddVocabScreen",
}

# --- Custom CSS (Zero Gap Between Rows + All Features Intact) ---

CUSTOM_CSS = (
    "<style>"
    f".stApp {{ background-color: {OUTER_BG}; "
    f"background-image: linear-gradient(to right, {GRID_LINE} 1px, transparent 1px), "
    f"linear-gradient(to bottom, {GRID_LINE} 1px, transparent 1px); "
    f"background-size: 80px 80px; color: {TEXT_COLOR}; font-family: 'Segoe UI', sans-serif; }}"
    f".block-container {{ max-width: 1100px !important; background-color: {BG_COLOR}; "
    "border: 1px solid #D1CFC7; border-radius: 14px; "
    "padding: 1.2rem 1.8rem 1.5rem 1.8rem !important; "
    "margin-top: 0.8rem !important; margin-bottom: 1rem !important; "
    "box-shadow: 0 6px 18px rgba(44, 62, 80, 0.07); }}"
    ".corner-decor { display: flex; justify-content: space-between; align-items: center; "
    "font-size: 1.15rem; opacity: 0.85; margin-bottom: 0.2rem; user-select: none; }"
    "[data-testid='stVerticalBlock'] { gap: 0.15rem !important; }"
    "[data-testid='stHorizontalBlock'] { "
    f"background-color: {CARD_BG}; border: 1px solid #D1CFC7; border-radius: 5px; "
    "padding: 2px 6px !important; margin: 0px !important; align-items: center !important; "
    "gap: 0.35rem !important; }"
    f"[data-testid='stHorizontalBlock']:hover {{ border-color: {ACCENT_COLOR}; }}"
    "[data-testid='column'] { padding: 0px !important; margin: 0px !important; }"
    f".eng-word-label {{ font-size: 0.96rem; font-weight: 700; color: {PRIMARY_COLOR}; "
    "margin: 0px !important; padding: 2px 4px !important; line-height: 1.2 !important; }}"
    f".example-subtext {{ font-size: 0.80rem; color: #5D6D7E; background-color: #F9F8F6; "
    f"border-left: 3px solid {ACCENT_COLOR}; padding: 2px 8px; border-radius: 3px; "
    "margin: 0px 0px 3px 0px !important; line-height: 1.25 !important; }}"
    ".stButton > button { display: inline-flex !important; align-items: center !important; "
    "justify-content: center !important; text-align: center !important; "
    "border-radius: 6px !important; font-weight: 600 !important; "
    "padding: 2px 8px !important; min-height: 28px !important; height: 28px !important; "
    "font-family: 'Segoe UI Emoji', 'Segoe UI', sans-serif !important; "
    "transition: all 0.12s ease !important; }"
    ".stTextInput { margin: 0px !important; padding: 0px !important; }"
    ".stTextInput > div { margin: 0px !important; padding: 0px !important; }"
    f".stTextInput > div > div > input {{ background-color: #F9F8F6 !important; color: {TEXT_COLOR} !important; "
    "border: 1px solid #D1CFC7 !important; border-radius: 5px !important; "
    "font-size: 0.95rem !important; padding: 2px 8px !important; "
    "min-height: 28px !important; height: 28px !important; margin: 0px !important; }}"
    f".stTextInput > div > div > input:focus {{ border-color: {ACCENT_COLOR} !important; "
    "box-shadow: 0 0 0 2px rgba(52, 152, 219, 0.18) !important; }}"
    "</style>"
)
st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

# --- Auto-Stop Web Speech API HTML Component (Smooth Query Sync Without Full Reload) ---


def auto_stop_mic_component(idx, actual_idx):
    return components.html(
        f"""
        <button id="btn-{idx}" style="
            background-color: {PRIMARY_COLOR};
            color: white; border: none; padding: 4px 8px;
            border-radius: 5px; cursor: pointer; font-family: sans-serif; font-size: 13px;
            width: 100%; height: 28px; font-weight: 600;
        ">🎙️ Speak</button>
        <script>
        (function() {{
            const btn = document.getElementById('btn-{idx}');
            const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;
            if (!SpeechRecognition) {{
                btn.innerText = "Not Supported";
                return;
            }}
            const recognition = new SpeechRecognition();
            recognition.lang = 'de-DE';
            recognition.interimResults = false;
            recognition.maxAlternatives = 1;

            recognition.onstart = () => {{
                btn.innerText = "🔴 Listening...";
                btn.style.backgroundColor = "#E74C3C";
            }};

            recognition.onresult = (event) => {{
                const transcript = event.results[0][0].transcript;
                try {{ recognition.stop(); }} catch(e) {{}}
                btn.innerText = "✓ Checked";
                btn.style.backgroundColor = "#2ECC71";

                const url = new URL(window.parent.location.href);
                url.searchParams.set('spoken_word', transcript);
                url.searchParams.set('spoken_idx', '{actual_idx}');
                window.parent.history.replaceState({{}}, '', url.toString());
                window.parent.dispatchEvent(new PopStateEvent('popstate'));
            }};

            recognition.onerror = () => {{
                try {{ recognition.stop(); }} catch(e) {{}}
                btn.innerText = "Retry";
                btn.style.backgroundColor = "#E74C3C";
                setTimeout(() => {{
                    btn.innerText = "🎙️ Speak";
                    btn.style.backgroundColor = "{PRIMARY_COLOR}";
                }}, 1500);
            }};

            recognition.onend = () => {{
                btn.innerText = "🎙️ Speak";
                btn.style.backgroundColor = "{PRIMARY_COLOR}";
            }};

            btn.onclick = () => {{
                try {{
                    recognition.start();
                }} catch(err) {{
                    try {{ recognition.stop(); }} catch(e) {{}}
                }}
            }};
        }})();
        </script>
        """,
        height=32,
    )


# --- Data Persistence ---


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
        lvl: (
            {
                "Chapter 1 - Basics": [
                    {
                        "english": "Good day",
                        "german": "Guten Tag",
                        "example_de": "Guten Tag, wie geht es Ihnen?",
                        "example_en": "Good day, how are you?",
                    },
                    {
                        "english": "Thank you",
                        "german": "Danke",
                        "example_de": "Danke für deine Hilfe!",
                        "example_en": "Thank you for your help!",
                    },
                    {
                        "english": "The book",
                        "german": "das Buch",
                        "example_de": "Ich lese jeden Abend ein Buch.",
                        "example_en": "I read a book every evening.",
                    },
                ]
            }
            if lvl == "A1"
            else {}
        )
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
                    if not isinstance(lvl_val, dict):
                        continue
                    for chap, words in lvl_val.items():
                        if isinstance(words, list):
                            cleaned[lvl][chap] = [
                                normalize_item(w)
                                for w in words
                                if normalize_item(w)["english"] or normalize_item(w)["german"]
                            ]
                        elif isinstance(words, dict):
                            items = []
                            for eng, val in words.items():
                                if isinstance(val, dict):
                                    items.append(
                                        {
                                            "english": str(eng).strip(),
                                            "german": str(val.get("german", "")).strip(),
                                            "example_de": str(val.get("example_de", "")).strip(),
                                            "example_en": str(val.get("example_en", "")).strip(),
                                        }
                                    )
                                else:
                                    items.append(
                                        {
                                            "english": str(eng).strip(),
                                            "german": str(val).strip(),
                                            "example_de": "",
                                            "example_en": "",
                                        }
                                    )
                            cleaned[lvl][chap] = items
                return cleaned
        except Exception as e:
            st.warning(f"Reading file failed, resetting: {e}")

    save_vocab(default_data)
    return default_data


# --- Answer Checking Logic ---


def clean_german_text(text):
    return re.sub(r"[^a-zA-ZäöüÄÖÜß]", "", text.lower()).strip()


def evaluate_answer(user_input, target_german):
    clean_user = clean_german_text(user_input)
    clean_target = clean_german_text(target_german)
    if not clean_user:
        return "empty", 0.0
    ratio = difflib.SequenceMatcher(None, clean_user, clean_target).ratio()
    if ratio >= 0.6:
        return "correct", ratio
    return "wrong", ratio


# --- Audio Pronunciation (gTTS) & PDF Export Helpers ---


@st.cache_data(show_spinner=False)
def get_tts_audio(text, lang="de"):
    if not text or not str(text).strip():
        return None
    tts = gTTS(text=str(text).strip(), lang=lang)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()


def generate_chapter_pdf(level, chapter, word_list):
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4)
    styles = getSampleStyleSheet()
    story = [
        Paragraph(f"German Vocabulary — {level} | {chapter}", styles["Title"]),
        Spacer(1, 14),
    ]
    for idx, item in enumerate(word_list, start=1):
        story.append(
            Paragraph(f"<b>{idx}. {item['english']}</b> — {item['german']}", styles["Heading3"])
        )
        if item.get("example_de"):
            story.append(Paragraph(f"DE: {item['example_de']}", styles["Normal"]))
        if item.get("example_en"):
            story.append(Paragraph(f"EN: {item['example_en']}", styles["Normal"]))
        story.append(Spacer(1, 8))
    doc.build(story)
    buf.seek(0)
    return buf.read()


# --- Callback Helpers (Prevents Widget State Conflicts) ---


def set_input_value(key, value):
    st.session_state[key] = value


def set_active_audio(label, text):
    if text and str(text).strip():
        st.session_state.active_audio = (str(label).strip(), str(text).strip())


# --- Session State & URL Query Sync (Auto-Refresh on Browser Back/Forward) ---

if "vocab_data" not in st.session_state:
    st.session_state.vocab_data = load_vocab()
if "screen" not in st.session_state:
    st.session_state.screen = "TitleScreen"
if "selected_level" not in st.session_state:
    st.session_state.selected_level = "A1"
if "selected_chapter" not in st.session_state:
    st.session_state.selected_chapter = None
if "current_page" not in st.session_state:
    st.session_state.current_page = 0
if "active_audio" not in st.session_state:
    st.session_state.active_audio = None

vocab_data = st.session_state.vocab_data

# --- Check for Voice Input from Query Params ---
spoken_word_param = st.query_params.get("spoken_word")
spoken_idx_param = st.query_params.get("spoken_idx")

if spoken_word_param and spoken_idx_param:
    decoded_word = urllib.parse.unquote(spoken_word_param).strip()
    try:
        parsed_idx = int(spoken_idx_param)
        st.session_state["pending_spoken_word"] = (parsed_idx, decoded_word)
    except ValueError:
        pass
    if "spoken_word" in st.query_params:
        del st.query_params["spoken_word"]
    if "spoken_idx" in st.query_params:
        del st.query_params["spoken_idx"]
    st.rerun()


def sync_url_params():
    params = {"screen": st.session_state.screen}
    if st.session_state.screen != "TitleScreen":
        params["level"] = st.session_state.selected_level
    if (
        st.session_state.screen in {"LevelMenuScreen", "PracticeScreen", "VocabListScreen", "AddVocabScreen"}
        and st.session_state.selected_chapter
    ):
        params["chapter"] = st.session_state.selected_chapter
    if st.session_state.screen == "PracticeScreen":
        params["page"] = str(st.session_state.current_page)
    st.query_params.clear()
    for k, v in params.items():
        st.query_params[k] = v


def read_url_params():
    qp = st.query_params
    qp_screen = qp.get("screen")
    qp_level = qp.get("level")
    qp_chapter = qp.get("chapter")
    qp_page = qp.get("page")

    if qp_screen in SCREENS:
        if qp_level in LEVELS:
            st.session_state.selected_level = qp_level
        if qp_chapter and qp_chapter in vocab_data.get(st.session_state.selected_level, {}):
            st.session_state.selected_chapter = qp_chapter
        elif qp_screen in {"LevelMenuScreen", "PracticeScreen", "VocabListScreen", "AddVocabScreen"}:
            chapters_avail = list(vocab_data.get(st.session_state.selected_level, {}).keys())
            st.session_state.selected_chapter = chapters_avail[0] if chapters_avail else None
            if not st.session_state.selected_chapter:
                qp_screen = "ChapterScreen"

        if qp_page and qp_page.isdigit():
            st.session_state.current_page = max(0, int(qp_page))
        elif qp_screen != "PracticeScreen":
            st.session_state.current_page = 0

        st.session_state.screen = qp_screen


_qp_screen = st.query_params.get("screen")
_qp_level = st.query_params.get("level")
_qp_chapter = st.query_params.get("chapter")
_qp_page = st.query_params.get("page")

if _qp_screen in SCREENS and (
    _qp_screen != st.session_state.screen
    or (_qp_level in LEVELS and _qp_level != st.session_state.selected_level)
    or (_qp_chapter is not None and _qp_chapter != st.session_state.selected_chapter)
    or (_qp_page is not None and _qp_page.isdigit() and int(_qp_page) != st.session_state.current_page)
):
    read_url_params()
    st.session_state.active_audio = None
    sync_url_params()
    st.rerun()
else:
    sync_url_params()


def go_to(screen_name, level=None, chapter=None, page=None):
    st.session_state.screen = screen_name
    if level is not None:
        st.session_state.selected_level = level
    if chapter is not None:
        st.session_state.selected_chapter = chapter
    if page is not None:
        st.session_state.current_page = page
    elif screen_name != "PracticeScreen":
        st.session_state.current_page = 0
    st.session_state.active_audio = None
    sync_url_params()


st.markdown(
    '<div class="corner-decor"><span>✏️ ✏️</span><span>🇩🇪 German Practice</span><span>✏️ ✏️</span></div>',
    unsafe_allow_html=True,
)

screen = st.session_state.screen

# ==============================================================================
# SCREEN 1: TitleScreen
# ==============================================================================

if screen == "TitleScreen":
    st.markdown("<div style='height: 50px;'></div>", unsafe_allow_html=True)
    st.markdown(
        f"<h1 style='text-align:center; color:{PRIMARY_COLOR}; font-size:2.4rem; font-weight:800;'>"
        "German Vocabulary Practice</h1>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<p style='text-align:center; color:{SECONDARY_COLOR}; font-size:1.05rem; margin-bottom:30px;'>"
        "Interactive CEFR Level & Chapter Trainer with Audio Pronunciation & Live Practice</p>",
        unsafe_allow_html=True,
    )
    col_l, col_c, col_r = st.columns([2, 1.5, 2])
    with col_c:
        if st.button("START PRACTICE", type="primary", use_container_width=True):
            go_to("LevelScreen")
            st.rerun()
    st.markdown("<div style='height: 50px;'></div>", unsafe_allow_html=True)

# ==============================================================================
# SCREEN 2: LevelScreen
# ==============================================================================

elif screen == "LevelScreen":
    st.markdown(
        f"<h2 style='text-align:center; color:{PRIMARY_COLOR}; margin-bottom:18px;'>Select a Level</h2>",
        unsafe_allow_html=True,
    )
    for lvl in LEVELS:
        chap_count = len(vocab_data.get(lvl, {}))
        col_l, col_c, col_r = st.columns([2, 1.6, 2])
        with col_c:
            if st.button(f"{lvl}  ({chap_count} chapters)", key=f"lvl_{lvl}", use_container_width=True):
                go_to("ChapterScreen", level=lvl)
                st.rerun()

    st.markdown("<div style='height: 16px;'></div>", unsafe_allow_html=True)
    col_l, col_c, col_r = st.columns([2.3, 1, 2.3])
    with col_c:
        if st.button("Back", key="back_to_title", use_container_width=True):
            go_to("TitleScreen")
            st.rerun()

# ==============================================================================
# SCREEN 3: ChapterScreen
# ==============================================================================

elif screen == "ChapterScreen":
    lvl = st.session_state.selected_level
    st.markdown(
        f"<h2 style='text-align:center; color:{PRIMARY_COLOR}; margin-bottom:16px;'>Chapters: {lvl}</h2>",
        unsafe_allow_html=True,
    )

    chapters = list(vocab_data.get(lvl, {}).keys())
    if not chapters:
        st.info(f"No chapters in {lvl} yet. Click '+ Add New Chapter' below to create one.")
    else:
        for chap in chapters:
            word_count = len(vocab_data[lvl][chap])
            c1, c2, c3 = st.columns([1.2, 3.6, 1.2])
            with c2:
                b_col, del_col = st.columns([5, 1])
                with b_col:
                    if st.button(
                        f"📖 {chap} ({word_count} words)",
                        key=f"open_chap_{lvl}_{chap}",
                        use_container_width=True,
                    ):
                        go_to("LevelMenuScreen", level=lvl, chapter=chap)
                        st.rerun()
                with del_col:
                    if st.button("🗑️", key=f"del_chap_{lvl}_{chap}", help="Delete chapter", use_container_width=True):
                        del vocab_data[lvl][chap]
                        save_vocab(vocab_data)
                        st.rerun()

    st.markdown("---")
    c1, c2, c3 = st.columns([1.2, 3.6, 1.2])
    with c2:
        with st.expander("➕ Add New Chapter", expanded=not bool(chapters)):
            new_chap = st.text_input("New Chapter Name", key=f"new_chap_{lvl}")
            if st.button("Create Chapter", type="primary", use_container_width=True):
                clean_name = new_chap.strip()
                if not clean_name:
                    st.warning("Please enter a chapter name.")
                elif clean_name in vocab_data[lvl]:
                    st.warning("Chapter already exists in this level.")
                else:
                    vocab_data[lvl][clean_name] = []
                    save_vocab(vocab_data)
                    st.success(f"Chapter '{clean_name}' added!")
                    st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    col_l, col_c, col_r = st.columns([2.3, 1, 2.3])
    with col_c:
        if st.button("Back", key="back_to_levels", use_container_width=True):
            go_to("LevelScreen")
            st.rerun()

# ==============================================================================
# SCREEN 4: LevelMenuScreen
# ==============================================================================

elif screen == "LevelMenuScreen":
    lvl = st.session_state.selected_level
    chap = st.session_state.selected_chapter
    words = vocab_data.get(lvl, {}).get(chap, [])

    st.markdown(
        f"<h2 style='text-align:center; color:{PRIMARY_COLOR}; margin-bottom:4px;'>{lvl} — {chap}</h2>",
        unsafe_allow_html=True,
    )
    st.markdown(
        f"<p style='text-align:center; color:{SECONDARY_COLOR}; margin-bottom:20px;'>"
        f"Total Vocabulary Words: <b>{len(words)}</b></p>",
        unsafe_allow_html=True,
    )

    col_l, col_c, col_r = st.columns([1.6, 2.8, 1.6])
    with col_c:
        if st.button("🎯 Start Practice (Interactive List)", type="primary", use_container_width=True):
            go_to("PracticeScreen")
            st.rerun()

        if st.button("📚 View Vocabulary List & Examples", use_container_width=True):
            go_to("VocabListScreen")
            st.rerun()

        if st.button("➕ Add / Bulk Import Vocabulary", use_container_width=True):
            go_to("AddVocabScreen")
            st.rerun()

        if words:
            pdf_bytes = generate_chapter_pdf(lvl, chap, words)
            st.download_button(
                label="📄 Export Chapter as PDF",
                data=pdf_bytes,
                file_name=f"{lvl}_{chap.replace(' ', '_')}.pdf",
                mime="application/pdf",
                use_container_width=True,
            )

        st.markdown("<div style='height: 12px;'></div>", unsafe_allow_html=True)
        if st.button("Back to Chapters", use_container_width=True):
            go_to("ChapterScreen")
            st.rerun()

# ==============================================================================
# SCREEN 5: PracticeScreen (Auto-Stop Mic + Instant Evaluation)
# ==============================================================================

elif screen == "PracticeScreen":
    lvl = st.session_state.selected_level
    chap = st.session_state.selected_chapter
    words = vocab_data.get(lvl, {}).get(chap, [])

    PAGE_SIZE = 25
    total_items = len(words)
    total_pages = (total_items + PAGE_SIZE - 1) // PAGE_SIZE if total_items > 0 else 1
    if st.session_state.current_page >= total_pages:
        st.session_state.current_page = 0

    top_l, top_r = st.columns([4, 1.2])
    with top_l:
        st.markdown(f"### 🎯 Interactive Practice — {lvl}: {chap}")
        st.caption(
            f"Page {st.session_state.current_page + 1} of {total_pages} ({PAGE_SIZE} words/page). "
            "Type German word, or click Speak to pronounce (stops automatically)."
        )
    with top_r:
        if st.button("⬅ Back to Menu", use_container_width=True):
            go_to("LevelMenuScreen")
            st.rerun()

    if not words:
        st.warning("This chapter has no words yet. Go to 'Add / Bulk Import Vocabulary' first.")
        st.stop()

    start_idx = st.session_state.current_page * PAGE_SIZE
    end_idx = min(start_idx + PAGE_SIZE, total_items)
    page_words = words[start_idx:end_idx]

    if "pending_spoken_word" in st.session_state:
        spoken_idx, spoken_text = st.session_state.pop("pending_spoken_word")
        target_item = words[spoken_idx] if 0 <= spoken_idx < total_items else None
        if target_item:
            input_k = f"ans_{lvl}_{chap}_{spoken_idx}"
            sp_stat, _ = evaluate_answer(spoken_text, target_item["german"])
            st.session_state[input_k] = target_item["german"] if sp_stat == "correct" else spoken_text
            if sp_stat == "correct":
                st.success(f"सही उच्चारण! सुना गया: '{spoken_text}' → '{target_item['german']}'")
            else:
                st.warning(f"सुना गया: '{spoken_text}' | सही शब्द: '{target_item['german']}'")

    def reveal_current_page():
        for idx in range(start_idx, end_idx):
            st.session_state[f"ans_{lvl}_{chap}_{idx}"] = words[idx]["german"]

    def clear_current_page():
        for idx in range(start_idx, end_idx):
            st.session_state[f"ans_{lvl}_{chap}_{idx}"] = ""
        st.session_state.active_audio = None

    bar1, bar2, bar3, bar4 = st.columns([1.8, 1.1, 1.1, 1.2])
    with bar1:
        show_examples = st.checkbox("Show Example Sentences", value=False, key=f"show_ex_{lvl}_{chap}")
    with bar2:
        st.button("👁️ Reveal Page", use_container_width=True, on_click=reveal_current_page)
    with bar3:
        st.button("🔄 Clear Page", use_container_width=True, on_click=clear_current_page)

    if st.session_state.active_audio and isinstance(st.session_state.active_audio, tuple):
        audio_label, audio_text = st.session_state.active_audio
        audio_bytes = get_tts_audio(audio_text, lang="de")
        if audio_bytes:
            st.info(f"🔊 Pronouncing: **{audio_label}**")
            st.audio(audio_bytes, format="audio/mp3", autoplay=True)

    correct_count = 0

    for offset, item in enumerate(page_words):
        actual_idx = start_idx + offset
        input_key = f"ans_{lvl}_{chap}_{actual_idx}"
        if input_key not in st.session_state:
            st.session_state[input_key] = ""

        c_eng, c_inp, c_stat, c_eye, c_lip, c_mic = st.columns([2.2, 2.9, 0.4, 0.5, 0.5, 1.2])

        with c_eng:
            st.markdown(f"<div class='eng-word-label'>{actual_idx + 1}. {item['english']}</div>", unsafe_allow_html=True)

        with c_inp:
            user_val = st.text_input(
                f"German for {item['english']}",
                key=input_key,
                label_visibility="collapsed",
                placeholder="Type German word...",
            )

        status, _ = evaluate_answer(user_val, item["german"])
        if status == "correct":
            correct_count += 1

        with c_stat:
            if status == "correct":
                st.markdown(
                    f"<div style='text-align:center; font-size:1.25rem; font-weight:800; color:{SUCCESS_COLOR}; line-height:1.1;'>✓</div>",
                    unsafe_allow_html=True,
                )
            elif status == "wrong":
                st.markdown(
                    f"<div style='text-align:center; font-size:1.25rem; font-weight:800; color:{ERROR_COLOR}; line-height:1.1;'>✗</div>",
                    unsafe_allow_html=True,
                )

        with c_eye:
            st.button(
                "👁️",
                key=f"eye_{lvl}_{chap}_{actual_idx}",
                help="Reveal German answer",
                use_container_width=True,
                on_click=set_input_value,
                args=(input_key, item["german"]),
            )

        with c_lip:
            st.button(
                "👄",
                key=f"lip_{lvl}_{chap}_{actual_idx}",
                help="Pronounce German word",
                use_container_width=True,
                on_click=set_active_audio,
                args=(item["german"], item["german"]),
            )

        with c_mic:
            auto_stop_mic_component(actual_idx, actual_idx)

        if show_examples and (item.get("example_de") or item.get("example_en")):
            ex_parts = []
            if item.get("example_de"):
                ex_parts.append(f"🇩🇪 <b>{item['example_de']}</b>")
            if item.get("example_en"):
                ex_parts.append(f"🇬🇧 {item['example_en']}")
            st.markdown(
                f"<div class='example-subtext'>{'  |  '.join(ex_parts)}</div>",
                unsafe_allow_html=True,
            )

    with bar4:
        st.markdown(
            f"<div style='text-align:right; font-weight:700; font-size:0.95rem; padding-top:4px;'>"
            f"Score: {correct_count} / {len(page_words)}</div>",
            unsafe_allow_html=True,
        )

    if total_pages > 1:
        st.markdown("---")
        page_tabs = [f"Page {i+1}" for i in range(total_pages)]
        selected_tab = st.radio(
            "Jump to Page:",
            page_tabs,
            index=st.session_state.current_page,
            horizontal=True,
            key=f"page_tabs_{lvl}_{chap}",
        )
        new_page_idx = int(selected_tab.split(" ")[1]) - 1
        if new_page_idx != st.session_state.current_page:
            go_to("PracticeScreen", page=new_page_idx)
            st.rerun()

    st.markdown("<div style='height: 10px;'></div>", unsafe_allow_html=True)
    if st.button("⬅ Back to Menu", key="back_from_practice_bottom", use_container_width=True):
        go_to("LevelMenuScreen")
        st.rerun()

# ==============================================================================
# SCREEN 6: VocabListScreen
# ==============================================================================

elif screen == "VocabListScreen":
    lvl = st.session_state.selected_level
    chap = st.session_state.selected_chapter
    words = vocab_data.get(lvl, {}).get(chap, [])

    top_l, top_r = st.columns([4, 1.2])
    with top_l:
        st.markdown(f"### 📚 Vocabulary List — {lvl}: {chap}")
    with top_r:
        if st.button("⬅ Back to Menu", use_container_width=True):
            go_to("LevelMenuScreen")
            st.rerun()

    if st.session_state.active_audio and isinstance(st.session_state.active_audio, tuple):
        audio_label, audio_text = st.session_state.active_audio
        audio_bytes = get_tts_audio(audio_text, lang="de")
        if audio_bytes:
            st.info(f"🔊 Playing: **{audio_label}**")
            st.audio(audio_bytes, format="audio/mp3", autoplay=True)

    if not words:
        st.info("No words in this chapter yet.")
    else:
        for idx, item in enumerate(words):
            c1, c2, c3, c4 = st.columns([3.8, 0.55, 0.55, 0.55])
            with c1:
                st.markdown(
                    f"<div class='eng-word-label'>{idx + 1}. {item['english']}  →  "
                    f"<span style='color:{ACCENT_COLOR};'>{item['german']}</span></div>",
                    unsafe_allow_html=True,
                )
            with c2:
                st.button(
                    "👄",
                    key=f"list_word_tts_{idx}",
                    help="Pronounce German word",
                    use_container_width=True,
                    on_click=set_active_audio,
                    args=(item["german"], item["german"]),
                )
            with c3:
                if item.get("example_de"):
                    st.button(
                        "🔊",
                        key=f"list_ex_tts_{idx}",
                        help="Pronounce German sentence",
                        use_container_width=True,
                        on_click=set_active_audio,
                        args=(item["example_de"], item["example_de"]),
                    )
            with c4:
                if st.button("🗑️", key=f"list_del_{idx}", help="Delete word", use_container_width=True):
                    vocab_data[lvl][chap].pop(idx)
                    save_vocab(vocab_data)
                    st.rerun()

            if item.get("example_de") or item.get("example_en"):
                ex_lines = []
                if item.get("example_de"):
                    ex_lines.append(f"🇩🇪 {item['example_de']}")
                if item.get("example_en"):
                    ex_lines.append(f"🇬🇧 {item['example_en']}")
                st.markdown(
                    f"<div class='example-subtext'>{'  |  '.join(ex_lines)}</div>",
                    unsafe_allow_html=True,
                )

# ==============================================================================
# SCREEN 7: AddVocabScreen
# ==============================================================================

elif screen == "AddVocabScreen":
    lvl = st.session_state.selected_level
    chap = st.session_state.selected_chapter

    top_l, top_r = st.columns([4, 1.2])
    with top_l:
        st.markdown(f"### ➕ Add Vocabulary — {lvl}: {chap}")
    with top_r:
        if st.button("⬅ Back to Menu", use_container_width=True):
            go_to("LevelMenuScreen")
            st.rerun()

    tab_single, tab_bulk = st.tabs(["Single Word Entry", "Bulk Paste Import"])

    with tab_single:
        with st.form("add_single_word_form", clear_on_submit=True):
            eng = st.text_input("English Meaning *")
            ger = st.text_input("German Word / Phrase *")
            ex_de = st.text_input("German Example Sentence (Optional)")
            ex_en = st.text_input("English Example Translation (Optional)")
            submitted = st.form_submit_button("Save Word", type="primary", use_container_width=True)
            if submitted:
                if not eng.strip() or not ger.strip():
                    st.error("Both English meaning and German word are required.")
                else:
                    vocab_data[lvl][chap].append(
                        {
                            "english": eng.strip(),
                            "german": ger.strip(),
                            "example_de": ex_de.strip(),
                            "example_en": ex_en.strip(),
                        }
                    )
                    save_vocab(vocab_data)
                    st.success(f"Added '{eng.strip()} → {ger.strip()}'!")

    with tab_bulk:
        st.caption(
            "Paste one entry per line in either format:\n"
            "English - German  OR  English | German | German Example | English Example"
        )
        bulk_text = st.text_area(
            "Vocabulary Lines",
            height=180,
            placeholder="Apple - der Apfel\nWater | das Wasser | Ich trinke Wasser. | I drink water.",
        )
        if st.button("Import All Lines", type="primary", use_container_width=True):
            added = 0
            for raw_line in bulk_text.splitlines():
                line = raw_line.strip()
                if not line:
                    continue
                if "|" in line:
                    parts = [p.strip() for p in line.split("|")]
                    if len(parts) >= 2 and parts[0] and parts[1]:
                        vocab_data[lvl][chap].append(
                            {
                                "english": parts[0],
                                "german": parts[1],
                                "example_de": parts[2] if len(parts) > 2 else "",
                                "example_en": parts[3] if len(parts) > 3 else "",
                            }
                        )
                        added += 1
                elif "-" in line:
                    eng_part, ger_part = line.split("-", 1)
                    if eng_part.strip() and ger_part.strip():
                        vocab_data[lvl][chap].append(
                            {
                                "english": eng_part.strip(),
                                "german": ger_part.strip(),
                                "example_de": "",
                                "example_en": "",
                            }
                        )
                        added += 1
            if added:
                save_vocab(vocab_data)
                st.success(f"Successfully imported {added} words!")
            else:
                st.warning("No valid lines found. Check the separator format ('-' or '|').")

st.markdown(
    '<div class="corner-decor" style="margin-top:1rem;"><span>📘 📙</span><span>Study Mode</span><span>📗 📕</span></div>',
    unsafe_allow_html=True,
)