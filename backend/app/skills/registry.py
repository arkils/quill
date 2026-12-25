from pathlib import Path

from app.skills.base import Skill, SkillError
from app.skills.excel import ExcelSkill
from app.skills.notes import NotesSkill
from app.skills.pdf import PdfSkill
from app.skills.text import TextSkill
from app.skills.url import UrlSkill
from app.skills.word import WordSkill

SKILLS: list[Skill] = [
    PdfSkill(),
    WordSkill(),
    ExcelSkill(),
    TextSkill(),
    NotesSkill(),
    UrlSkill(),
]


def list_skills() -> list[str]:
    return [skill.name for skill in SKILLS]


def get_skill(source: dict) -> Skill | None:
    for skill in SKILLS:
        if skill.can_read(source):
            return skill
    return None


def extract_source(source: dict, data_dir: Path) -> str:
    skill = get_skill(source)
    if skill is None:
        raise SkillError("Unsupported file type")
    return skill.read(source, data_dir)
