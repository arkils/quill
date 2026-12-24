import json
import os
import sys
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

ROOT = Path(__file__).resolve().parents[2]
EXAMPLES = ROOT / "examples"

DEFAULT_CONFIG = {
    "displayName": "Quill",
    "greeting": "Hello",
    "subtitle": "Paste a query. Review the draft. Copy and send it yourself.",
    "queryLabel": "Query",
    "sendLabel": "Generate reply",
    "copyLabel": "Copy email",
    "newConversationLabel": "New conversation",
}

DEFAULT_LANGUAGE = (
    "Keep replies clear and polite.\n"
    "Use short paragraphs.\n"
    "Do not invent missing facts.\n"
    "If a needed fact is missing, say that it is missing.\n"
)

DEFAULT_TEMPLATE = "Greeting\n\nBody\n\nClosing\n"


def now_iso():
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def data_dir() -> Path:
    if sys.platform == "darwin":
        path = Path.home() / "Library" / "Application Support" / "Quill"
    elif sys.platform == "win32":
        path = Path(os.environ.get("APPDATA", Path.home())) / "Quill"
    else:
        path = Path.home() / ".local" / "share" / "Quill"
    path.mkdir(parents=True, exist_ok=True)
    (path / "uploads").mkdir(exist_ok=True)
    return path


def _read_json(path: Path, fallback):
    if not path.exists():
        return fallback
    return json.loads(path.read_text(encoding="utf-8"))


def _write_json(path: Path, value) -> None:
    path.write_text(json.dumps(value, indent=2) + "\n", encoding="utf-8")


def _starter_text(name: str, fallback: str) -> str:
    example = EXAMPLES / name
    if example.exists():
        return example.read_text(encoding="utf-8")
    return fallback


def load_config() -> dict:
    stored = _read_json(data_dir() / "config.json", {})
    config = dict(DEFAULT_CONFIG)
    example = EXAMPLES / "config.example.json"
    if example.exists():
        config.update(json.loads(example.read_text(encoding="utf-8")))
    config.update({key: value for key, value in stored.items() if value})
    return config


def save_config(payload: dict) -> dict:
    config = load_config()
    for key in DEFAULT_CONFIG:
        if key in payload and str(payload[key]).strip():
            config[key] = str(payload[key]).strip()
    _write_json(data_dir() / "config.json", config)
    return config


def token_path() -> Path:
    return data_dir() / "token"


def token_status() -> dict:
    path = token_path()
    if not path.exists():
        return {"saved": False, "masked": "", "setupIncomplete": True}
    value = path.read_text(encoding="utf-8").strip()
    if not value:
        return {"saved": False, "masked": "", "setupIncomplete": True}
    tail = value[-4:] if len(value) >= 4 else value
    return {"saved": True, "masked": f"••••{tail}", "setupIncomplete": False}


def save_token(token: str) -> dict:
    cleaned = token.strip()
    if not cleaned:
        raise ValueError("Token is required")
    token_path().write_text(cleaned + "\n", encoding="utf-8")
    return token_status()


def load_language() -> str:
    path = data_dir() / "reply-language.md"
    if not path.exists():
        text = _starter_text("reply-language.md", DEFAULT_LANGUAGE)
        path.write_text(text, encoding="utf-8")
        return text
    return path.read_text(encoding="utf-8")


def save_language(text: str) -> str:
    path = data_dir() / "reply-language.md"
    path.write_text(text, encoding="utf-8")
    return text


def apply_language_instruction(instruction: str) -> str:
    current = load_language().rstrip() + "\n"
    cleaned = instruction.strip()
    updated = current + f"\nUpdated preference: {cleaned}\n"
    if "polite" in cleaned.lower() and "Keep the language polite." not in updated:
        updated += "Keep the language polite.\n"
    return save_language(updated)


def load_template() -> str:
    path = data_dir() / "email-template.md"
    if not path.exists():
        text = _starter_text("email-template.md", DEFAULT_TEMPLATE)
        path.write_text(text, encoding="utf-8")
        return text
    return path.read_text(encoding="utf-8")


def save_template(text: str) -> str:
    path = data_dir() / "email-template.md"
    path.write_text(text, encoding="utf-8")
    return text


def load_sources() -> list:
    return _read_json(data_dir() / "knowledge.json", [])


def save_sources(sources: list) -> list:
    _write_json(data_dir() / "knowledge.json", sources)
    return sources


def add_files(files: list[tuple[str, bytes]]) -> list:
    sources = load_sources()
    upload_dir = data_dir() / "uploads"
    for filename, content in files:
        source_id = uuid4().hex
        stored_name = f"{source_id}-{Path(filename).name}"
        (upload_dir / stored_name).write_bytes(content)
        sources.append(
            {
                "id": source_id,
                "type": "file",
                "name": Path(filename).name,
                "path": stored_name,
                "addedAt": now_iso(),
                "editedAt": None,
                "lastReadAt": None,
                "included": False,
                "error": None,
                "scanStatus": None,
            }
        )
    return save_sources(sources)


def add_url(url: str) -> list:
    sources = load_sources()
    sources.append(
        {
            "id": uuid4().hex,
            "type": "url",
            "name": url.strip(),
            "url": url.strip(),
            "addedAt": now_iso(),
            "editedAt": None,
            "lastReadAt": None,
            "included": False,
            "error": None,
            "scanStatus": None,
        }
    )
    return save_sources(sources)


def add_note(text: str) -> list:
    sources = load_sources()
    stamp = now_iso()
    sources.append(
        {
            "id": uuid4().hex,
            "type": "note",
            "name": f"Note {stamp[:10]}",
            "text": text.strip(),
            "addedAt": stamp,
            "editedAt": stamp,
            "lastReadAt": None,
            "included": False,
            "error": None,
            "scanStatus": None,
        }
    )
    return save_sources(sources)


def edit_note(source_id: str, text: str) -> list:
    sources = load_sources()
    for source in sources:
        if source["id"] == source_id and source["type"] == "note":
            source["text"] = text.strip()
            source["editedAt"] = now_iso()
            source["included"] = False
            break
    return save_sources(sources)


def delete_source(source_id: str) -> list:
    sources = load_sources()
    remaining = []
    for source in sources:
        if source["id"] == source_id:
            if source["type"] == "file" and source.get("path"):
                path = data_dir() / "uploads" / source["path"]
                if path.exists():
                    path.unlink()
            continue
        remaining.append(source)
    return save_sources(remaining)


def mock_update_knowledge() -> dict:
    sources = load_sources()
    stamp = now_iso()
    for source in sources:
        if source["type"] == "url":
            url = source.get("url") or source.get("name") or ""
            failed = "fail.example" in url
            if failed:
                source["error"] = "Failed to read"
                if not source.get("lastReadAt"):
                    source["scanStatus"] = "failed"
                    source["included"] = False
                else:
                    source["scanStatus"] = "partial"
                    source["included"] = True
            else:
                source["error"] = None
                source["scanStatus"] = "ok"
                source["lastReadAt"] = stamp
                source["included"] = True
        else:
            source["error"] = None
            source["lastReadAt"] = stamp
            source["included"] = True
    save_sources(sources)
    return {"status": "updated", "sources": sources}


def load_conversations() -> list:
    return _read_json(data_dir() / "conversations.json", [])


def save_conversations(conversations: list) -> list:
    _write_json(data_dir() / "conversations.json", conversations)
    return conversations


def create_conversation() -> dict:
    conversations = load_conversations()
    conversation = {
        "id": uuid4().hex,
        "title": "New conversation",
        "createdAt": now_iso(),
        "updatedAt": now_iso(),
        "messages": [],
    }
    conversations.insert(0, conversation)
    save_conversations(conversations)
    return conversation


def get_conversation(conversation_id: str) -> dict | None:
    for conversation in load_conversations():
        if conversation["id"] == conversation_id:
            return conversation
    return None


def delete_conversation(conversation_id: str) -> bool:
    conversations = load_conversations()
    remaining = [item for item in conversations if item["id"] != conversation_id]
    if len(remaining) == len(conversations):
        return False
    save_conversations(remaining)
    return True


def save_conversation(conversation_id: str, payload: dict) -> dict | None:
    conversations = load_conversations()
    for index, conversation in enumerate(conversations):
        if conversation["id"] == conversation_id:
            conversation["messages"] = payload.get("messages", conversation["messages"])
            conversation["title"] = payload.get("title", conversation["title"])
            conversation["updatedAt"] = now_iso()
            conversations[index] = conversation
            save_conversations(conversations)
            return conversation
    return None
