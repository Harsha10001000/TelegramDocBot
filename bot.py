"""TelegramDocBot - ask questions about your documents in Telegram.
Python + SQLite + Gemini. No heavy dependencies: uses Telegram Bot API via urllib.
Run in Termux: python bot.py
Secrets in ~/.telegramdocbot/.env : TELEGRAM_BOT_TOKEN, GEMINI_API_KEY, GEMINI_MODEL
"""
import json, os, sqlite3, urllib.request, urllib.parse, io, time
from pathlib import Path

HOME = Path.home() / ".telegramdocbot"
ENV = HOME / ".env"
DB = HOME / "bot.db"

def load_env():
    if ENV.exists():
        for line in ENV.read_text().splitlines():
            if "=" in line and not line.strip().startswith("#"):
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip())

load_env()
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "")
GEMINI_KEY = os.environ.get("GEMINI_API_KEY", "")
GEMINI_MODEL = os.environ.get("GEMINI_MODEL", "gemini-3.5-flash-lite")

def db():
    HOME.mkdir(exist_ok=True)
    c = sqlite3.connect(DB)
    c.execute("CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, user_id INTEGER, doc TEXT, text TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS users(user_id INTEGER PRIMARY KEY, name TEXT)")
    return c

def chunk_text(text, size=800):
    text = " ".join(text.split())
    return [text[i:i+size] for i in range(0, len(text), size)] or []

def store(user_id, doc, text):
    c = db()
    c.execute("DELETE FROM chunks WHERE user_id=? AND doc=?", (user_id, doc))
    for ch in chunk_text(text):
        c.execute("INSERT INTO chunks(user_id,doc,text) VALUES(?,?,?)", (user_id, doc, ch))
    c.commit(); c.close()

def search(user_id, query, limit=4):
    words = [w.lower() for w in query.split() if len(w) > 2]
    c = db()
    rows = c.execute("SELECT doc,text FROM chunks WHERE user_id=?", (user_id,)).fetchall()
    c.close()
    scored = []
    for doc, text in rows:
        score = sum(text.lower().count(w) for w in words)
        if score: scored.append((score, doc, text))
    scored.sort(reverse=True)
    return scored[:limit]

def gemini_answer(question, sources):
    if not GEMINI_KEY or not sources:
        return None
    context = "\n\n".join(f"Source {i+1} ({d}): {t}" for i, (_, d, t) in enumerate(sources))
    prompt = f"Answer only from sources. If not found, say not found in your documents. Cite Source numbers.\n\n{context}\n\nQuestion: {question}"
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{GEMINI_MODEL}:generateContent?key={GEMINI_KEY}"
    data = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            out = json.load(r)
        return out["candidates"][0]["content"]["parts"][0]["text"]
    except Exception:
        return None

def answer(user_id, question):
    sources = search(user_id, question)
    if not sources:
        return "Not found in your documents. Upload a .txt/.md/.pdf first, then ask."
    ai = gemini_answer(question, sources)
    if ai:
        return ai
    lines = ["Smart search results:"]
    for i, (_, doc, text) in enumerate(sources, 1):
        lines.append(f"\nSource {i} ({doc}): {text[:300]}")
    return "\n".join(lines)

def extract_pdf(data):
    try:
        from pypdf import PdfReader
        reader = PdfReader(io.BytesIO(data))
        return "\n".join((p.extract_text() or "") for p in reader.pages)
    except Exception:
        return ""

# Telegram API
def tg(method, **params):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(url, data=data), timeout=70) as r:
        return json.load(r)

def send(chat_id, text):
    tg("sendMessage", chat_id=chat_id, text=text[:4000])

def download(file_id):
    info = tg("getFile", file_id=file_id)
    path = info["result"]["file_path"]
    url = f"https://api.telegram.org/file/bot{TOKEN}/{path}"
    with urllib.request.urlopen(url, timeout=60) as r:
        return r.read()

def handle(msg):
    chat = msg["chat"]["id"]; user = msg["from"]["id"]
    text = msg.get("text", "")
    if text.startswith("/start"):
        send(chat, "Welcome to TelegramDocBot!\n1) Send me a .txt, .md or .pdf document\n2) Ask questions about it\nCommands: /docs list documents, /clear delete my documents")
        return
    if text.startswith("/docs"):
        c = db(); rows = c.execute("SELECT doc,COUNT(*) FROM chunks WHERE user_id=? GROUP BY doc", (user,)).fetchall(); c.close()
        send(chat, "\n".join(f"{d}: {n} sections" for d, n in rows) or "No documents yet. Send a file.")
        return
    if text.startswith("/clear"):
        c = db(); c.execute("DELETE FROM chunks WHERE user_id=?", (user,)); c.commit(); c.close()
        send(chat, "Your documents deleted.")
        return
    doc = msg.get("document")
    if doc:
        name = doc.get("file_name", "document")
        if not name.lower().endswith((".txt", ".md", ".pdf")):
            send(chat, "Only .txt, .md, .pdf supported."); return
        data = download(doc["file_id"])
        content = extract_pdf(data) if name.lower().endswith(".pdf") else data.decode("utf-8", "ignore")
        if not content.strip():
            send(chat, "Could not read text from that file."); return
        store(user, name, content)
        send(chat, f"Saved {name} ({len(chunk_text(content))} sections). Now ask me a question about it.")
        return
    if text:
        send(chat, answer(user, text))

def main():
    if not TOKEN:
        print("Set TELEGRAM_BOT_TOKEN in ~/.telegramdocbot/.env"); return
    print("TelegramDocBot running. Press Ctrl+C to stop.")
    offset = 0
    while True:
        try:
            updates = tg("getUpdates", offset=offset, timeout=30)
            for u in updates.get("result", []):
                offset = u["update_id"] + 1
                if "message" in u:
                    handle(u["message"])
        except KeyboardInterrupt:
            break
        except Exception as e:
            print("Error:", e); time.sleep(3)

if __name__ == "__main__":
    main()
