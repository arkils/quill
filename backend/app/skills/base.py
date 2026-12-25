from pathlib import Path


class SkillError(Exception):
    pass


class Skill:
    name = "skill"

    def can_read(self, source: dict) -> bool:
        return False

    def read(self, source: dict, data_dir: Path) -> str:
        raise SkillError("This skill cannot read the source")


def suffix_of(source: dict) -> str:
    return Path(source.get("name") or "").suffix.lower()
