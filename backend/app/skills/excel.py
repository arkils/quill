from pathlib import Path

import xlrd
from openpyxl import load_workbook

from app.skills.base import Skill, SkillError, suffix_of


class ExcelSkill(Skill):
    name = "excel"

    def can_read(self, source: dict) -> bool:
        return source.get("type") == "file" and suffix_of(source) in {".xlsx", ".xls"}

    def read(self, source: dict, data_dir: Path) -> str:
        path = data_dir / "uploads" / source["path"]
        if not path.exists():
            raise SkillError("Uploaded file is missing")
        suffix = path.suffix.lower()
        if suffix == ".xlsx":
            return _read_xlsx(path)
        if suffix == ".xls":
            return _read_xls(path)
        raise SkillError("Unsupported file type")


def _read_xlsx(path: Path) -> str:
    try:
        workbook = load_workbook(str(path), data_only=True, read_only=True)
    except Exception as error:
        raise SkillError("Could not read Excel file") from error
    lines = []
    for sheet in workbook.worksheets:
        lines.append(sheet.title)
        for row in sheet.iter_rows(values_only=True):
            values = [str(cell).strip() for cell in row if cell is not None and str(cell).strip()]
            if values:
                lines.append(" | ".join(values))
    workbook.close()
    text = "\n".join(lines)
    if not text.strip():
        raise SkillError("Excel file contains no extractable text")
    return text


def _read_xls(path: Path) -> str:
    try:
        workbook = xlrd.open_workbook(str(path))
    except Exception as error:
        raise SkillError("Could not read Excel file") from error
    lines = []
    for sheet in workbook.sheets():
        lines.append(sheet.name)
        for row_index in range(sheet.nrows):
            values = [
                str(sheet.cell_value(row_index, col_index)).strip()
                for col_index in range(sheet.ncols)
                if str(sheet.cell_value(row_index, col_index)).strip()
            ]
            if values:
                lines.append(" | ".join(values))
    text = "\n".join(lines)
    if not text.strip():
        raise SkillError("Excel file contains no extractable text")
    return text
