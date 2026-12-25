import threading

from app.storage import load_sources
from app.update_graph import run_update

_lock = threading.Lock()
_state = {
    "status": "idle",
    "progress": 0,
    "message": "",
    "sources": [],
}


def set_progress(progress: int, message: str) -> None:
    with _lock:
        if _state["status"] == "running":
            _state["progress"] = progress
            _state["message"] = message


def current_status() -> dict:
    with _lock:
        snapshot = dict(_state)
        snapshot["sources"] = list(_state["sources"])
        return snapshot


def start_update() -> dict:
    with _lock:
        if _state["status"] == "running":
            snapshot = dict(_state)
            snapshot["sources"] = list(_state["sources"])
            return snapshot
        _state.update(
            {
                "status": "running",
                "progress": 10,
                "message": "Updating knowledge…",
                "sources": load_sources(),
            }
        )
    thread = threading.Thread(target=_run, daemon=True)
    thread.start()
    return current_status()


def _run() -> None:
    try:
        run_update()
        with _lock:
            _state.update(
                {
                    "status": "updated",
                    "progress": 100,
                    "message": "Knowledge update finished",
                    "sources": load_sources(),
                }
            )
    except Exception:
        with _lock:
            _state.update(
                {
                    "status": "error",
                    "progress": 100,
                    "message": "Knowledge update failed",
                    "sources": load_sources(),
                }
            )
