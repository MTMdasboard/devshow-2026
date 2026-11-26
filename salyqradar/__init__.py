"""Ядро системы экспресс-аудита банковских выписок «НалогРадар 2026» (SalyqRadar)."""

from __future__ import annotations

from pathlib import Path

from salyqradar.models import AnalysisParams, AnalysisReport, ParseResult
from salyqradar.parsers import parse_statement
from salyqradar.tax_engine import analyze_statement


def audit_statement(
    source: str | Path | bytes,
    filename: str | None = None,
    params: AnalysisParams | None = None,
) -> AnalysisReport:
    """Сквозная точка входа: парсит выписку и возвращает полный налоговый отчёт 2026."""
    parsed = parse_statement(source, filename=filename)
    return analyze_statement(parsed, params=params)


__all__ = [
    "AnalysisParams",
    "AnalysisReport",
    "ParseResult",
    "analyze_statement",
    "audit_statement",
    "parse_statement",
]
