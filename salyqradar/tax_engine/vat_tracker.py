"""Трекер порога обязательной постановки на учёт по НДС (10 000 МРП = 43 250 000 ₸)."""

from __future__ import annotations

import math
from collections import defaultdict
from datetime import date, timedelta
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_REFUND_EXPENSE,
    DEFAULT_LANG,
    VAT_FILING_WORKDAYS,
    VAT_THRESHOLD_KZT,
    VAT_THRESHOLD_MRP,
    add_workdays_kz,
)
from salyqradar.i18n import normalize_lang, tr
from salyqradar.models import MonthlyTurnoverPoint, Transaction, VatTrackerResult


def evaluate_vat_threshold(
    transactions: list[Transaction],
    reference_date: date | None = None,
    lang: str = DEFAULT_LANG,
) -> VatTrackerResult:
    """Рассчитывает нарастающий оборот к порогу НДС, дату превышения и прогноз."""
    resolved_lang = normalize_lang(lang)
    if reference_date is not None:
        target_year = reference_date.year
    elif transactions:
        target_year = max(tx.date.year for tx in transactions)
    else:
        target_year = 2026

    year_txs = sorted(
        (tx for tx in transactions if tx.date.year == target_year),
        key=lambda t: (t.date, t.id),
    )

    accumulated = Decimal("0")
    exceeded_date: date | None = None
    monthly_totals: dict[str, Decimal] = defaultdict(Decimal)

    for tx in year_txs:
        delta = Decimal("0")
        if tx.category in {CATEGORY_BUSINESS_INCOME, CATEGORY_MOBILE_P2P_INCOME}:
            delta = tx.amount
        elif tx.category == CATEGORY_REFUND_EXPENSE:
            delta = -tx.amount

        if delta == 0:
            continue

        accumulated += delta
        month_key = tx.date.strftime("%Y-%m")
        monthly_totals[month_key] += delta

        if exceeded_date is None and accumulated > VAT_THRESHOLD_KZT:
            exceeded_date = tx.date
        elif exceeded_date is not None and accumulated <= VAT_THRESHOLD_KZT:
            # Если возврат в рамках периода вернул оборот ниже порога, сбрасываем точку превышения
            exceeded_date = None

    accumulated = max(Decimal("0"), accumulated)
    is_exceeded = accumulated > VAT_THRESHOLD_KZT
    if not is_exceeded:
        exceeded_date = None

    remaining = max(Decimal("0"), VAT_THRESHOLD_KZT - accumulated)
    exceeded_by = max(Decimal("0"), accumulated - VAT_THRESHOLD_KZT)
    progress = (accumulated / VAT_THRESHOLD_KZT * Decimal("100")) if VAT_THRESHOLD_KZT > 0 else Decimal("0")

    filing_deadline = add_workdays_kz(exceeded_date, VAT_FILING_WORKDAYS) if exceeded_date else None

    # Помесячная кривая нарастающего оборота
    monthly_curve: list[MonthlyTurnoverPoint] = []
    running = Decimal("0")
    for month_key in sorted(monthly_totals.keys()):
        m_val = max(Decimal("0"), monthly_totals[month_key])
        running = max(Decimal("0"), running + monthly_totals[month_key])
        monthly_curve.append(
            MonthlyTurnoverPoint(
                month=month_key,
                monthly_turnover_kzt=m_val,
                cumulative_turnover_kzt=running,
                threshold_kzt=VAT_THRESHOLD_KZT,
            )
        )

    # Расчёт темпа выручки и прогнозной даты превышения порога
    daily_avg = Decimal("0")
    projected_date: date | None = None
    days_to_threshold: int | None = None
    observation_days = 0
    is_tentative = False

    turnover_dates = [
        tx.date for tx in year_txs if tx.category in {CATEGORY_BUSINESS_INCOME, CATEGORY_MOBILE_P2P_INCOME}
    ]
    if turnover_dates and accumulated > 0:
        obs_start = min(turnover_dates)
        max_tx_date = max(tx.date for tx in year_txs)
        obs_end = reference_date if (reference_date and reference_date >= max_tx_date and reference_date.year == target_year) else max_tx_date
        observation_days = max(1, (obs_end - obs_start).days + 1)
        daily_avg = accumulated / Decimal(observation_days)
        is_tentative = observation_days < 7

        if not is_exceeded and daily_avg > 0:
            est_days = math.ceil(float(remaining / daily_avg))
            est_days = max(1, est_days)
            if est_days <= 3650:
                days_to_threshold = est_days
                projected_date = obs_end + timedelta(days=est_days)

    # Определение статуса тревоги
    if is_exceeded:
        status_level = "exceeded"
        threshold_str = f"{VAT_THRESHOLD_KZT:,.0f}".replace(",", " ")
        note = tr(
            "vat.note_exceeded",
            resolved_lang,
            threshold=threshold_str,
            exceeded_date=exceeded_date.isoformat(),
            filing_deadline=filing_deadline.isoformat(),
        )
    elif progress >= Decimal("90") or (days_to_threshold is not None and days_to_threshold <= 30):
        status_level = "critical"
        note = tr("vat.note_critical", resolved_lang)
    elif progress >= Decimal("70") or (days_to_threshold is not None and days_to_threshold <= 60):
        status_level = "warning"
        note = tr("vat.note_warning", resolved_lang)
    else:
        status_level = "ok"
        note = tr("vat.note_ok", resolved_lang)

    return VatTrackerResult(
        target_year=target_year,
        threshold_mrp=VAT_THRESHOLD_MRP,
        threshold_kzt=VAT_THRESHOLD_KZT,
        accumulated_turnover_kzt=accumulated,
        remaining_kzt=remaining,
        exceeded_by_kzt=exceeded_by,
        progress_percent=progress,
        is_exceeded=is_exceeded,
        exceeded_date=exceeded_date,
        filing_deadline=filing_deadline,
        daily_avg_turnover_kzt=daily_avg,
        projected_exceed_date=projected_date,
        days_to_threshold=days_to_threshold,
        observation_days=observation_days,
        is_projection_tentative=is_tentative,
        status_level=status_level,  # type: ignore[arg-type]
        monthly_cumulative=monthly_curve,
        note=note,
    )
