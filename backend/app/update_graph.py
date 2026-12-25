from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from app.search import rebuild_index
from app.skills.base import SkillError
from app.skills.registry import extract_source
from app.skills.url import scan_website
from app.storage import data_dir, extracted_file, load_sources, mark_source_update, now_iso


class UpdateState(TypedDict):
    progress: int
    message: str


def scan_websites(state: UpdateState) -> UpdateState:
    folder = data_dir()
    stamp = now_iso()
    for source in load_sources():
        if source.get("type") != "url":
            continue
        result = scan_website(source, folder)
        if result["status"] == "failed":
            mark_source_update(
                source["id"],
                error=result.get("error") or "Failed to read",
                scan_status="failed",
                included=False,
                last_read_at=source.get("lastReadAt"),
            )
            extracted = extracted_file(source["id"])
            if extracted.exists() and not source.get("lastReadAt"):
                extracted.unlink()
            continue
        extracted_file(source["id"]).write_text(result["text"], encoding="utf-8")
        mark_source_update(
            source["id"],
            error=result["error"],
            scan_status=result["status"],
            included=True,
            last_read_at=stamp if result["status"] == "ok" else source.get("lastReadAt") or stamp,
        )
    from app.update_job import set_progress

    set_progress(45, "Websites scanned")
    return {"progress": 45, "message": "Websites scanned"}


def read_documents(state: UpdateState) -> UpdateState:
    folder = data_dir()
    stamp = now_iso()
    for source in load_sources():
        if source.get("type") == "url":
            continue
        try:
            text = extract_source(source, folder)
            extracted_file(source["id"]).write_text(text, encoding="utf-8")
            mark_source_update(
                source["id"],
                error=None,
                scan_status=None,
                included=True,
                last_read_at=stamp,
            )
        except SkillError as error:
            extracted = extracted_file(source["id"])
            if extracted.exists():
                extracted.unlink()
            mark_source_update(
                source["id"],
                error=str(error),
                scan_status=None,
                included=False,
                last_read_at=source.get("lastReadAt"),
            )
    from app.update_job import set_progress

    set_progress(75, "Documents and notes read")
    return {"progress": 75, "message": "Documents and notes read"}


def rebuild_search(state: UpdateState) -> UpdateState:
    rebuild_index()
    return {"progress": 100, "message": "Knowledge update finished"}


def build_update_graph():
    graph = StateGraph(UpdateState)
    graph.add_node("scan_websites", scan_websites)
    graph.add_node("read_documents", read_documents)
    graph.add_node("rebuild_search", rebuild_search)
    graph.add_edge(START, "scan_websites")
    graph.add_edge("scan_websites", "read_documents")
    graph.add_edge("read_documents", "rebuild_search")
    graph.add_edge("rebuild_search", END)
    return graph.compile()


UPDATE_GRAPH = build_update_graph()


def run_update() -> dict:
    return UPDATE_GRAPH.invoke({"progress": 10, "message": "Updating knowledge…"})
