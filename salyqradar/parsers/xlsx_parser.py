"""Парсер банковских выписок в формате XLSX на базе zipfile и xml.etree.ElementTree."""

from __future__ import annotations

import io
import re
import xml.etree.ElementTree as ET
import zipfile

from salyqradar.models import ParseResult
from salyqradar.parsers.common import excel_serial_to_date, map_table_rows

# Стандартные числовые форматы Excel для дат и времени
_STANDARD_DATE_FMT_IDS = frozenset({14, 15, 16, 17, 18, 19, 20, 21, 22, 45, 46, 47})
_CELL_REF_RE = re.compile(r"^([A-Z]+)(\d+)$", re.IGNORECASE)


def _local_name(tag: str) -> str:
    """Возвращает локальное имя XML-тега без пространства имён."""
    if "}" in tag:
        return tag.split("}", 1)[1]
    return tag


def _col_letters_to_index(letters: str) -> int:
    """Преобразует буквенный адрес столбца Excel (A, B, ..., AA) в 0-based индекс."""
    idx = 0
    for ch in letters.upper():
        idx = idx * 26 + (ord(ch) - ord("A") + 1)
    return idx - 1


def _read_shared_strings(zf: zipfile.ZipFile) -> list[str]:
    """Читает таблицу общих строк xl/sharedStrings.xml."""
    if "xl/sharedStrings.xml" not in zf.namelist():
        return []
    root = ET.fromstring(zf.read("xl/sharedStrings.xml"))
    strings: list[str] = []
    for si in root:
        if _local_name(si.tag) != "si":
            continue
        parts = [elem.text or "" for elem in si.iter() if _local_name(elem.tag) == "t"]
        strings.append("".join(parts))
    return strings


def _is_date_format_code(code: str) -> bool:
    """Определяет, описывает ли строка формата Excel дату."""
    cleaned = re.sub(r"\[[^\]]*\]", "", code).lower()
    cleaned = re.sub(r'"[^"]*"', "", cleaned)
    return any(token in cleaned for token in ("yy", "dd", "mm")) and "#" not in cleaned and "0.00" not in cleaned


def _read_date_style_indices(zf: zipfile.ZipFile) -> set[int]:
    """Читает xl/styles.xml и возвращает множество индексов стилей cellXfs, относящихся к датам."""
    if "xl/styles.xml" not in zf.namelist():
        return set()

    root = ET.fromstring(zf.read("xl/styles.xml"))
    custom_formats: dict[int, str] = {}
    date_styles: set[int] = set()

    for elem in root:
        lname = _local_name(elem.tag)
        if lname == "numFmts":
            for fmt in elem:
                if _local_name(fmt.tag) == "numFmt":
                    fmt_id = fmt.attrib.get("numFmtId")
                    fmt_code = fmt.attrib.get("formatCode", "")
                    if fmt_id and fmt_id.isdigit():
                        custom_formats[int(fmt_id)] = fmt_code
        elif lname == "cellXfs":
            for xf_idx, xf in enumerate(elem):
                if _local_name(xf.tag) != "xf":
                    continue
                fmt_id_str = xf.attrib.get("numFmtId")
                if not fmt_id_str or not fmt_id_str.isdigit():
                    continue
                fmt_id = int(fmt_id_str)
                if fmt_id in _STANDARD_DATE_FMT_IDS:
                    date_styles.add(xf_idx)
                elif fmt_id in custom_formats and _is_date_format_code(custom_formats[fmt_id]):
                    date_styles.add(xf_idx)

    return date_styles


def _resolve_first_sheet_path(zf: zipfile.ZipFile) -> str:
    """Определяет путь к XML-файлу первого листа книги XLSX."""
    names = set(zf.namelist())
    if "xl/workbook.xml" in names and "xl/_rels/workbook.xml.rels" in names:
        wb_root = ET.fromstring(zf.read("xl/workbook.xml"))
        rels_root = ET.fromstring(zf.read("xl/_rels/workbook.xml.rels"))

        rel_targets: dict[str, str] = {}
        for rel in rels_root:
            if _local_name(rel.tag) == "Relationship":
                rid = rel.attrib.get("Id")
                target = rel.attrib.get("Target", "")
                if rid and target:
                    target_norm = target.lstrip("/")
                    if not target_norm.startswith("xl/"):
                        target_norm = f"xl/{target_norm}"
                    rel_targets[rid] = target_norm

        for elem in wb_root.iter():
            if _local_name(elem.tag) == "sheet":
                for attr_name, attr_val in elem.attrib.items():
                    if attr_name == "r:id" or attr_name.endswith("}id"):
                        target = rel_targets.get(attr_val)
                        if target and target in names:
                            return target

    if "xl/worksheets/sheet1.xml" in names:
        return "xl/worksheets/sheet1.xml"

    sheet_candidates = sorted(n for n in names if n.startswith("xl/worksheets/sheet") and n.endswith(".xml"))
    if sheet_candidates:
        return sheet_candidates[0]
    raise ValueError("В архиве XLSX не найден ни один рабочий лист.")


def _extract_cell_value(
    cell_elem: ET.Element,
    shared_strings: list[str],
    date_styles: set[int],
) -> str:
    """Извлекает строковое представление значения ячейки XLSX."""
    cell_type = cell_elem.attrib.get("t", "")
    style_attr = cell_elem.attrib.get("s", "")
    style_idx = int(style_attr) if style_attr.isdigit() else None

    if cell_type == "inlineStr":
        parts = [elem.text or "" for elem in cell_elem.iter() if _local_name(elem.tag) == "t"]
        return "".join(parts).strip()

    v_text = ""
    for child in cell_elem:
        if _local_name(child.tag) == "v":
            v_text = (child.text or "").strip()
            break

    if not v_text:
        return ""

    if cell_type == "s":
        idx = int(v_text)
        if 0 <= idx < len(shared_strings):
            return shared_strings[idx].strip()
        return ""

    if cell_type in {"str", "e"}:
        return v_text

    if cell_type == "b":
        return "1" if v_text == "1" else "0"

    # Числовая ячейка: проверяем, не отформатирована ли она как дата Excel
    if style_idx is not None and style_idx in date_styles:
        try:
            dt = excel_serial_to_date(float(v_text))
            if dt is not None:
                return dt.isoformat()
        except ValueError:
            pass

    return v_text


def parse_xlsx(data: bytes) -> ParseResult:
    """Разбирает байты XLSX-выписки через стандартную библиотеку без внешних зависимостей."""
    try:
        zf = zipfile.ZipFile(io.BytesIO(data))
    except zipfile.BadZipFile as exc:
        raise ValueError("Файл не является корректным архивом XLSX.") from exc

    with zf:
        shared_strings = _read_shared_strings(zf)
        date_styles = _read_date_style_indices(zf)
        sheet_path = _resolve_first_sheet_path(zf)
        sheet_root = ET.fromstring(zf.read(sheet_path))

        rows: list[list[str]] = []
        for elem in sheet_root.iter():
            if _local_name(elem.tag) != "row":
                continue

            row_dict: dict[int, str] = {}
            max_col = -1
            fallback_col = 0

            for cell in elem:
                if _local_name(cell.tag) != "c":
                    continue
                ref = cell.attrib.get("r", "")
                match = _CELL_REF_RE.match(ref)
                if match:
                    col_idx = _col_letters_to_index(match.group(1))
                else:
                    col_idx = fallback_col
                fallback_col = col_idx + 1
                max_col = max(max_col, col_idx)
                row_dict[col_idx] = _extract_cell_value(cell, shared_strings, date_styles)

            if max_col >= 0:
                row_values = [row_dict.get(i, "") for i in range(max_col + 1)]
                rows.append(row_values)

    return map_table_rows(rows, source_format="xlsx")
