# Python German Vocabulary Practice Code (Updated)
import streamlit as st

st.set_page_config(page_title="German Vocabulary Practice", page_icon="🇩🇪", layout="centered")

# Custom styling for modern UI
st.markdown("""
<style>
    .main { background-color: #f8f9fa; }
    .vocab-card {
        background-color: #ffffff;
        padding: 24px;
        border-radius: 12px;
        box-shadow: 0 4px 6px rgba(0,0,0,0.1);
        margin-bottom: 20px;
    }
</style>
""", unsafe_allow_html=True)

st.title("🇩🇪 German Vocabulary Practice")
st.write("Practice your German vocabulary with example sentences in English.")

vocab_list = [
    {
        "word": "das Buch",
        "translation": "The book",
        "example_german": "Ich lese ein Buch.",
        "example_english": "I am reading a book."
    },
    {
        "word": "das Haus",
        "translation": "The house",
        "example_german": "Das Haus ist groß.",
        "example_english": "The house is big."
    },
    {
        "word": "die Schule",
        "translation": "The school",
        "example_german": "Sie geht zur Schule.",
        "example_english": "She goes to school."
    }
]

for idx, item in enumerate(vocab_list):
    with st.container():
        st.markdown(f"### {item['word']} - *{item['translation']}*")
        st.write(f"**German:** {item['example_german']}")
        st.write(f"**English:** {item['example_english']}")
        st.markdown("---")

