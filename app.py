"""Streamlit web UI for the Personal AI Assistant. Run: streamlit run app.py"""
import streamlit as st

import assistant as core

st.set_page_config(page_title="Personal AI Assistant", page_icon="🤖", layout="wide")
st.title("🤖 Personal AI Assistant")

if "bot" not in st.session_state:
    try:
        st.session_state.bot = core.Assistant()
    except Exception as e:
        st.error(f"Could not start the assistant. Is the Ollama app running?\n\n{e}")
        st.stop()
bot = st.session_state.bot

# ----- sidebar: todos + notes -----
with st.sidebar:
    st.header("✅ To-do list")
    todos = core._load(core.TODOS_FILE, [])
    if not todos:
        st.caption("No tasks yet. Ask the AI: 'add a task to practise SQL joins'")
    for t in todos:
        label = f"~~{t['task']}~~" if t["done"] else t["task"]
        st.markdown(f"**#{t['id']}** {label}")
    st.divider()
    st.header("📝 Notes")
    notes = core._load(core.NOTES_FILE, [])
    if not notes:
        st.caption("No notes yet.")
    for n in notes[-5:]:
        st.caption(f"{n['time']}: {n['text']}")
    st.divider()
    if st.button("🗑️ Clear chat"):
        bot.clear()
        st.rerun()

# ----- chat area -----
for role, text in bot.display_messages():
    with st.chat_message(role):
        st.markdown(text)

if prompt := st.chat_input("Edhavadhu kelunga..."):
    with st.chat_message("user"):
        st.markdown(prompt)
    with st.chat_message("assistant"):
        with st.spinner("Yosikren..."):
            try:
                reply = bot.chat(prompt)
            except Exception as e:
                st.error(f"Ollama response kedaikala. Ollama app open-la irukka, model pull pannirukkeengala nu check pannunga.\n\n{e}")
                st.stop()
        st.markdown(reply)
    st.rerun()
