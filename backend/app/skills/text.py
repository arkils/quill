from pathlib import Path

from app.skills.base import Skill, SkillError, suffix_of


class TextSkill(Skill):
    name = "text"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "file" and suffix_of(source) == ".txt"

    def read(self, source: dict, data_dir: Path) -> str:
        path = data_dir / "uploads" / source["path"]
        if not path.exists():
            raise SkillError("Uploaded file is missing")
        try:
            text = path.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            text = path.read_text(encoding="latin-1")
        except Exception as error:
            raise SkillError("Could not read text file") from error
        if not text.strip():
            raise SkillError("Text file is empty")
        return text
