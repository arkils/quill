import hashlib
import math
import sqlite3

import sqlite_vec

from app.models import EMBEDDING_DIM, LOCAL_EMBEDDING_DIM, client, embed_texts
from app.storage import db_path, extracted_file, load_sources

CHUNK = 800


def _connect() -> sqlite3.Connection:
    connection = sqlite3.connect(db_path())
    connection.row_factory = sqlite3.Row
    connection.enable_load_extension(True)
    sqlite_vec.load(connection)
    connection.enable_load_extension(False)
    return connection


def current_dim() -> int:
    return EMBEDDING_DIM if client() is not None else LOCAL_EMBEDDING_DIM


def local_embed(text: str) -> list[float]:
    vector = [0.0] * LOCAL_EMBEDDING_DIM
    for token in text.lower().split():
        digest = hashlib.sha256(token.encode("utf-8")).digest()
        vector[int.from_bytes(digest[:2], "big") % LOCAL_EMBEDDING_DIM] += 1.0
    norm = math.sqrt(sum(value * value for value in vector)) or 1.0
    return [value / norm for value in vector]


def embed(text: str) -> list[float]:
    if client() is not None:
        return embed_texts([text])[0]
    return local_embed(text)


def embed_many(texts: list[str]) -> list[list[float]]:
    if not texts:
        return []
    if client() is not None:
        return embed_texts(texts)
    return [local_embed(text) for text in texts]


def rebuild_index() -> dict:
    sources = load_sources()
    passages = []
    for source in sources:
        if not source.get("included"):
            continue
        path = extracted_file(source["id"])
        if not path.exists():
            continue
        text = path.read_text(encoding="utf-8").strip()
        if not text:
            continue
        for chunk in _chunks(text):
            passages.append(
                {
                    "sourceId": source["id"],
                    "text": chunk,
                    "addedAt": source.get("addedAt"),
                    "editedAt": source.get("editedAt"),
                    "lastReadAt": source.get("lastReadAt"),
                }
            )

    dim = current_dim()
    vectors = embed_many([passage["text"] for passage in passages])
    with _connect() as connection:
        connection.execute("DROP TABLE IF EXISTS vec_passages")
        connection.execute("DROP TABLE IF EXISTS passages")
        connection.execute("DROP TABLE IF EXISTS index_meta")
        connection.execute(
            """
            CREATE TABLE passages (
              id INTEGER PRIMARY KEY,
              source_id TEXT NOT NULL,
              text TEXT NOT NULL,
              added_at TEXT,
              edited_at TEXT,
              last_read_at TEXT
            )
            """
        )
        connection.execute(
            """
            CREATE TABLE index_meta (
              key TEXT PRIMARY KEY,
              value TEXT NOT NULL
            )
            """
        )
        connection.execute(
            "INSERT INTO index_meta (key, value) VALUES ('embedding_dim', ?)",
            (str(dim),),
        )
        connection.execute(f"CREATE VIRTUAL TABLE vec_passages USING vec0(embedding float[{dim}])")
        for passage, vector in zip(passages, vectors):
            cursor = connection.execute(
                """
                INSERT INTO passages (source_id, text, added_at, edited_at, last_read_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    passage["sourceId"],
                    passage["text"],
                    passage["addedAt"],
                    passage["editedAt"],
                    passage["lastReadAt"],
                ),
            )
            connection.execute(
                "INSERT INTO vec_passages(rowid, embedding) VALUES (?, ?)",
                (cursor.lastrowid, sqlite_vec.serialize_float32(vector)),
            )
        connection.commit()
    return {"passages": len(passages), "sources": len({item["sourceId"] for item in passages})}


def _stored_dim(connection: sqlite3.Connection) -> int | None:
    tables = {
        row[0]
        for row in connection.execute(
            "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
        )
    }
    if "index_meta" not in tables:
        return LOCAL_EMBEDDING_DIM if "passages" in tables else None
    row = connection.execute(
        "SELECT value FROM index_meta WHERE key = 'embedding_dim'"
    ).fetchone()
    if not row:
        return None
    return int(row[0])


def index_status() -> dict:
    with _connect() as connection:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master WHERE type IN ('table', 'view')"
            )
        }
        if "passages" not in tables:
            return {"ready": False, "passages": 0, "sourceIds": []}
        stored_dim = _stored_dim(connection)
        if stored_dim != current_dim():
            return {"ready": False, "passages": 0, "sourceIds": []}
        rows = connection.execute("SELECT DISTINCT source_id FROM passages").fetchall()
        count = connection.execute("SELECT COUNT(*) FROM passages").fetchone()[0]
    return {"ready": True, "passages": count, "sourceIds": [row[0] for row in rows]}


def search(query: str, limit: int = 5) -> list[dict]:
    cleaned = (query or "").strip()
    if not cleaned:
        return []
    status = index_status()
    if not status["ready"] or status["passages"] == 0:
        return []
    with _connect() as connection:
        rows = connection.execute(
            """
            SELECT passages.source_id, passages.text, passages.added_at, passages.edited_at,
                   passages.last_read_at, vec_passages.distance
            FROM vec_passages
            JOIN passages ON passages.id = vec_passages.rowid
            WHERE vec_passages.embedding MATCH ?
              AND k = ?
            ORDER BY vec_passages.distance
            """,
            (sqlite_vec.serialize_float32(embed(cleaned)), limit),
        ).fetchall()
    return [
        {
            "sourceId": row["source_id"],
            "text": row["text"],
            "addedAt": row["added_at"],
            "editedAt": row["edited_at"],
            "lastReadAt": row["last_read_at"],
            "distance": row["distance"],
        }
        for row in rows
    ]


def _chunks(text: str) -> list[str]:
    cleaned = " ".join(text.split())
    if len(cleaned) <= CHUNK:
        return [cleaned]
    return [cleaned[index : index + CHUNK] for index in range(0, len(cleaned), CHUNK)]
