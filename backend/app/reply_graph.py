import json
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.models import client, complete_chat, stream_chat
from app.quality import prefer_newer_passages, recency_stamp
from app.search import index_status, rebuild_index, search
from app.skills.base import SkillError
from app.skills.image import read_image
from app.storage import load_config, load_guardrails, load_language, load_template


class ReplyState(TypedDict):
    query: str
    history: list
    image_name: str | None
    image_base64: str | None
    image_type: str | None
    image_facts: str
    image_read: bool
    language: str
    template: str
    guardrails: str
    greeting: str
    passages: list
    action: str
    question: str


def prepare(state: ReplyState) -> ReplyState:
    config = load_config()
    return {
        **state,
        "language": load_language(),
        "template": load_template(),
        "guardrails": load_guardrails(),
        "greeting": config.get("greeting") or "Hello",
    }


def read_query_image(state: ReplyState) -> ReplyState:
    image_base64 = (state.get("image_base64") or "").strip()
    if not image_base64:
        return {**state, "image_facts": "", "image_read": False}
    try:
        facts = read_image(image_base64, state.get("image_type"), state.get("query") or "")
    except SkillError as error:
        facts = f"Image reading failed: {error}"
    except Exception:
        facts = "Image reading failed."
    return {**state, "image_facts": facts, "image_read": True}


def search_knowledge(state: ReplyState) -> ReplyState:
    status = index_status()
    if not status.get("ready"):
        try:
            rebuild_index()
        except Exception:
            return {**state, "passages": []}
    query = state.get("query") or ""
    history_text = " ".join(
        message.get("text") or ""
        for message in state.get("history") or []
        if message.get("role") == "user"
    )
    image_facts = state.get("image_facts") or ""
    passages = search(f"{query} {history_text} {image_facts}".strip(), limit=6)
    return {**state, "passages": prefer_newer_passages(passages)}


def plan_reply(state: ReplyState) -> ReplyState:
    history = state.get("history") or []
    user_turns = [message for message in history if message.get("role") == "user"]
    assistant_turns = [message for message in history if message.get("role") == "assistant"]
    if assistant_turns and user_turns:
        return {**state, "action": "draft", "question": ""}

    decision = complete_chat(
        [
            {
                "role": "system",
                "content": (
                    "You help draft email replies. Decide if the assistant must ask the user "
                    "one clarifying question before drafting. Ask only when a needed fact is "
                    "missing from the query, conversation, attached image, and knowledge passages. "
                    "Do not invent record status, payment confirmation, assessment outcomes, or policy. "
                    "Return JSON only: {\"action\":\"question\"|\"draft\",\"question\":\"...\"}."
                ),
            },
            {
                "role": "user",
                "content": _context_block(state),
            },
        ],
        max_tokens=200,
    )
    action = "draft"
    question = ""
    try:
        parsed = json.loads(_extract_json(decision))
        if parsed.get("action") == "question" and (parsed.get("question") or "").strip():
            action = "question"
            question = parsed["question"].strip()
    except Exception:
        action = "draft"
    return {**state, "action": action, "question": question}


def build_reply_graph():
    graph = StateGraph(ReplyState)
    graph.add_node("prepare", prepare)
    graph.add_node("read_query_image", read_query_image)
    graph.add_node("search_knowledge", search_knowledge)
    graph.add_node("plan_reply", plan_reply)
    graph.add_edge(START, "prepare")
    graph.add_edge("prepare", "read_query_image")
    graph.add_edge("read_query_image", "search_knowledge")
    graph.add_edge("search_knowledge", "plan_reply")
    graph.add_edge("plan_reply", END)
    return graph.compile()


REPLY_GRAPH = build_reply_graph()


def run_reply(
    query: str,
    history: list,
    image_name: str | None = None,
    image_base64: str | None = None,
    image_type: str | None = None,
):
    if client() is None:
        yield {"event": "error", "data": {"message": "Setup incomplete"}}
        return

    state = REPLY_GRAPH.invoke(
        {
            "query": query,
            "history": history,
            "image_name": image_name,
            "image_base64": image_base64,
            "image_type": image_type,
            "image_facts": "",
            "image_read": False,
            "language": "",
            "template": "",
            "guardrails": "",
            "greeting": "",
            "passages": [],
            "action": "draft",
            "question": "",
        }
    )
    kind = "question" if state.get("action") == "question" else "draft"
    yield {"event": "meta", "data": {"kind": kind}}

    if kind == "question":
        text = state.get("question") or "I need one more detail before I can draft the reply."
        yield {"event": "token", "data": {"text": text}}
        yield {"event": "done", "data": {"kind": kind, "text": text}}
        return

    collected = []
    for token in stream_chat(_draft_messages(state)):
        collected.append(token)
        yield {"event": "token", "data": {"text": token}}
    yield {"event": "done", "data": {"kind": kind, "text": "".join(collected)}}


def _draft_messages(state: ReplyState) -> list[dict]:
    return [
        {
            "role": "system",
            "content": (
                "You draft email replies for the user to review. "
                "Follow the reply-language notes and the email template. "
                "Use knowledge passages when they help. "
                "Do not invent record status, payment confirmation, assessment outcomes, or policy. "
                "If a needed fact is missing from the query, user-provided image, or knowledge, "
                "say that the information is missing. "
                "Keep facts from the query or user-provided image distinct from facts from the knowledge base. "
                "If two knowledge passages disagree, prefer the newer source using the recency timestamps. "
                "Follow the reply guardrails. "
                "Return only the email reply text."
            ),
        },
        {"role": "user", "content": _context_block(state)},
    ]


def _context_block(state: ReplyState) -> str:
    history_lines = []
    for message in state.get("history") or []:
        role = "User" if message.get("role") == "user" else "Assistant"
        history_lines.append(f"{role}: {message.get('text') or ''}")
    passages = state.get("passages") or []
    passage_lines = []
    for index, passage in enumerate(passages, start=1):
        passage_lines.append(
            f"[{index}] recency={recency_stamp(passage)} added={passage.get('addedAt')} "
            f"edited={passage.get('editedAt')} read={passage.get('lastReadAt')}\n{passage.get('text')}"
        )
    if state.get("image_read"):
        image_line = (
            "Internal context from a user-provided image. "
            "This is extra lookup material, not part of the original query. "
            "Use the facts. Do not mention the image in the reply.\n"
            f"{state.get('image_facts') or 'None'}"
        )
    else:
        image_line = "No user-provided image is present. Image reading was skipped."
    return "\n\n".join(
        [
            f"Greeting: {state.get('greeting') or 'Hello'}",
            f"Reply language:\n{state.get('language') or ''}",
            f"Email template:\n{state.get('template') or ''}",
            f"Reply guardrails:\n{state.get('guardrails') or ''}",
            image_line,
            "Conversation:\n" + ("\n".join(history_lines) or state.get("query") or ""),
            "Internal knowledge passages. Use the facts. Do not name these sources in the reply:\n"
            + ("\n\n".join(passage_lines) or "None"),
        ]
    )


def _extract_json(text: str) -> str:
    start = text.find("{")
    end = text.rfind("}")
    if start == -1 or end == -1 or end <= start:
        return text
    return text[start : end + 1]
