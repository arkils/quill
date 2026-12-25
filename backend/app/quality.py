def recency_stamp(item: dict) -> str:
    stamps = [
        item.get("addedAt") or item.get("added_at"),
        item.get("editedAt") or item.get("edited_at"),
        item.get("lastReadAt") or item.get("last_read_at"),
    ]
    return max((stamp for stamp in stamps if stamp), default="")


def prefer_newer_passages(passages: list[dict]) -> list[dict]:
    kept: list[dict] = []
    for passage in passages:
        replaced = False
        for index, existing in enumerate(kept):
            if not _conflicts(passage.get("text") or "", existing.get("text") or ""):
                continue
            if recency_stamp(passage) > recency_stamp(existing):
                kept[index] = passage
            replaced = True
            break
        if not replaced:
            kept.append(passage)
    return kept


def _conflicts(left: str, right: str) -> bool:
    if left.strip() == right.strip():
        return False
    left_words = _words(left)
    right_words = _words(right)
    if not left_words or not right_words:
        return False
    overlap = len(left_words & right_words) / min(len(left_words), len(right_words))
    return overlap >= 0.4


def _words(text: str) -> set[str]:
    return {token for token in "".join(ch.lower() if ch.isalnum() else " " for ch in text).split() if len(token) > 2}
