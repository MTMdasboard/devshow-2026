"""Оркестратор детерминированного налогового движка SalyqRadar 2026."""

from __future__ import annotations

from datetime import date
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_OWN_TRANSFER,
    CATEGORY_REFUND_EXPENSE,
    CATEGORY_REFUND_INCOME,
)
from salyqradar.i18n import localize_parser_warning, normalize_lang
from salyqradar.models import AnalysisParams, AnalysisReport, ParseResult, StatementSummary
from salyqradar.tax_engine.calendar import build_tax_calendar
from salyqradar.tax_engine.classifier import classify_transactions
from salyqradar.tax_engine.risk_detector import detect_risks
from salyqradar.tax_engine.simulator import simulate_regimes
from salyqradar.tax_engine.vat_tracker import evaluate_vat_threshold


def _build_summary(parse_result: ParseResult, transactions: list) -> StatementSummary:
    """Формирует сводные показатели денежного потока по классифицированным операциям."""
    gross_inflow = sum((tx.amount for tx in transactions if tx.direction == "income"), Decimal("0"))
    business_and_p2p = sum(
        (tx.amount for tx in transactions if tx.category in {CATEGORY_BUSINESS_INCOME, CATEGORY_MOBILE_P2P_INCOME}),
        Decimal("0"),
    )
    refunds_to_customers = sum((tx.amount for tx in transactions if tx.category == CATEGORY_REFUND_EXPENSE), Decimal("0"))
    refunds_from_suppliers = sum((tx.amount for tx in transactions if tx.category == CATEGORY_REFUND_INCOME), Decimal("0"))
    excluded_own_inflow = sum(
        (tx.amount for tx in transactions if tx.direction == "income" and tx.category == CATEGORY_OWN_TRANSFER),
        Decimal("0"),
    )
    excluded_own_outflow = sum(
        (tx.amount for tx in transactions if tx.direction == "expense" and tx.category == CATEGORY_OWN_TRANSFER),
        Decimal("0"),
    )
    excluded_own = excluded_own_inflow + excluded_own_outflow

    recognized_expenses = sum(
        (
            tx.amount
            for tx in transactions
            if tx.direction == "expense" and tx.category not in {CATEGORY_OWN_TRANSFER, CATEGORY_REFUND_EXPENSE}
        ),
        Decimal("0"),
    )
    net_revenue = max(Decimal("0"), business_and_p2p - refunds_to_customers)
    gross_outflow = sum((tx.amount for tx in transactions if tx.direction == "expense"), Decimal("0"))
    net_cashflow = (gross_inflow - excluded_own_inflow) - (gross_outflow - excluded_own_outflow)

    return StatementSummary(
        period_start=parse_result.period_start,
        period_end=parse_result.period_end,
        total_transactions=len(transactions),
        gross_inflow_kzt=gross_inflow,
        net_revenue_kzt=net_revenue,
        recognized_expenses_kzt=recognized_expenses,
        excluded_own_transfers_kzt=excluded_own,
        refunds_to_customers_kzt=refunds_to_customers,
        refunds_from_suppliers_kzt=refunds_from_suppliers,
        net_cashflow_kzt=net_cashflow,
        manual_overrides_count=sum(1 for tx in transactions if tx.is_manual_override),
    )


def analyze_statement(
    parse_result: ParseResult,
    params: AnalysisParams | None = None,
) -> AnalysisReport:
    """Выполняет полный цикл классификации и расчёта налоговых показателей НК РК 2026."""
    cfg = params or AnalysisParams()
    lang = normalize_lang(cfg.lang)
    ref_date = cfg.reference_date or parse_result.period_end or date.today()

    classified_txs = classify_transactions(
        parse_result.transactions,
        account_holder_bin=parse_result.account_holder_bin,
        account_holder_name=parse_result.account_holder,
        tag_overrides=cfg.tag_overrides,
        regime_overrides=cfg.regime_overrides,
        lang=lang,
    )

    summary = _build_summary(parse_result, classified_txs)
    vat_status = evaluate_vat_threshold(classified_txs, reference_date=ref_date, lang=lang)
    regime_comparison = simulate_regimes(classified_txs, cfg)

    our_no_vat = next((r for r in regime_comparison if r.regime_code == "our_no_vat"), None)
    estimated_profit = our_no_vat.taxable_profit_kzt if our_no_vat else None
    risks = detect_risks(classified_txs, cfg, estimated_taxable_profit=estimated_profit)

    calendar = build_tax_calendar(cfg, vat_status, reference_date=ref_date)

    warnings = [localize_parser_warning(w, lang) for w in parse_result.warnings] + list(risks.mobile_transfers.warnings)

    return AnalysisReport(
        params=cfg,
        detected_bank=parse_result.detected_bank,
        source_format=parse_result.source_format,
        account_holder=parse_result.account_holder,
        account_holder_bin=parse_result.account_holder_bin,
        summary=summary,
        transactions=classified_txs,
        vat_tracker=vat_status,
        risks=risks,
        regime_comparison=regime_comparison,
        calendar=calendar,
        warnings=warnings,
    )


__all__ = [
    "analyze_statement",
    "build_tax_calendar",
    "classify_transactions",
    "detect_risks",
    "evaluate_vat_threshold",
    "simulate_regimes",
]
