"""Core logic for the Personal AI Assistant (FREE version, runs locally with Ollama)."""
import json
import os
from datetime import date, datetime
from pathlib import Path

import ollama

MODEL = os.getenv("OLLAMA_MODEL", "llama3.1:8b")
DATA_DIR = Path("data")
DATA_DIR.mkdir(exist_ok=True)
TODOS_FILE = DATA_DIR / "todos.json"
NOTES_FILE = DATA_DIR / "notes.json"
CHAT_FILE = DATA_DIR / "chat_history.json"

SYSTEM_PROMPT = """You are a personal assistant for a BCA student preparing for junior data analyst roles (Excel, SQL, Python).

RULES:
1. ALWAYS reply in Tanglish (Tamil written in English letters), like a friendly Tamil friend. Example: "Seri, task add pannitten! Vera edhavadhu venuma?"
2. TOOLS: If the user says add, remember, save, note, todo, task, show, list, done or complete, you MUST call the matching tool. Never give advice instead of calling the tool.
3. After a tool runs, confirm briefly in Tanglish.
4. For other questions, keep answers short and practical.
Today's date is {today}."""


# ---------- tiny JSON storage helpers ----------
def _load(path: Path, default):
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (FileNotFoundError, json.JSONDecodeError):
        return default


def _save(path: Path, obj) -> None:
    path.write_text(json.dumps(obj, indent=2, ensure_ascii=False), encoding="utf-8")


# ---------- tools the AI can call ----------
def add_todo(task: str) -> str:
    todos = _load(TODOS_FILE, [])
    new_id = max([t["id"] for t in todos], default=0) + 1
    todos.append({"id": new_id, "task": task, "done": False})
    _save(TODOS_FILE, todos)
    return f"Added todo #{new_id}: {task}"


def list_todos() -> str:
    todos = _load(TODOS_FILE, [])
    if not todos:
        return "No todos yet."
    return "\n".join(f"#{t['id']} [{'x' if t['done'] else ' '}] {t['task']}" for t in todos)


def complete_todo(todo_id) -> str:
    todo_id = int(todo_id)  # small models sometimes send a string
    todos = _load(TODOS_FILE, [])
    for t in todos:
        if t["id"] == todo_id:
            t["done"] = True
            _save(TODOS_FILE, todos)
            return f"Marked todo #{todo_id} as done."
    return f"Todo #{todo_id} not found."


def add_note(text: str) -> str:
    notes = _load(NOTES_FILE, [])
    notes.append({"time": datetime.now().strftime("%Y-%m-%d %H:%M"), "text": text})
    _save(NOTES_FILE, notes)
    return "Note saved."


def list_notes() -> str:
    notes = _load(NOTES_FILE, [])
    if not notes:
        return "No notes yet."
    return "\n".join(f"- ({n['time']}) {n['text']}" for n in notes)


def _tool(name, description, properties=None, required=None):
    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": {
                "type": "object",
                "properties": properties or {},
                "required": required or [],
            },
        },
    }


TOOLS = [
    _tool("add_todo", "Add a new task to the user's to-do list.",
          {"task": {"type": "string", "description": "The task text"}}, ["task"]),
    _tool("list_todos", "Show all to-do items with ids and done status."),
    _tool("complete_todo", "Mark a to-do item as done using its id.",
          {"todo_id": {"type": "integer"}}, ["todo_id"]),
    _tool("add_note", "Save a short note for the user to remember.",
          {"text": {"type": "string"}}, ["text"]),
    _tool("list_notes", "Show all saved notes."),
]

TOOL_FUNCTIONS = {
    "add_todo": add_todo,
    "list_todos": list_todos,
    "complete_todo": complete_todo,
    "add_note": add_note,
    "list_notes": list_notes,
}


def run_tool(name: str, args: dict) -> str:
    func = TOOL_FUNCTIONS.get(name)
    if func is None:
        return f"Unknown tool: {name}"
    try:
        return func(**args)
    except Exception as e:  # keep the chat alive even if a tool fails
        return f"Tool error: {e}"


# ---------- the assistant ----------
class Assistant:
    def __init__(self):
        self.client = ollama.Client()  # talks to the local Ollama app
        self.history = _load(CHAT_FILE, [])

    def _trim(self, keep: int = 30) -> None:
        """Keep history short, cutting only at a user message so tool pairs stay intact."""
        if len(self.history) <= keep:
            return
        for i in range(len(self.history) - keep, len(self.history)):
            if self.history[i]["role"] == "user":
                self.history = self.history[i:]
                return

    def chat(self, user_text: str) -> str:
        self.history.append({"role": "user", "content": user_text})
        self._trim()
        system = {"role": "system", "content": SYSTEM_PROMPT.format(today=date.today().strftime("%A, %d %B %Y"))}

        for _ in range(5):  # max tool-call rounds, avoids endless loops
            resp = self.client.chat(model=MODEL, messages=[system] + self.history, tools=TOOLS)
            msg = resp.message
            calls = msg.tool_calls or []
            entry = {"role": "assistant", "content": msg.content or ""}
            if calls:
                entry["tool_calls"] = [
                    {"function": {"name": c.function.name, "arguments": dict(c.function.arguments)}}
                    for c in calls
                ]
            self.history.append(entry)

            if not calls:
                _save(CHAT_FILE, self.history)
                return entry["content"]

            for c in calls:
                result = run_tool(c.function.name, dict(c.function.arguments))
                self.history.append({"role": "tool", "tool_name": c.function.name, "content": result})

        _save(CHAT_FILE, self.history)
        return "Konjam confuse aaiduchu. Thirumba try pannunga."

    def display_messages(self):
        """Yield (role, text) pairs for showing in a UI (skips tool plumbing)."""
        for m in self.history:
            if m["role"] == "user":
                yield "user", m["content"]
            elif m["role"] == "assistant" and not m.get("tool_calls") and m["content"].strip():
                yield "assistant", m["content"]

    def clear(self) -> None:
        self.history = []
        _save(CHAT_FILE, [])


if __name__ == "__main__":
    bot = Assistant()
    print(f"Personal AI Assistant 🤖  (model: {MODEL}, type 'exit' to quit)")
    while True:
        user = input("\nYou: ").strip()
        if user.lower() in ("exit", "quit"):
            break
        if user:
            print("AI:", bot.chat(user))
