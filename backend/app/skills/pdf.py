from pathlib import Path

from pypdf import PdfReader

from app.skills.base import Skill, SkillError, suffix_of


class PdfSkill(Skill):
    name = "pdf"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "file" and suffix_of(source) == ".pdf"

    def read(self, source: dict, data_dir: Path) -> str:
        path = data_dir / "uploads" / source["path"]
        if not path.exists():
            raise SkillError("Uploaded file is missing")
        try:
            reader = PdfReader(str(path))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
        except Exception as error:
            raise SkillError("Could not read PDF") from error
        text = "\n\n".join(page for page in pages if page)
        if not text.strip():
            raise SkillError("PDF contains no extractable text")
        return text
