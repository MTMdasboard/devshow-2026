"""Единый диспетчер парсеров банковских выписок (.csv, .xlsx, 1CClientBankExchange .txt)."""

from __future__ import annotations

from pathlib import Path

from salyqradar.models import ParseResult
from salyqradar.parsers.clientbank_parser import parse_clientbank
from salyqradar.parsers.csv_parser import parse_csv
from salyqradar.parsers.xlsx_parser import parse_xlsx


def detect_statement_format(data: bytes, filename: str | None = None) -> str:
    """Автоматически определяет формат выписки по сигнатуре содержимого и расширению файла."""
    if data.startswith(b"PK\x03\x04"):
        return "xlsx"

    head_text = data[:1024].decode("utf-8", errors="ignore") + "\n" + data[:1024].decode("cp1251", errors="ignore")
    if "1CClientBankExchange" in head_text or "СекцияДокумент=" in head_text:
        return "1c_txt"

    if filename:
        ext = Path(filename).suffix.lower()
        if ext == ".xlsx":
            return "xlsx"
        if ext == ".txt":
            return "1c_txt"
        if ext == ".csv":
            return "csv"

    return "csv"


def parse_statement(source: str | Path | bytes, filename: str | None = None) -> ParseResult:
    """Читает файл или байты выписки и возвращает унифицированный ParseResult."""
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"Файл выписки не найден: {path}")
        data = path.read_bytes()
        resolved_name = filename or path.name
    elif isinstance(source, bytes):
        data = source
        resolved_name = filename
    else:
        raise TypeError("source должен быть путём к файлу (str | Path) или байтами (bytes).")

    fmt = detect_statement_format(data, resolved_name)
    if fmt == "xlsx":
        return parse_xlsx(data)
    if fmt == "1c_txt":
        return parse_clientbank(data)
    return parse_csv(data)


__all__ = [
    "detect_statement_format",
    "parse_clientbank",
    "parse_csv",
    "parse_statement",
    "parse_xlsx",
]
