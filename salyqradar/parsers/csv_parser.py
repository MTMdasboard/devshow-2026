"""Парсер банковских выписок в формате CSV (UTF-8 / CP1251, разделители ; / ,)."""

from __future__ import annotations

import csv
import io

from salyqradar.models import ParseResult
from salyqradar.parsers.common import decode_bytes, map_table_rows


def _detect_delimiter(text: str) -> str:
    """Выбирает наиболее вероятный разделитель столбцов CSV среди ';', ',', '\\t'."""
    sample_lines = [line for line in text.splitlines()[:40] if line.strip()]
    if not sample_lines:
        return ";"

    best_delim = ";"
    best_score = (-1, -1)  # (ширина_таблицы, частота_максимальной_ширины)

    for delim in (";", ",", "\t"):
        widths: list[int] = []
        for line in sample_lines:
            try:
                parsed = next(csv.reader([line], delimiter=delim))
                widths.append(len(parsed))
            except csv.Error:
                widths.append(1)

        wide_rows = [w for w in widths if w >= 3]
        if not wide_rows:
            continue
        max_width = max(wide_rows)
        freq = sum(1 for w in wide_rows if w == max_width)
        score = (freq, max_width)
        if score > best_score:
            best_score = score
            best_delim = delim

    return best_delim


def parse_csv(data: bytes) -> ParseResult:
    """Разбирает байты CSV-выписки в унифицированный ParseResult."""
    text, _, warnings = decode_bytes(data)
    delimiter = _detect_delimiter(text)
    reader = csv.reader(io.StringIO(text), delimiter=delimiter)
    rows = [[cell.strip() for cell in row] for row in reader]
    return map_table_rows(rows, source_format="csv", initial_warnings=warnings)
