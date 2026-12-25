from pathlib import Path

from docx import Document

from app.skills.base import Skill, SkillError, suffix_of


class WordSkill(Skill):
    name = "word"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "file" and suffix_of(source) in {".docx", ".doc"}

    def read(self, source: dict, data_dir: Path) -> str:
        path = data_dir / "uploads" / source["path"]
        if not path.exists():
            raise SkillError("Uploaded file is missing")
        suffix = path.suffix.lower()
        if suffix == ".docx" or _looks_like_docx(path):
            return _read_docx(path)
        if suffix == ".doc":
            return _read_doc(path)
        raise SkillError("Unsupported file type")


def _looks_like_docx(path: Path) -> bool:
    return path.read_bytes()[:2] == b"PK"


def _read_docx(path: Path) -> str:
    try:
        document = Document(str(path))
    except Exception as error:
        raise SkillError("Could not read Word document") from error
    parts = [paragraph.text.strip() for paragraph in document.paragraphs if paragraph.text.strip()]
    for table in document.tables:
        for row in table.rows:
            cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            if cells:
                parts.append(" | ".join(cells))
    text = "\n".join(parts)
    if not text.strip():
        raise SkillError("Word document contains no extractable text")
    return text


def _read_doc(path: Path) -> str:
    data = path.read_bytes()
    chunks = []
    current = []
    for byte in data:
        if 32 <= byte <= 126:
            current.append(chr(byte))
        else:
            if len(current) >= 4:
                chunks.append("".join(current))
            current = []
    if len(current) >= 4:
        chunks.append("".join(current))
    text = "\n".join(chunk for chunk in chunks if not chunk.startswith("Microsoft"))
    if not text.strip():
        raise SkillError("Could not read Word document")
    return text
