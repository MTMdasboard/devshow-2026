"""Налоговый календарь РК 2026–2027 с учётом режима и срочных событий по НДС."""

from __future__ import annotations

from datetime import date

from salyqradar.constants import adjust_to_next_workday_kz
from salyqradar.i18n import normalize_lang, tr
from salyqradar.models import AnalysisParams, CalendarEvent, VatTrackerResult


def _add_months(year: int, month: int, delta: int) -> tuple[int, int]:
    """Смещает пару (год, месяц) на delta месяцев вперёд."""
    total = year * 12 + (month - 1) + delta
    return total // 12, (total % 12) + 1


def _urgency(days_left: int) -> str:
    """Возвращает уровень срочности события календаря."""
    if days_left <= 10:
        return "urgent"
    if days_left <= 30:
        return "upcoming"
    return "planned"


def build_tax_calendar(
    params: AnalysisParams,
    vat_status: VatTrackerResult,
    reference_date: date,
) -> list[CalendarEvent]:
    """Формирует перечень ближайших налоговых сроков РК относительно reference_date."""
    lang = normalize_lang(params.lang)
    candidates: list[CalendarEvent] = []

    # 1. Динамическое срочное событие: постановка на учёт по НДС (5 рабочих дней)
    if vat_status.is_exceeded and vat_status.filing_deadline is not None:
        days_left = (vat_status.filing_deadline - reference_date).days
        candidates.append(
            CalendarEvent(
                due_date=vat_status.filing_deadline,
                form_code=tr("cal.vat_reg_code", lang),
                title=tr("cal.vat_reg_title", lang),
                category="vat_registration",
                urgency="urgent",
                days_left=days_left,
                description=tr(
                    "cal.vat_reg_desc",
                    lang,
                    exceeded_date=vat_status.exceeded_date.isoformat() if vat_status.exceeded_date else "",
                ),
            )
        )

    # 2. Ближайшие 2 ежемесячных срока уплаты по ЗП и соцплатежам (25-е число)
    for offset in (0, 1, 2):
        y, m = _add_months(reference_date.year, reference_date.month, offset)
        due = adjust_to_next_workday_kz(date(y, m, 25))
        days_left = (due - reference_date).days
        if days_left >= -3:
            candidates.append(
                CalendarEvent(
                    due_date=due,
                    form_code=tr("cal.monthly_code", lang),
                    title=tr("cal.monthly_title", lang),
                    category="payment",
                    urgency=_urgency(days_left),  # type: ignore[arg-type]
                    days_left=days_left,
                    description=tr("cal.monthly_desc", lang),
                )
            )

    # 3. Статичные контрольные даты 2026–2027 (910.00, 300.00, 100.00/220.00)
    annual_form = "100.00" if params.entity_type == "too" else "220.00"
    static_schedule: list[tuple[date, str, str, str, str, tuple[str, ...]]] = [
        (date(2026, 5, 15), "300.00", tr("cal.vat_q1_submit_title", lang), "reporting", tr("cal.vat_submit_desc", lang), ("our_vat",)),
        (date(2026, 5, 25), "300.00", tr("cal.vat_q1_pay_title", lang), "payment", tr("cal.vat_q1_pay_desc", lang), ("our_vat",)),
        (date(2026, 8, 15), "910.00", tr("cal.f910_h1_submit_title", lang), "reporting", tr("cal.f910_h1_submit_desc", lang), ("snr",)),
        (date(2026, 8, 25), "910.00", tr("cal.f910_h1_pay_title", lang), "payment", tr("cal.f910_h1_pay_desc", lang), ("snr",)),
        (date(2026, 8, 15), "300.00", tr("cal.vat_q2_submit_title", lang), "reporting", tr("cal.vat_submit_desc", lang), ("our_vat",)),
        (date(2026, 8, 25), "300.00", tr("cal.vat_q2_pay_title", lang), "payment", tr("cal.vat_q2_pay_desc", lang), ("our_vat",)),
        (date(2026, 11, 15), "300.00", tr("cal.vat_q3_submit_title", lang), "reporting", tr("cal.vat_submit_desc", lang), ("our_vat",)),
        (date(2026, 11, 25), "300.00", tr("cal.vat_q3_pay_title", lang), "payment", tr("cal.vat_q3_pay_desc", lang), ("our_vat",)),
        (date(2027, 2, 15), "910.00", tr("cal.f910_h2_submit_title", lang), "reporting", tr("cal.f910_h2_submit_desc", lang), ("snr",)),
        (date(2027, 2, 25), "910.00", tr("cal.f910_h2_pay_title", lang), "payment", tr("cal.f910_h2_pay_desc", lang), ("snr",)),
        (date(2027, 2, 15), "300.00", tr("cal.vat_q4_submit_title", lang), "reporting", tr("cal.vat_submit_desc", lang), ("our_vat",)),
        (date(2027, 2, 25), "300.00", tr("cal.vat_q4_pay_title", lang), "payment", tr("cal.vat_q4_pay_desc", lang), ("our_vat",)),
        (
            date(2027, 3, 31),
            annual_form,
            tr("cal.annual_submit_title", lang, form_code=annual_form),
            "reporting",
            tr("cal.annual_submit_desc", lang),
            ("our_no_vat", "our_vat"),
        ),
        (
            date(2027, 4, 10),
            annual_form,
            tr("cal.annual_pay_title", lang),
            "payment",
            tr("cal.annual_pay_desc", lang),
            ("our_no_vat", "our_vat"),
        ),
    ]

    for raw_date, form_code, title, cat, desc, regimes in static_schedule:
        # Показываем события выбранного режима, а также 300.00 если порог НДС уже превышен
        show_vat_because_exceeded = form_code == "300.00" and vat_status.is_exceeded
        if params.current_regime not in regimes and not show_vat_because_exceeded:
            continue
        due = adjust_to_next_workday_kz(raw_date)
        days_left = (due - reference_date).days
        if days_left >= -7:
            candidates.append(
                CalendarEvent(
                    due_date=due,
                    form_code=form_code,
                    title=title,
                    category=cat,  # type: ignore[arg-type]
                    urgency=_urgency(days_left),  # type: ignore[arg-type]
                    days_left=days_left,
                    description=desc,
                )
            )

    candidates.sort(key=lambda e: (e.due_date, e.form_code))

    # Оставляем срочные и ближайшие события в горизонте ~180 дней (но не менее 4 ближайших)
    upcoming = [e for e in candidates if e.days_left <= 180 or e.urgency == "urgent"]
    if len(upcoming) < 4:
        upcoming = candidates[:4]
    return upcoming
