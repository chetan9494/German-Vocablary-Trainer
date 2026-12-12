import json
import os
from io import BytesIO
import streamlit as st
from gtts import gTTS

st.set_page_config(
    page_title="German Vocabulary Trainer",
    page_icon="🇩🇪",
    layout="wide",
)

DATA_FILE = "vocab_data.json"

DEFAULT_DATA = {
    "A1": {
        "Kapitel 1 – Begrüßung": [
            {
                "de": "Guten Morgen",
                "en": "Good morning",
                "hi": "सुप्रभात",
                "ex_de": "Guten Morgen, wie geht es dir?",
                "ex_hi": "सुप्रभात, तुम्हारा क्या हाल है?",
                "ex_en": "Good morning, how are you?",
            },
            {
                "de": "Danke schön",
                "en": "Thank you very much",
                "hi": "बहुत धन्यवाद",
                "ex_de": "Danke schön für deine Hilfe.",
                "ex_hi": "तुम्हारी मदद के लिए बहुत धन्यवाद।",
                "ex_en": "Thank you very much for your help.",
            },
        ]
    }
}


def load_vocab():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict) and data:
                    return data
        except Exception as e:
            st.warning(f"vocab_data.json पढ़ने में समस्या आई, डिफ़ॉल्ट डेटा लोड किया जा रहा है: {e}")
    return DEFAULT_DATA.copy()


def save_vocab(data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def speak_german(text: str) -> BytesIO:
    tts = gTTS(text=text, lang="de")
    audio_fp = BytesIO()
    tts.write_to_fp(audio_fp)
    audio_fp.seek(0)
    return audio_fp


def build_pdf_bytes(level: str, chapter: str, words: list) -> bytes | None:
    try:
        from reportlab.lib.pagesizes import A4
        from reportlab.pdfgen import canvas
    except ImportError:
        return None

    buf = BytesIO()
    c = canvas.Canvas(buf, pagesize=A4)
    width, height = A4
    y = height - 50

    c.setFont("Helvetica-Bold", 15)
    c.drawString(45, y, f"German Vocabulary - {level} ({chapter})")
    y -= 28
    c.setFont("Helvetica", 11)

    for idx, item in enumerate(words, start=1):
        line1 = f"{idx}. DE: {item.get('de', '')}  |  EN: {item.get('en', '')}"
        if y < 90:
            c.showPage()
            y = height - 50
            c.setFont("Helvetica", 11)
        c.drawString(45, y, line1[:105])
        y -= 16

        ex_de = item.get("ex_de", "")
        ex_en = item.get("ex_en", "")
        if ex_de or ex_en:
            c.drawString(60, y, f"Ex: {ex_de} — {ex_en}"[:105])
            y -= 20
        else:
            y -= 8

    c.save()
    buf.seek(0)
    return buf.read()


if "vocab" not in st.session_state:
    st.session_state.vocab = load_vocab()
if "card_idx" not in st.session_state:
    st.session_state.card_idx = 0
if "show_answer" not in st.session_state:
    st.session_state.show_answer = False

st.markdown(
    """
    <style>
    .stApp {
        background-color: #F6F1E7;
        color: #222222;
    }
    .vocab-card {
        background-color: #FFFDF9;
        border: 1px solid #E3D9C6;
        border-radius: 14px;
        padding: 24px;
        margin-bottom: 16px;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("🇩🇪 German Vocabulary Trainer")

levels = ["A1", "A2", "B1", "B2", "C1", "C2"]
with st.sidebar:
    st.header("Level & Chapter")
    selected_level = st.selectbox("CEFR Level", levels, index=0)
    st.session_state.vocab.setdefault(selected_level, {})

    chapters = list(st.session_state.vocab[selected_level].keys())
    new_chap = st.text_input("नया Chapter जोड़ें")
    if st.button("Chapter बनाएं") and new_chap.strip():
        chap_name = new_chap.strip()
        if chap_name not in st.session_state.vocab[selected_level]:
            st.session_state.vocab[selected_level][chap_name] = []
            save_vocab(st.session_state.vocab)
            st.rerun()

    chapters = list(st.session_state.vocab[selected_level].keys())
    if chapters:
        selected_chapter = st.selectbox("Chapter चुनें", chapters)
    else:
        selected_chapter = None
        st.info("इस लेवल में अभी कोई chapter नहीं है। ऊपर से नया chapter बनाएं।")

    st.divider()
    if selected_chapter:
        words = st.session_state.vocab[selected_level][selected_chapter]
        if words and st.button("🔊 Alle anhören (पूरा चैप्टर सुनें)"):
            combined_text = ". ".join(
                f"{w.get('de', '')}. {w.get('ex_de', '')}" for w in words if w.get("de")
            )
            st.audio(speak_german(combined_text), format="audio/mp3")

        pdf_bytes = build_pdf_bytes(selected_level, selected_chapter, words)
        if pdf_bytes:
            st.download_button(
                label="📄 PDF डाउनलोड करें",
                data=pdf_bytes,
                file_name=f"{selected_level}_{selected_chapter}.pdf",
                mime="application/pdf",
            )

tab1, tab2, tab3 = st.tabs(["🎯 Practice", "📋 Vocabulary List", "➕ Add Vocabulary"])

with tab1:
    if not selected_chapter:
        st.write("प्रैक्टिस शुरू करने के लिए साइडबार से chapter चुनें या बनाएँ।")
    else:
        words = st.session_state.vocab[selected_level][selected_chapter]
        if not words:
            st.info("इस chapter में अभी कोई शब्द नहीं है। 'Add Vocabulary' टैब से शब्द जोड़ें।")
        else:
            st.session_state.card_idx = max(0, min(st.session_state.card_idx, len(words) - 1))
            current = words[st.session_state.card_idx]

            st.markdown('<div class="vocab-card">', unsafe_allow_html=True)
            st.caption(f"Card {st.session_state.card_idx + 1} / {len(words)}")
            st.subheader(f"अंग्रेज़ी / हिंदी अर्थ: {current.get('en', '')}  |  {current.get('hi', '')}")

            user_guess = st.text_input(
                "जर्मन शब्द या वाक्य लिखें:",
                key=f"guess_{selected_level}_{selected_chapter}_{st.session_state.card_idx}",
            )
            if user_guess.strip():
                expected = current.get("de", "").strip().lower()
                if user_guess.strip().lower() == expected:
                    st.success("✅ बिल्कुल सही! (Richtig)")
                else:
                    st.error("❌ अभी मेल नहीं खाया — Eye बटन दबाकर उत्तर देखें।")

            col_a, col_b, col_c, col_d = st.columns(4)
            with col_a:
                if st.button("👁️ उत्तर देखें / छिपाएँ"):
                    st.session_state.show_answer = not st.session_state.show_answer
            with col_b:
                if st.button("🔊 उच्चारण सुनें") and current.get("de"):
                    st.audio(speak_german(current["de"]), format="audio/mp3")
            with col_c:
                if st.button("⬅️ पिछला") and st.session_state.card_idx > 0:
                    st.session_state.card_idx -= 1
                    st.session_state.show_answer = False
                    st.rerun()
            with col_d:
                if st.button("अगला ➡️") and st.session_state.card_idx < len(words) - 1:
                    st.session_state.card_idx += 1
                    st.session_state.show_answer = False
                    st.rerun()

            audio_input = st.audio_input("🎤 अपनी आवाज़ रिकॉर्ड करें")
            if audio_input is not None:
                st.audio(audio_input)
                st.info("आपकी रिकॉर्डिंग तैयार है — ऊपर 'उच्चारण सुनें' से तुलना करें।")

            if st.session_state.show_answer:
                st.markdown("---")
                st.markdown(f"**Deutsch:** {current.get('de', '')}")
                st.markdown(f"**Example (DE):** {current.get('ex_de', '')}")
                st.markdown(f"**Example (HI):** {current.get('ex_hi', '')}")
                st.markdown(f"**Example (EN):** {current.get('ex_en', '')}")

            st.markdown("</div>", unsafe_allow_html=True)

with tab2:
    if selected_chapter and st.session_state.vocab[selected_level][selected_chapter]:
        st.dataframe(st.session_state.vocab[selected_level][selected_chapter], use_container_width=True)
    else:
        st.info("दिखाने के लिए कोई शब्द उपलब्ध नहीं है।")

with tab3:
    if not selected_chapter:
        st.warning("पहले साइडबार में एक chapter चुनें या बनाएँ।")
    else:
        st.subheader("नया शब्द जोड़ें")
        with st.form("add_single_word", clear_on_submit=True):
            de_word = st.text_input("Deutsch (जर्मन)")
            en_word = st.text_input("English")
            hi_word = st.text_input("Hindi (हिंदी)")
            ex_de = st.text_input("Example Sentence (German)")
            ex_hi = st.text_input("Example Sentence (Hindi)")
            ex_en = st.text_input("Example Sentence (English)")
            submitted = st.form_submit_button("सेव करें")

            if submitted and de_word.strip():
                st.session_state.vocab[selected_level][selected_chapter].append(
                    {
                        "de": de_word.strip(),
                        "en": en_word.strip(),
                        "hi": hi_word.strip(),
                        "ex_de": ex_de.strip(),
                        "ex_hi": ex_hi.strip(),
                        "ex_en": ex_en.strip(),
                    }
                )
                save_vocab(st.session_state.vocab)
                st.success("शब्द सेव हो गया!")

        st.subheader("बल्क (Bulk) शब्द जोड़ें — प्रति लाइन: `Deutsch | English | Hindi`")
        bulk_text = st.text_area("यहाँ लाइन्स पेस्ट करें")
        if st.button("बल्क शब्द जोड़ें") and bulk_text.strip():
            added = 0
            for line in bulk_text.strip().splitlines():
                parts = [p.strip() for p in line.split("|")]
                if parts and parts[0]:
                    st.session_state.vocab[selected_level][selected_chapter].append(
                        {
                            "de": parts[0],
                            "en": parts[1] if len(parts) > 1 else "",
                            "hi": parts[2] if len(parts) > 2 else "",
                            "ex_de": "",
                            "ex_hi": "",
                            "ex_en": "",
                        }
                    )
                    added += 1
            if added:
                save_vocab(st.session_state.vocab)
                st.success(f"{added} शब्द जोड़े गए!")