# 🤖 Personal AI Assistant

A personal AI assistant that runs 100% locally and for free using Ollama (Llama 3.1).
It chats in Tanglish, remembers the conversation, and uses tool calling to manage a to-do list and notes.

## Features
- Local LLM chat (no API key, no cost)
- Persistent chat history (JSON)
- Tool calling: add / list / complete to-dos, save / list notes
- Streamlit web UI and terminal mode

## Tech stack
Python, Ollama, Streamlit, JSON

## Setup
1. Install Ollama from https://ollama.com and run: ollama pull llama3.1:8b
2. python3 -m venv venv
3. source venv/bin/activate
4. pip install -r requirements.txt
5. streamlit run app.py

## Try saying
- Add a task: practise SQL joins
- Save a note: VLOOKUP vs XLOOKUP
- Show my todos
