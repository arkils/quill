import hashlib
import math
import re
import sqlite3

import sqlite_vec

from app.models import EMBEDDING_DIM, LOCAL_EMBEDDING_DIM, client, embed_texts
from app.storage import db_path, extracted_file, load_sources

CHUNK = 800
STOPWORDS = {
    "a",
    "an",
    "the",
    "and",
    "or",
    "of",
    "to",
    "in",
    "on",
    "for",
    "from",
    "with",
    "my",
    "me",
    "i",
    "we",
    "you",
    "your",
    "is",
    "are",
    "was",
    "be",
    "this",
    "that",
    "may",
    "can",
    "could",
    "please",
    "know",
    "which",
    "what",
    "who",
    "how",
    "here",
    "have",
    "has",
    "had",
    "do",
    "does",
    "did",
    "not",
    "any",
    "hi",
    "hello",
    "thanks",
    "thank",
}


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


def query_tokens(text: str) -> list[str]:
    tokens = []
    seen = set()
    for token in re.findall(r"[a-z0-9]+", (text or "").lower()):
        if len(token) < 2 or token in STOPWORDS or token in seen:
            continue
        seen.add(token)
        tokens.append(token)
    return tokens


def keyword_rank(query: str, passages: list[dict], limit: int = 5) -> list[dict]:
    tokens = query_tokens(query)
    if not tokens or not passages or limit <= 0:
        return []
    passage_tokens = [set(query_tokens(item.get("text") or "")) for item in passages]
    document_frequency = {token: 0 for token in tokens}
    for words in passage_tokens:
        for token in tokens:
            if token in words:
                document_frequency[token] += 1
    total = len(passages)
    scored = []
    query_bigrams = list(zip(tokens, tokens[1:]))
    for item, words in zip(passages, passage_tokens):
        matched = [token for token in tokens if token in words]
        if not matched:
            continue
        score = 0.0
        for token in matched:
            score += math.log((total + 1) / (document_frequency[token] + 1)) + 1.0
        text_tokens = query_tokens(item.get("text") or "")
        text_bigrams = set(zip(text_tokens, text_tokens[1:]))
        score += 2.0 * sum(1 for bigram in query_bigrams if bigram in text_bigrams)
        scored.append((score, len(matched), item))
    scored.sort(key=lambda row: (-row[0], -row[1]))
    return [row[2] for row in scored[:limit]]


def _passage_from_row(row: sqlite3.Row, distance: float) -> dict:
    return {
        "sourceId": row["source_id"],
        "text": row["text"],
        "addedAt": row["added_at"],
        "editedAt": row["edited_at"],
        "lastReadAt": row["last_read_at"],
        "distance": distance,
    }


def _merge_passages(primary: list[dict], secondary: list[dict], limit: int) -> list[dict]:
    merged = []
    seen = set()
    for item in primary + secondary:
        key = (item.get("sourceId"), item.get("text"))
        if key in seen:
            continue
        seen.add(key)
        merged.append(item)
        if len(merged) >= limit:
            break
    return merged


def search(query: str, limit: int = 5) -> list[dict]:
    cleaned = (query or "").strip()
    if not cleaned:
        return []
    status = index_status()
    if not status["ready"] or status["passages"] == 0:
        return []
    with _connect() as connection:
        vector_rows = connection.execute(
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
        keyword_rows = connection.execute(
            """
            SELECT source_id, text, added_at, edited_at, last_read_at
            FROM passages
            """
        ).fetchall()
    vector_hits = [_passage_from_row(row, row["distance"]) for row in vector_rows]
    keyword_hits = keyword_rank(
        cleaned,
        [_passage_from_row(row, 0.0) for row in keyword_rows],
        limit=limit,
    )
    return _merge_passages(keyword_hits, vector_hits, limit)


def _chunks(text: str) -> list[str]:
    cleaned = " ".join(text.split())
    if len(cleaned) <= CHUNK:
        return [cleaned]
    return [cleaned[index : index + CHUNK] for index in range(0, len(cleaned), CHUNK)]
