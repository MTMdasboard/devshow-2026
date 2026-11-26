"""Модели данных и контракты взаимодействия парсеров и налогового движка."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field, is_dataclass
from datetime import date
from decimal import Decimal, ROUND_HALF_UP
from typing import Any, Literal

from salyqradar.constants import (
    CATEGORY_OTHER_EXPENSE,
    DEFAULT_LANG,
    REGIME_UNKNOWN,
    SNR_DEFAULT_RATE,
    VAT_THRESHOLD_KZT,
    VAT_THRESHOLD_MRP,
)


def round_kzt(value: Decimal) -> Decimal:
    """Округляет денежное значение в тенге/тиынах по банковскому полуокруглению (2 знака)."""
    return value.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def to_serializable(value: Any) -> Any:
    """Рекурсивно преобразует dataclass, Decimal и date в JSON-совместимые структуры."""
    if is_dataclass(value):
        return {k: to_serializable(v) for k, v in asdict(value).items()}
    if isinstance(value, Decimal):
        return float(round_kzt(value))
    if isinstance(value, date):
        return value.isoformat()
    if isinstance(value, list):
        return [to_serializable(item) for item in value]
    if isinstance(value, tuple):
        return [to_serializable(item) for item in value]
    if isinstance(value, dict):
        return {str(k): to_serializable(v) for k, v in value.items()}
    return value


class SerializableMixin:
    """Миксин для единой сериализации моделей в словари."""

    def to_dict(self) -> dict[str, Any]:
        """Возвращает представление модели в виде словаря для JSON API и отчётов."""
        return to_serializable(self)


@dataclass
class Transaction(SerializableMixin):
    """Унифицированная банковская операция после парсинга и классификации."""

    id: str
    date: date
    amount: Decimal
    direction: Literal["income", "expense"]
    currency: str = "KZT"
    counterparty_name: str = ""
    counterparty_bin_iin: str | None = None
    purpose: str = ""
    document_number: str | None = None
    source_format: Literal["csv", "xlsx", "1c_txt"] = "csv"
    raw_category: str | None = None
    account_number: str | None = None
    category: str = CATEGORY_OTHER_EXPENSE
    counterparty_regime: Literal["our", "snr", "person", "self", "state", "unknown"] = REGIME_UNKNOWN
    is_manual_override: bool = False
    reason: str = ""


@dataclass
class ParseResult(SerializableMixin):
    """Результат разбора банковской выписки любого поддерживаемого формата."""

    transactions: list[Transaction]
    source_format: Literal["csv", "xlsx", "1c_txt"]
    detected_bank: str = "generic"
    account_holder: str | None = None
    account_holder_bin: str | None = None
    account_number: str | None = None
    period_start: date | None = None
    period_end: date | None = None
    warnings: list[str] = field(default_factory=list)


@dataclass
class AnalysisParams(SerializableMixin):
    """Параметры расчёта для детерминированного налогового движка 2026."""

    entity_type: Literal["ip", "too"] = "ip"
    current_regime: Literal["snr", "our_no_vat", "our_vat"] = "snr"
    snr_rate: Decimal = SNR_DEFAULT_RATE
    reference_date: date | None = None
    vat_mode: Literal["included", "added"] = "included"
    include_unknown_b2b_in_deductions: bool = False
    tag_overrides: dict[str, str] = field(default_factory=dict)
    regime_overrides: dict[str, str] = field(default_factory=dict)
    lang: Literal["ru", "kk"] = DEFAULT_LANG  # type: ignore[assignment]


@dataclass
class StatementSummary(SerializableMixin):
    """Сводные показатели денежного потока по выписке."""

    period_start: date | None
    period_end: date | None
    total_transactions: int
    gross_inflow_kzt: Decimal
    net_revenue_kzt: Decimal
    recognized_expenses_kzt: Decimal
    excluded_own_transfers_kzt: Decimal
    refunds_to_customers_kzt: Decimal
    refunds_from_suppliers_kzt: Decimal
    net_cashflow_kzt: Decimal
    manual_overrides_count: int


@dataclass
class MonthlyTurnoverPoint(SerializableMixin):
    """Помесячная точка нарастающего оборота для графика порога НДС."""

    month: str
    monthly_turnover_kzt: Decimal
    cumulative_turnover_kzt: Decimal
    threshold_kzt: Decimal = VAT_THRESHOLD_KZT


@dataclass
class VatTrackerResult(SerializableMixin):
    """Результат мониторинга порога постановки на учёт по НДС (10 000 МРП)."""

    target_year: int
    threshold_mrp: int = VAT_THRESHOLD_MRP
    threshold_kzt: Decimal = VAT_THRESHOLD_KZT
    accumulated_turnover_kzt: Decimal = Decimal("0")
    remaining_kzt: Decimal = VAT_THRESHOLD_KZT
    exceeded_by_kzt: Decimal = Decimal("0")
    progress_percent: Decimal = Decimal("0")
    is_exceeded: bool = False
    exceeded_date: date | None = None
    filing_deadline: date | None = None
    daily_avg_turnover_kzt: Decimal = Decimal("0")
    projected_exceed_date: date | None = None
    days_to_threshold: int | None = None
    observation_days: int = 0
    is_projection_tentative: bool = False
    status_level: Literal["ok", "warning", "critical", "exceeded"] = "ok"
    monthly_cumulative: list[MonthlyTurnoverPoint] = field(default_factory=list)
    note: str = ""


@dataclass
class Art286RiskResult(SerializableMixin):
    """Оценка риска потери вычетов по КПН/ИПН согласно ст. 286 НК РК."""

    confirmed_snr_amount_kzt: Decimal
    unknown_regime_amount_kzt: Decimal
    total_at_risk_amount_kzt: Decimal
    confirmed_tax_loss_kzt: Decimal
    potential_tax_loss_kzt: Decimal
    applied_tax_rate_percent: Decimal
    snr_transaction_ids: list[str] = field(default_factory=list)
    unknown_transaction_ids: list[str] = field(default_factory=list)


@dataclass
class MixedPersonalRiskResult(SerializableMixin):
    """Выявление смешения личных и бизнес-операций на счёте."""

    personal_expenses_kzt: Decimal
    personal_transaction_ids: list[str] = field(default_factory=list)
    p2p_on_business_account_kzt: Decimal = Decimal("0")
    p2p_transaction_ids: list[str] = field(default_factory=list)
    risk_level: Literal["ok", "warning", "critical"] = "ok"


@dataclass
class MobileTransferMonthStat(SerializableMixin):
    """Помесячная статистика входящих мобильных переводов от физлиц."""

    month: str
    unique_senders: int
    total_transfers_count: int
    total_amount_kzt: Decimal
    anonymous_transfers_count: int
    meets_senders_threshold: bool
    is_early_warning_month: bool


@dataclass
class MobileTransfersRiskResult(SerializableMixin):
    """Результат проверки по Приказу МФ РК № 718 (100 лиц / мес 3 мес подряд и > 360 МРП)."""

    monthly_stats: list[MobileTransferMonthStat] = field(default_factory=list)
    triggered_windows: list[dict[str, Any]] = field(default_factory=list)
    max_3m_amount_kzt: Decimal = Decimal("0")
    max_monthly_unique_senders: int = 0
    is_triggered: bool = False
    is_early_warning: bool = False
    risk_level: Literal["ok", "warning", "critical"] = "ok"
    warnings: list[str] = field(default_factory=list)


@dataclass
class RiskAlert(SerializableMixin):
    """Единое предупреждение риск-радара для отображения в интерфейсе и отчёте."""

    code: str
    severity: Literal["info", "warning", "critical"]
    title: str
    description: str
    amount_kzt: Decimal = Decimal("0")
    transaction_ids: list[str] = field(default_factory=list)


@dataclass
class RiskReport(SerializableMixin):
    """Сводный отчёт по всем налоговым рискам."""

    art_286: Art286RiskResult
    mixed_personal: MixedPersonalRiskResult
    mobile_transfers: MobileTransfersRiskResult
    alerts: list[RiskAlert] = field(default_factory=list)


@dataclass
class RegimeSimulation(SerializableMixin):
    """Результат расчёта налоговой нагрузки в конкретном налоговом режиме 2026."""

    regime_code: Literal["snr", "our_no_vat", "our_vat"]
    regime_name: str
    is_available: bool
    availability_note: str
    revenue_base_kzt: Decimal
    deductible_expenses_kzt: Decimal
    non_deductible_snr_kzt: Decimal
    taxable_profit_kzt: Decimal
    income_tax_kzt: Decimal
    output_vat_kzt: Decimal
    input_vat_kzt: Decimal
    vat_payable_kzt: Decimal
    total_tax_kzt: Decimal
    effective_rate_percent: Decimal
    delta_vs_best_kzt: Decimal
    is_recommended: bool
    ip_self_social_reference_kzt: Decimal = Decimal("0")
    assumptions: list[str] = field(default_factory=list)


@dataclass
class CalendarEvent(SerializableMixin):
    """Событие налогового календаря РК 2026."""

    due_date: date
    form_code: str
    title: str
    category: Literal["vat_registration", "reporting", "payment"]
    urgency: Literal["urgent", "upcoming", "planned"]
    days_left: int
    description: str


@dataclass
class AnalysisReport(SerializableMixin):
    """Полный результат анализа банковской выписки движком SalyqRadar 2026."""

    params: AnalysisParams
    detected_bank: str
    source_format: str
    account_holder: str | None
    account_holder_bin: str | None
    summary: StatementSummary
    transactions: list[Transaction]
    vat_tracker: VatTrackerResult
    risks: RiskReport
    regime_comparison: list[RegimeSimulation]
    calendar: list[CalendarEvent]
    warnings: list[str] = field(default_factory=list)
