from openai import OpenAI

from app.storage import load_token, token_status

CHAT_MODEL = "gpt-6.2-sol"
EMBEDDING_MODEL = "text-embedding-3-small"
EMBEDDING_DIM = 1536
LOCAL_EMBEDDING_DIM = 64


def model_defaults() -> dict:
    status = token_status()
    return {
        "setupIncomplete": status["setupIncomplete"],
        "chatModel": CHAT_MODEL,
        "embeddingModel": EMBEDDING_MODEL,
        "saved": status["saved"],
        "masked": status["masked"],
    }


def client() -> OpenAI | None:
    token = load_token()
    if not token:
        return None
    return OpenAI(api_key=token)


def check_openai() -> dict:
    defaults = model_defaults()
    openai_client = client()
    if openai_client is None:
        return {
            **defaults,
            "canCall": False,
            "error": "Setup incomplete",
        }
    try:
        embedding = openai_client.embeddings.create(
            model=EMBEDDING_MODEL,
            input="Quill setup check",
        )
        chat = openai_client.chat.completions.create(
            model=CHAT_MODEL,
            messages=[{"role": "user", "content": "Reply with the word ready."}],
            max_completion_tokens=16,
        )
        vector = embedding.data[0].embedding
        reply = (chat.choices[0].message.content or "").strip()
        return {
            **defaults,
            "canCall": True,
            "embeddingSize": len(vector),
            "chatReply": reply,
            "error": None,
        }
    except Exception:
        return {
            **defaults,
            "canCall": False,
            "error": "OpenAI call failed",
        }


def embed_texts(texts: list[str]) -> list[list[float]]:
    openai_client = client()
    if openai_client is None:
        raise RuntimeError("Setup incomplete")
    cleaned = [text if text.strip() else " " for text in texts]
    response = openai_client.embeddings.create(model=EMBEDDING_MODEL, input=cleaned)
    ordered = sorted(response.data, key=lambda item: item.index)
    return [item.embedding for item in ordered]


def complete_chat(messages: list[dict], max_tokens: int = 400) -> str:
    openai_client = client()
    if openai_client is None:
        raise RuntimeError("Setup incomplete")
    response = openai_client.chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        max_completion_tokens=max_tokens,
    )
    return (response.choices[0].message.content or "").strip()


def stream_chat(messages: list[dict], max_tokens: int = 1200):
    openai_client = client()
    if openai_client is None:
        raise RuntimeError("Setup incomplete")
    stream = openai_client.chat.completions.create(
        model=CHAT_MODEL,
        messages=messages,
        max_completion_tokens=max_tokens,
        stream=True,
    )
    for chunk in stream:
        delta = chunk.choices[0].delta.content if chunk.choices else None
        if delta:
            yield delta
