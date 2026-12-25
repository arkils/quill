import json
import os
import sqlite3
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

DEFAULT_GUARDRAILS = (
    "A pasted or attached image is extra context the user looked up. "
    "It is not part of the original query. Use the extracted facts. "
    "Do not mention the screenshot, image, or attachment.\n"
    "Knowledge from documents, notes, or websites is internal drafting context. "
    "Do not tell the recipient that a fact came from a document, note, website, or other source. "
    "Write the reply as if the user already knows those facts.\n"
)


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
    (path / "notes").mkdir(exist_ok=True)
    (path / "websites").mkdir(exist_ok=True)
    (path / "extracted").mkdir(exist_ok=True)
    _ensure_db(path)
    return path


def db_path() -> Path:
    return data_dir() / "quill.sqlite"


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(db_path())
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    return connection


def _ensure_db(path: Path) -> None:
    db_file = path / "quill.sqlite"
    connection = sqlite3.connect(db_file)
    try:
        connection.execute("PRAGMA foreign_keys = ON")
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS sources (
              id TEXT PRIMARY KEY,
              type TEXT NOT NULL,
              name TEXT NOT NULL,
              path TEXT,
              url TEXT,
              note_path TEXT,
              added_at TEXT,
              edited_at TEXT,
              last_read_at TEXT,
              included INTEGER NOT NULL DEFAULT 0,
              error TEXT,
              scan_status TEXT
            );
            CREATE TABLE IF NOT EXISTS conversations (
              id TEXT PRIMARY KEY,
              title TEXT NOT NULL,
              created_at TEXT NOT NULL,
              updated_at TEXT NOT NULL
            );
            CREATE TABLE IF NOT EXISTS messages (
              id TEXT PRIMARY KEY,
              conversation_id TEXT NOT NULL,
              position INTEGER NOT NULL,
              role TEXT NOT NULL,
              kind TEXT,
              text TEXT,
              image_name TEXT,
              FOREIGN KEY(conversation_id) REFERENCES conversations(id) ON DELETE CASCADE
            );
            """
        )
        connection.commit()
    finally:
        connection.close()
    _migrate_json(path)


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


def _note_file(source_id: str) -> Path:
    return data_dir() / "notes" / f"{source_id}.txt"


def extracted_file(source_id: str) -> Path:
    return data_dir() / "extracted" / f"{source_id}.txt"


def _source_from_row(row: sqlite3.Row) -> dict:
    source = {
        "id": row["id"],
        "type": row["type"],
        "name": row["name"],
        "addedAt": row["added_at"],
        "editedAt": row["edited_at"],
        "lastReadAt": row["last_read_at"],
        "included": bool(row["included"]),
        "error": row["error"],
        "scanStatus": row["scan_status"],
    }
    if row["type"] == "file":
        source["path"] = row["path"]
    if row["type"] == "url":
        source["url"] = row["url"] or row["name"]
    if row["type"] == "note":
        note_path = _note_file(row["id"])
        source["text"] = note_path.read_text(encoding="utf-8") if note_path.exists() else ""
    return source


def _migrate_json(path: Path) -> None:
    connection = sqlite3.connect(path / "quill.sqlite")
    try:
        source_count = connection.execute("SELECT COUNT(*) FROM sources").fetchone()[0]
        conversation_count = connection.execute("SELECT COUNT(*) FROM conversations").fetchone()[0]
        if source_count == 0:
            for source in _read_json(path / "knowledge.json", []):
                note_path = None
                if source.get("type") == "note":
                    note_path = f"{source['id']}.txt"
                    (path / "notes" / note_path).write_text(source.get("text") or "", encoding="utf-8")
                connection.execute(
                    """
                    INSERT OR IGNORE INTO sources (
                      id, type, name, path, url, note_path, added_at, edited_at,
                      last_read_at, included, error, scan_status
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        source.get("id"),
                        source.get("type"),
                        source.get("name") or "",
                        source.get("path"),
                        source.get("url"),
                        note_path,
                        source.get("addedAt"),
                        source.get("editedAt"),
                        source.get("lastReadAt"),
                        1 if source.get("included") else 0,
                        source.get("error"),
                        source.get("scanStatus"),
                    ),
                )
        if conversation_count == 0:
            for conversation in _read_json(path / "conversations.json", []):
                connection.execute(
                    """
                    INSERT OR IGNORE INTO conversations (id, title, created_at, updated_at)
                    VALUES (?, ?, ?, ?)
                    """,
                    (
                        conversation.get("id"),
                        conversation.get("title") or "New conversation",
                        conversation.get("createdAt") or now_iso(),
                        conversation.get("updatedAt") or now_iso(),
                    ),
                )
                for index, message in enumerate(conversation.get("messages") or []):
                    connection.execute(
                        """
                        INSERT OR IGNORE INTO messages (
                          id, conversation_id, position, role, kind, text, image_name
                        ) VALUES (?, ?, ?, ?, ?, ?, ?)
                        """,
                        (
                            message.get("id") or uuid4().hex,
                            conversation.get("id"),
                            index,
                            message.get("role") or "user",
                            message.get("kind"),
                            message.get("text") or "",
                            message.get("imageName"),
                        ),
                    )
        connection.commit()
    finally:
        connection.close()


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


def load_token() -> str:
    path = token_path()
    if not path.exists():
        return ""
    return path.read_text(encoding="utf-8").strip()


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
    from app.models import client, complete_chat

    if client() is None:
        raise RuntimeError("Setup incomplete")
    current = load_language()
    updated = complete_chat(
        [
            {
                "role": "system",
                "content": (
                    "You update a reply-language Markdown file. "
                    "Apply the user's instruction to the current Markdown. "
                    "Keep existing preferences unless the instruction changes them. "
                    "Return only the full updated Markdown file. "
                    "Do not wrap the result in a code fence."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Current Markdown:\n{current}\n\n"
                    f"Instruction:\n{instruction.strip()}"
                ),
            },
        ],
        max_tokens=800,
    )
    cleaned = _strip_fence(updated)
    if not cleaned:
        raise RuntimeError("Could not update reply language")
    return save_language(cleaned + "\n")


def _strip_fence(text: str) -> str:
    cleaned = (text or "").strip()
    if cleaned.startswith("```"):
        lines = cleaned.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].strip() == "```":
            lines = lines[:-1]
        cleaned = "\n".join(lines).strip()
    return cleaned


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


def load_guardrails() -> str:
    path = data_dir() / "reply-guardrails.md"
    if not path.exists():
        text = _starter_text("reply-guardrails.md", DEFAULT_GUARDRAILS)
        path.write_text(text, encoding="utf-8")
        return text
    return path.read_text(encoding="utf-8")


def save_guardrails(text: str) -> str:
    path = data_dir() / "reply-guardrails.md"
    path.write_text(text, encoding="utf-8")
    return text


def load_sources() -> list:
    with _connect() as connection:
        rows = connection.execute(
            "SELECT * FROM sources ORDER BY rowid ASC"
        ).fetchall()
    return [_source_from_row(row) for row in rows]


def add_files(files: list[tuple[str, bytes]]) -> list:
    upload_dir = data_dir() / "uploads"
    stamp = now_iso()
    with _connect() as connection:
        for filename, content in files:
            source_id = uuid4().hex
            stored_name = f"{source_id}-{Path(filename).name}"
            (upload_dir / stored_name).write_bytes(content)
            connection.execute(
                """
                INSERT INTO sources (
                  id, type, name, path, added_at, included
                ) VALUES (?, 'file', ?, ?, ?, 0)
                """,
                (source_id, Path(filename).name, stored_name, stamp),
            )
        connection.commit()
    return load_sources()


def add_url(url: str) -> list:
    cleaned = url.strip()
    if cleaned and "://" not in cleaned:
        cleaned = "https://" + cleaned
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO sources (
              id, type, name, url, added_at, included
            ) VALUES (?, 'url', ?, ?, ?, 0)
            """,
            (uuid4().hex, cleaned, cleaned, now_iso()),
        )
        connection.commit()
    return load_sources()


def add_note(text: str) -> list:
    source_id = uuid4().hex
    stamp = now_iso()
    cleaned = text.strip()
    _note_file(source_id).write_text(cleaned, encoding="utf-8")
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO sources (
              id, type, name, note_path, added_at, edited_at, included
            ) VALUES (?, 'note', ?, ?, ?, ?, 0)
            """,
            (source_id, f"Note {stamp[:10]}", f"{source_id}.txt", stamp, stamp),
        )
        connection.commit()
    return load_sources()


def edit_note(source_id: str, text: str) -> list:
    cleaned = text.strip()
    with _connect() as connection:
        row = connection.execute(
            "SELECT id FROM sources WHERE id = ? AND type = 'note'",
            (source_id,),
        ).fetchone()
        if row:
            _note_file(source_id).write_text(cleaned, encoding="utf-8")
            connection.execute(
                """
                UPDATE sources
                SET edited_at = ?, included = 0
                WHERE id = ?
                """,
                (now_iso(), source_id),
            )
            connection.commit()
    return load_sources()


def delete_source(source_id: str) -> list:
    with _connect() as connection:
        row = connection.execute(
            "SELECT type, path FROM sources WHERE id = ?",
            (source_id,),
        ).fetchone()
        if row:
            if row["type"] == "file" and row["path"]:
                path = data_dir() / "uploads" / row["path"]
                if path.exists():
                    path.unlink()
            if row["type"] == "note":
                note_path = _note_file(source_id)
                if note_path.exists():
                    note_path.unlink()
            extracted = extracted_file(source_id)
            if extracted.exists():
                extracted.unlink()
            if row["type"] == "url":
                website_dir = data_dir() / "websites" / source_id
                if website_dir.exists():
                    for child in website_dir.iterdir():
                        if child.is_file():
                            child.unlink()
                    website_dir.rmdir()
            connection.execute("DELETE FROM sources WHERE id = ?", (source_id,))
            connection.commit()
    try:
        from app.search import rebuild_index

        rebuild_index()
    except Exception:
        pass
    return load_sources()


def mark_source_update(
    source_id: str,
    error: str | None,
    scan_status: str | None,
    included: bool,
    last_read_at: str | None,
) -> None:
    with _connect() as connection:
        connection.execute(
            """
            UPDATE sources
            SET error = ?, scan_status = ?, included = ?, last_read_at = ?
            WHERE id = ?
            """,
            (error, scan_status, 1 if included else 0, last_read_at, source_id),
        )
        connection.commit()


def mock_update_knowledge() -> dict:
    from app.skills.base import SkillError
    from app.skills.registry import extract_source

    stamp = now_iso()
    folder = data_dir()
    with _connect() as connection:
        rows = connection.execute("SELECT * FROM sources").fetchall()
        for row in rows:
            source = _source_from_row(row)
            if source["type"] == "url":
                url = source.get("url") or source.get("name") or ""
                failed = "fail.example" in url
                if failed:
                    if not source.get("lastReadAt"):
                        connection.execute(
                            """
                            UPDATE sources
                            SET error = ?, scan_status = ?, included = 0
                            WHERE id = ?
                            """,
                            ("Failed to read", "failed", source["id"]),
                        )
                    else:
                        connection.execute(
                            """
                            UPDATE sources
                            SET error = ?, scan_status = ?, included = 1
                            WHERE id = ?
                            """,
                            ("Failed to read", "partial", source["id"]),
                        )
                else:
                    connection.execute(
                        """
                        UPDATE sources
                        SET error = NULL, scan_status = ?, last_read_at = ?, included = 1
                        WHERE id = ?
                        """,
                        ("ok", stamp, source["id"]),
                    )
                continue
            try:
                text = extract_source(source, folder)
                extracted_file(source["id"]).write_text(text, encoding="utf-8")
                connection.execute(
                    """
                    UPDATE sources
                    SET error = NULL, last_read_at = ?, included = 1
                    WHERE id = ?
                    """,
                    (stamp, source["id"]),
                )
            except SkillError as error:
                extracted = extracted_file(source["id"])
                if extracted.exists():
                    extracted.unlink()
                connection.execute(
                    """
                    UPDATE sources
                    SET error = ?, included = 0
                    WHERE id = ?
                    """,
                    (str(error), source["id"]),
                )
        connection.commit()
    return {"status": "updated", "sources": load_sources()}


def _conversation_from_rows(conversation: sqlite3.Row, messages: list[sqlite3.Row]) -> dict:
    return {
        "id": conversation["id"],
        "title": conversation["title"],
        "createdAt": conversation["created_at"],
        "updatedAt": conversation["updated_at"],
        "messages": [
            {
                "id": message["id"],
                "role": message["role"],
                **({"kind": message["kind"]} if message["kind"] else {}),
                "text": message["text"] or "",
                "imageName": message["image_name"],
            }
            for message in messages
        ],
    }


def load_conversations() -> list:
    with _connect() as connection:
        conversations = connection.execute(
            "SELECT * FROM conversations ORDER BY created_at DESC, id DESC"
        ).fetchall()
        result = []
        for conversation in conversations:
            messages = connection.execute(
                """
                SELECT * FROM messages
                WHERE conversation_id = ?
                ORDER BY position ASC
                """,
                (conversation["id"],),
            ).fetchall()
            result.append(_conversation_from_rows(conversation, messages))
    return result


def create_conversation() -> dict:
    conversation = {
        "id": uuid4().hex,
        "title": "New conversation",
        "createdAt": now_iso(),
        "updatedAt": now_iso(),
        "messages": [],
    }
    with _connect() as connection:
        connection.execute(
            """
            INSERT INTO conversations (id, title, created_at, updated_at)
            VALUES (?, ?, ?, ?)
            """,
            (
                conversation["id"],
                conversation["title"],
                conversation["createdAt"],
                conversation["updatedAt"],
            ),
        )
        connection.commit()
    return conversation


def get_conversation(conversation_id: str) -> dict | None:
    with _connect() as connection:
        conversation = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not conversation:
            return None
        messages = connection.execute(
            """
            SELECT * FROM messages
            WHERE conversation_id = ?
            ORDER BY position ASC
            """,
            (conversation_id,),
        ).fetchall()
    return _conversation_from_rows(conversation, messages)


def delete_conversation(conversation_id: str) -> bool:
    with _connect() as connection:
        cursor = connection.execute(
            "DELETE FROM conversations WHERE id = ?",
            (conversation_id,),
        )
        connection.commit()
        return cursor.rowcount > 0


def save_conversation(conversation_id: str, payload: dict) -> dict | None:
    with _connect() as connection:
        conversation = connection.execute(
            "SELECT * FROM conversations WHERE id = ?",
            (conversation_id,),
        ).fetchone()
        if not conversation:
            return None
        title = payload.get("title", conversation["title"])
        connection.execute(
            """
            UPDATE conversations
            SET title = ?, updated_at = ?
            WHERE id = ?
            """,
            (title, now_iso(), conversation_id),
        )
        connection.execute(
            "DELETE FROM messages WHERE conversation_id = ?",
            (conversation_id,),
        )
        for index, message in enumerate(payload.get("messages") or []):
            connection.execute(
                """
                INSERT INTO messages (
                  id, conversation_id, position, role, kind, text, image_name
                ) VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    message.get("id") or uuid4().hex,
                    conversation_id,
                    index,
                    message.get("role") or "user",
                    message.get("kind"),
                    message.get("text") or "",
                    message.get("imageName"),
                ),
            )
        connection.commit()
    return get_conversation(conversation_id)
