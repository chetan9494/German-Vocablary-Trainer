==============================================================================
```python import difflib import io import json import os import re import streamlit as st from gtts import gTTS from reportlab.lib.pagesizes import A4 from reportlab.lib.styles import getSampleStyleSheet from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer

st.set_page_config( page_title="German Practice", page_icon="🇩🇪", layout="wide", initial_sidebar_state="collapsed", )

BG_COLOR = "#F4F1EA" # Soft Warm Beige OUTER_BG = "#EDE8DC" # Canvas Grid Background GRID_LINE = "#E4DEC9" # Subtle Graph Grid Lines CARD_BG = "#FFFFFF" # Pure White PRIMARY_COLOR = "#2C3E50" # Deep Slate Navy SECONDARY_COLOR = "#7F8C8D" # Muted Gray ACCENT_COLOR = "#3498DB" # Calming Blue SUCCESS_COLOR = "#2ECC71" # Soft Green ERROR_COLOR = "#E74C3C" # Soft Red TEXT_COLOR = "#2C3E50"

DATA_FILE = "vocab_data.json" LEVELS = ["A1", "A2", "B1", "B2", "C1", "C2"]

CUSTOM_CSS = ( "<style>" "/* Outer Graph-Paper Study Desk Background matching GermanApp Canvas */" f".stApp {{ background-color: {OUTER_BG}; " f"background-image: linear-gradient(to right, {GRID_LINE} 1px, transparent 1px), " f"linear-gradient(to bottom, {GRID_LINE} 1px, transparent 1px); " f"background-size: 80px 80px; color: {TEXT_COLOR}; font-family: 'Segoe UI', sans-serif; }}" "/* Centered 80% Study Container matching self.container */" f".block-container {{ max-width: 1050px !important; background-color: {BG_COLOR}; " "border: 1px solid #D1CFC7; border-radius: 16px; " "padding: 2.2rem 2.6rem 2.8rem 2.6rem !important; " "margin-top: 1.5rem !important; margin-bottom: 2rem !important; " "box-shadow: 0 8px 24px rgba(44, 62, 80, 0.08); }}" "/* Corner Decorative Study Icons matching draw_pencil & draw_book */" ".corner-decor { display: flex; justify-content: space-between; align-items: center; " "font-size: 1.25rem; opacity: 0.85; margin-bottom: 0.4rem; user-select: none; }" "/* White Card Rows matching InteractivePracticeRow */" f".practice-card {{ background-color: {CARD_BG}; border: 1px solid #D1CFC7; " "border-radius: 10px; padding: 12px 16px; margin-bottom: 10px; " "box-shadow: 0 2px 5px rgba(44, 62, 80, 0.04); " "transition: transform 0.15s ease, box-shadow 0.15s ease, border-color 0.15s ease; }}" f".practice-card:hover {{ border-color: {ACCENT_COLOR}; " "box-shadow: 0 4px 12px rgba(44, 62, 80, 0.09); }}" f".eng-word-label {{ font-size: 1.12rem; font-weight: 700; color: {PRIMARY_COLOR}; padding-top: 6px; }}" f".example-subtext {{ font-size: 0.88rem; color: #5D6D7E; background-color: #F9F8F6; " f"border-left: 3px solid {ACCENT_COLOR}; padding: 6px 10px; border-radius: 5px; margin-top: 6px; }}" "/* Centered Compact Symbol Buttons matching 👁️ 👄 🎙️ */" ".stButton > button { display: inline-flex !important; align-items: center !important; " "justify-content: center !important; text-align: center !important; " "border-radius: 8px !important; font-weight: 600 !important; " "font-family: 'Segoe UI Emoji', 'Segoe UI', sans-serif !important; " "transition: all 0.15s ease !important; }" "/* Clean Input Field matching tk.Entry (#F9F8F6) */" f".stTextInput > div > div > input {{ background-color: #F9F8F6 !important; color: {TEXT_COLOR} !important; " "border: 1px solid #D1CFC7 !important; border-radius: 8px !important; " "font-size: 1.05rem !important; padding: 8px 12px !important; }}" f".stTextInput > div > div > input:focus {{ border-color: {ACCENT_COLOR} !important; " "box-shadow: 0 0 0 2px rgba(52, 152, 219, 0.18) !important; }}" "</style>" ) st.markdown(CUSTOM_CSS, unsafe_allow_html=True)

def normalize_item(item): # Normalizes a vocabulary item into {english, german, example_de, example_en} with zero Hindi. if isinstance(item, dict): return { "english": str(item.get("english", "")).strip(), "german": str(item.get("german", "")).strip(), "example_de": str(item.get("example_de", "")).strip(), "example_en": str(item.get("example_en", "")).strip(), } return {"english": "", "german": str(item).strip(), "example_de": "", "example_en": ""}

def save_vocab(data): try: with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(data, f, indent=4, ensure_ascii=False) except Exception as e: st.error(f"Error saving data: {e}")

def load_vocab(): default_data = { lvl: ( { "Chapter 1 - Basics": [ { "english": "Good day", "german": "Guten Tag", "example_de": "Guten Tag, wie geht es Ihnen?", "example_en": "Good day, how are you?", }, { "english": "Thank you", "german": "Danke", "example_de": "Danke für deine Hilfe!", "example_en": "Thank you for your help!", }, { "english": "The book", "german": "das Buch", "example_de": "Ich lese jeden Abend ein Buch.", "example_en": "I read a book every evening.", }, ] } if lvl == "A1" else {} ) for lvl in LEVELS } if os.path.exists(DATA_FILE): try: with open(DATA_FILE, "r", encoding="utf-8") as f: raw = json.load(f) if isinstance(raw, dict): cleaned = {lvl: {} for lvl in LEVELS} for lvl in LEVELS: lvl_val = raw.get(lvl, {}) if not isinstance(lvl_val, dict): continue for chap, words in lvl_val.items(): if isinstance(words, list): cleaned[lvl][chap] = [ normalize_item(w) for w in words if normalize_item(w)["english"] or normalize_item(w)["german"] ] elif isinstance(words, dict): items = [] for eng, val in words.items(): if isinstance(val, dict): items.append( { "english": str(eng).strip(), "german": str(val.get("german", "")).strip(), "example_de": str(val.get("example_de", "")).strip(), "example_en": str(val.get("example_en", "")).strip(), } ) else: items.append( { "english": str(eng).strip(), "german": str(val).strip(), "example_de": "", "example_en": "", } ) cleaned[lvl][chap] = items return cleaned except Exception as e: st.warning(f"Reading file failed, resetting: {e}")

def clean_german_text(text): return re.sub(r"[^a-zA-ZäöüÄÖÜß]", "", text.lower()).strip()

def evaluate_answer(user_input, target_german): clean_user = clean_german_text(user_input) clean_target = clean_german_text(target_german) if not clean_user: return "empty", 0.0 ratio = difflib.SequenceMatcher(None, clean_user, clean_target).ratio() if ratio >= 0.6: return "correct", ratio return "wrong", ratio

@st.cache_data(show_spinner=False) def get_tts_audio(text, lang="de"): tts = gTTS(text=text, lang=lang) buf = io.BytesIO() tts.write_to_fp(buf) buf.seek(0) return buf.read()

def generate_chapter_pdf(level, chapter, word_list): buf = io.BytesIO() doc = SimpleDocTemplate(buf, pagesize=A4) styles = getSampleStyleSheet() story = [ Paragraph(f"German Vocabulary — {level} | {chapter}", styles["Title"]), Spacer(1, 14), ] for idx, item in enumerate(word_list, start=1): story.append( Paragraph(f"<b>{idx}. {item['english']}</b> — {item['german']}", styles["Heading3"]) ) if item.get("example_de"): story.append(Paragraph(f"DE: {item['example_de']}", styles["Normal"])) if item.get("example_en"): story.append(Paragraph(f"EN: {item['example_en']}", styles["Normal"])) story.append(Spacer(1, 8)) doc.build(story) buf.seek(0) return buf.read()

if "vocab_data" not in st.session_state: st.session_state.vocab_data = load_vocab() if "screen" not in st.session_state: st.session_state.screen = "TitleScreen" if "selected_level" not in st.session_state: st.session_state.selected_level = "A1" if "selected_chapter" not in st.session_state: st.session_state.selected_chapter = None if "active_audio" not in st.session_state: st.session_state.active_audio = None if "active_mic_idx" not in st.session_state: st.session_state.active_mic_idx = None

vocab_data = st.session_state.vocab_data

def go_to(screen_name, level=None, chapter=None): st.session_state.screen = screen_name if level is not None: st.session_state.selected_level = level if chapter is not None: st.session_state.selected_chapter = chapter st.session_state.active_audio = None st.session_state.active_mic_idx = None

st.markdown( '<div class="corner-decor"><span>✏️ ✏️</span><span>🇩🇪 German Practice</span><span>✏️ ✏️</span></div>', unsafe_allow_html=True, )

screen = st.session_state.screen

if screen == "TitleScreen": st.markdown("<div style='height: 70px;'></div>", unsafe_allow_html=True) st.markdown( f"<h1 style='text-align:center; color:{PRIMARY_COLOR}; font-size:2.6rem; font-weight:800;'>" "German Vocabulary Practice</h1>", unsafe_allow_html=True, ) st.markdown( f"<p style='text-align:center; color:{SECONDARY_COLOR}; font-size:1.05rem; margin-bottom:40px;'>" "Interactive CEFR Level & Chapter Trainer with Audio Pronunciation & Live Practice</p>", unsafe_allow_html=True, ) col_l, col_c, col_r = st.columns([2, 1.5, 2]) with col_c: if st.button("START PRACTICE", type="primary", use_container_width=True): go_to("LevelScreen") st.rerun() st.markdown("<div style='height: 70px;'></div>", unsafe_allow_html=True)

elif screen == "LevelScreen": st.markdown( f"<h2 style='text-align:center; color:{PRIMARY_COLOR}; margin-bottom:24px;'>Select a Level</h2>", unsafe_allow_html=True, ) for lvl in LEVELS: chap_count = len(vocab_data.get(lvl, {})) col_l, col_c, col_r = st.columns([2, 1.6, 2]) with col_c: if st.button(f"{lvl} ({chap_count} chapters)", key=f"lvl_{lvl}", use_container_width=True): go_to("ChapterScreen", level=lvl) st.rerun()

elif screen == "ChapterScreen": lvl = st.session_state.selected_level st.markdown( f"<h2 style='text-align:center; color:{PRIMARY_COLOR}; margin-bottom:20px;'>Chapters: {lvl}</h2>", unsafe_allow_html=True, )

elif screen == "LevelMenuScreen": lvl = st.session_state.selected_level chap = st.session_state.selected_chapter words = vocab_data.get(lvl, {}).get(chap, [])

elif screen == "PracticeScreen": lvl = st.session_state.selected_level chap = st.session_state.selected_chapter words = vocab_data.get(lvl, {}).get(chap, [])

elif screen == "VocabListScreen": lvl = st.session_state.selected_level chap = st.session_state.selected_chapter words = vocab_data.get(lvl, {}).get(chap, [])

elif screen == "AddVocabScreen": lvl = st.session_state.selected_level chap = st.session_state.selected_chapter

st.markdown( '<div class="corner-decor" style="margin-top:1.5rem;"><span>📘 📙</span><span>Study Mode</span><span>📗 📕</span></div>', unsafe_allow_html=True, )

```