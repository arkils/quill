from pathlib import Path

from app.skills.base import Skill, SkillError


class NotesSkill(Skill):
    name = "notes"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "note"

    def read(self, source: dict, data_dir: Path) -> str:
        path = data_dir / "notes" / f"{source['id']}.txt"
        if path.exists():
            text = path.read_text(encoding="utf-8")
        else:
            text = source.get("text") or ""
        if not text.strip():
            raise SkillError("Note is empty")
        return text
