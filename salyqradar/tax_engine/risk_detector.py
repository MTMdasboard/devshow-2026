"""Детектор налоговых рисков по НК РК 2026 (ст. 286, смешение счетов) и Приказу МФ РК № 718."""

from __future__ import annotations

import re
from collections import defaultdict
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_B2B_EXPENSE_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_PERSONAL_EXPENSE,
    CIT_RATE_TOO,
    DEFAULT_LANG,
    IIT_BASE_RATE_IP,
    IIT_HIGH_RATE_IP,
    IIT_PROGRESSIVE_THRESHOLD_KZT,
    MOBILE_TRANSFER_AMOUNT_KZT,
    MOBILE_TRANSFER_CONSECUTIVE_MONTHS,
    MOBILE_TRANSFER_EARLY_AMOUNT_KZT,
    MOBILE_TRANSFER_EARLY_SENDERS,
    MOBILE_TRANSFER_SENDERS_LIMIT,
)
from salyqradar.i18n import normalize_lang, tr
from salyqradar.models import (
    AnalysisParams,
    Art286RiskResult,
    MixedPersonalRiskResult,
    MobileTransferMonthStat,
    MobileTransfersRiskResult,
    RiskAlert,
    RiskReport,
    Transaction,
)

_GENERIC_SENDER_NAMES = frozenset(
    {
        "",
        "физлицо",
        "физическое лицо",
        "клиент",
        "покупатель",
        "отправитель",
        "неизвестно",
        "жеке тұлға",
        "сатып алушы",
        "жіберуші",
        "белгісіз",
        "anon",
        "anonymous",
        "kaspi перевод",
        "kaspi gold",
        "мобильный перевод",
        "мобильді аударым",
        "перевод",
        "аударым",
        "пополнение",
        "толықтыру",
    }
)
_PURPOSE_SENDER_RE = re.compile(
    r"(?:отправитель|жіберуші|от)\s*[:\-]?\s*([А-ЯЁӘҒҚҢӨҰҮҺІA-Z][а-яёәғқңөұүһіa-z]+\s+[А-ЯЁӘҒҚҢӨҰҮҺІA-Z]\.?[а-яёәғқңөұүһіa-z]*)",
    re.IGNORECASE,
)


def _month_index(month_str: str) -> int:
    """Преобразует YYYY-MM в порядковый индекс месяца для проверки непрерывности."""
    year_s, mon_s = month_str.split("-")
    return int(year_s) * 12 + int(mon_s)


def _extract_sender_key(tx: Transaction) -> str | None:
    """Возвращает ключ уникального отправителя P2P или None, если перевод обезличен."""
    if tx.counterparty_bin_iin:
        return f"iin:{tx.counterparty_bin_iin}"

    norm_name = re.sub(r"\s+", " ", (tx.counterparty_name or "").strip().lower()).replace("ё", "е")
    if norm_name and norm_name not in _GENERIC_SENDER_NAMES:
        return f"name:{norm_name}"

    match = _PURPOSE_SENDER_RE.search(tx.purpose or "")
    if match:
        extracted = re.sub(r"\s+", " ", match.group(1).strip().lower()).replace("ё", "е")
        if extracted not in _GENERIC_SENDER_NAMES:
            return f"name:{extracted}"

    return None


def _analyze_art_286(
    transactions: list[Transaction],
    params: AnalysisParams,
    estimated_taxable_profit: Decimal | None,
) -> Art286RiskResult:
    """Оценивает потери вычетов по КПН/ИПН при закупках у контрагентов на СНР (ст. 286 НК РК)."""
    snr_txs = [tx for tx in transactions if tx.category == CATEGORY_B2B_EXPENSE_SNR]
    unk_txs = [tx for tx in transactions if tx.category == CATEGORY_B2B_EXPENSE_UNKNOWN]

    snr_amount = sum((tx.amount for tx in snr_txs), Decimal("0"))
    unk_amount = sum((tx.amount for tx in unk_txs), Decimal("0"))

    if params.entity_type == "too":
        rate = CIT_RATE_TOO
    else:
        if estimated_taxable_profit is not None and estimated_taxable_profit > IIT_PROGRESSIVE_THRESHOLD_KZT:
            rate = IIT_HIGH_RATE_IP
        else:
            rate = IIT_BASE_RATE_IP

    confirmed_loss = snr_amount * rate
    potential_loss = (snr_amount + unk_amount) * rate

    return Art286RiskResult(
        confirmed_snr_amount_kzt=snr_amount,
        unknown_regime_amount_kzt=unk_amount,
        total_at_risk_amount_kzt=snr_amount + unk_amount,
        confirmed_tax_loss_kzt=confirmed_loss,
        potential_tax_loss_kzt=potential_loss,
        applied_tax_rate_percent=rate * Decimal("100"),
        snr_transaction_ids=[tx.id for tx in snr_txs],
        unknown_transaction_ids=[tx.id for tx in unk_txs],
    )


def _analyze_mixed_personal(
    transactions: list[Transaction],
    params: AnalysisParams,
) -> MixedPersonalRiskResult:
    """Выявляет смешение личных расходов и P2P-операций на бизнес-счёте."""
    personal_txs = [tx for tx in transactions if tx.category == CATEGORY_PERSONAL_EXPENSE]
    personal_amount = sum((tx.amount for tx in personal_txs), Decimal("0"))

    p2p_txs = [tx for tx in transactions if tx.category == CATEGORY_MOBILE_P2P_INCOME] if params.entity_type == "too" else []
    p2p_amount = sum((tx.amount for tx in p2p_txs), Decimal("0"))

    if personal_amount > Decimal("500000") or len(personal_txs) >= 5 or p2p_amount > 0:
        level = "critical" if (params.entity_type == "too" and p2p_amount > 0) or len(personal_txs) >= 5 else "warning"
    elif personal_amount > 0:
        level = "warning"
    else:
        level = "ok"

    return MixedPersonalRiskResult(
        personal_expenses_kzt=personal_amount,
        personal_transaction_ids=[tx.id for tx in personal_txs],
        p2p_on_business_account_kzt=p2p_amount,
        p2p_transaction_ids=[tx.id for tx in p2p_txs],
        risk_level=level,  # type: ignore[arg-type]
    )


def _analyze_mobile_transfers(
    transactions: list[Transaction],
    lang: str = DEFAULT_LANG,
) -> MobileTransfersRiskResult:
    """Проверяет входящие мобильные переводы по критериям Приказа МФ РК № 718 от 23.10.2026."""
    p2p_txs = [tx for tx in transactions if tx.category == CATEGORY_MOBILE_P2P_INCOME]
    if not p2p_txs:
        return MobileTransfersRiskResult()

    by_month_senders: dict[str, set[str]] = defaultdict(set)
    by_month_amount: dict[str, Decimal] = defaultdict(Decimal)
    by_month_count: dict[str, int] = defaultdict(int)
    by_month_anon: dict[str, int] = defaultdict(int)

    for tx in p2p_txs:
        m_key = tx.date.strftime("%Y-%m")
        by_month_count[m_key] += 1
        by_month_amount[m_key] += tx.amount
        sender_key = _extract_sender_key(tx)
        if sender_key is not None:
            by_month_senders[m_key].add(sender_key)
        else:
            by_month_anon[m_key] += 1

    months_sorted = sorted(by_month_count.keys())
    monthly_stats: list[MobileTransferMonthStat] = []
    total_anon = 0

    for m_key in months_sorted:
        uniq = len(by_month_senders[m_key])
        anon = by_month_anon[m_key]
        total_anon += anon
        monthly_stats.append(
            MobileTransferMonthStat(
                month=m_key,
                unique_senders=uniq,
                total_transfers_count=by_month_count[m_key],
                total_amount_kzt=by_month_amount[m_key],
                anonymous_transfers_count=anon,
                meets_senders_threshold=uniq >= MOBILE_TRANSFER_SENDERS_LIMIT,
                is_early_warning_month=uniq >= MOBILE_TRANSFER_EARLY_SENDERS,
            )
        )

    # Проверяем все скользящие окна из 3 последовательных календарных месяцев
    # (включая случаи, когда между месяцами с P2P-переводами есть пустые месяцы)
    stats_by_idx = {_month_index(m.month): m for m in monthly_stats}
    min_idx = min(stats_by_idx)
    max_idx = max(stats_by_idx)
    triggered_windows: list[dict] = []
    max_3m_amount = Decimal("0")

    for start_idx in range(min_idx, max_idx + 1):
        w_stats = [stats_by_idx.get(start_idx + offset) for offset in range(MOBILE_TRANSFER_CONSECUTIVE_MONTHS)]
        if not any(w_stats):
            continue
        w_amount = sum((m.total_amount_kzt for m in w_stats if m is not None), Decimal("0"))
        max_3m_amount = max(max_3m_amount, w_amount)
        if all(m is not None and m.meets_senders_threshold for m in w_stats) and w_amount > MOBILE_TRANSFER_AMOUNT_KZT:
            triggered_windows.append(
                {
                    "months": [m.month for m in w_stats if m is not None],
                    "unique_senders": [m.unique_senders for m in w_stats if m is not None],
                    "total_amount_kzt": float(w_amount),
                }
            )

    max_senders = max((m.unique_senders for m in monthly_stats), default=0)
    is_triggered = len(triggered_windows) > 0
    is_early_warning = (
        not is_triggered
        and (
            max_senders >= MOBILE_TRANSFER_EARLY_SENDERS
            or max_3m_amount >= MOBILE_TRANSFER_EARLY_AMOUNT_KZT
        )
    )

    warnings: list[str] = []
    if total_anon > 0:
        warnings.append(tr("risk.mobile_anon_warning", lang, count=total_anon))

    if is_triggered:
        risk_level = "critical"
    elif is_early_warning:
        risk_level = "warning"
    else:
        risk_level = "ok"

    return MobileTransfersRiskResult(
        monthly_stats=monthly_stats,
        triggered_windows=triggered_windows,
        max_3m_amount_kzt=max_3m_amount,
        max_monthly_unique_senders=max_senders,
        is_triggered=is_triggered,
        is_early_warning=is_early_warning,
        risk_level=risk_level,  # type: ignore[arg-type]
        warnings=warnings,
    )


def detect_risks(
    transactions: list[Transaction],
    params: AnalysisParams,
    estimated_taxable_profit: Decimal | None = None,
) -> RiskReport:
    """Выполняет полный аудит налоговых рисков по классифицированным транзакциям."""
    lang = normalize_lang(params.lang)
    art_286 = _analyze_art_286(transactions, params, estimated_taxable_profit)
    mixed = _analyze_mixed_personal(transactions, params)
    mobile = _analyze_mobile_transfers(transactions, lang=lang)

    alerts: list[RiskAlert] = []
    if art_286.confirmed_snr_amount_kzt > 0:
        alerts.append(
            RiskAlert(
                code="ART_286_SNR_LOSS",
                severity="critical",
                title=tr("risk.art286_snr_title", lang),
                description=tr("risk.art286_snr_desc", lang, rate=f"{art_286.applied_tax_rate_percent:.0f}"),
                amount_kzt=art_286.confirmed_tax_loss_kzt,
                transaction_ids=art_286.snr_transaction_ids,
            )
        )
    if art_286.unknown_regime_amount_kzt > 0:
        alerts.append(
            RiskAlert(
                code="ART_286_UNKNOWN_SUPPLIER",
                severity="warning",
                title=tr("risk.art286_unknown_title", lang),
                description=tr("risk.art286_unknown_desc", lang),
                amount_kzt=art_286.unknown_regime_amount_kzt,
                transaction_ids=art_286.unknown_transaction_ids,
            )
        )
    if mobile.is_triggered:
        threshold_str = f"{MOBILE_TRANSFER_AMOUNT_KZT:,.0f}".replace(",", " ")
        alerts.append(
            RiskAlert(
                code="ORDER_718_TRIGGERED",
                severity="critical",
                title=tr("risk.order718_triggered_title", lang),
                description=tr("risk.order718_triggered_desc", lang, threshold=threshold_str),
                amount_kzt=mobile.max_3m_amount_kzt,
                transaction_ids=[tx.id for tx in transactions if tx.category == CATEGORY_MOBILE_P2P_INCOME],
            )
        )
    elif mobile.is_early_warning:
        max_amount_str = f"{mobile.max_3m_amount_kzt:,.0f}".replace(",", " ")
        alerts.append(
            RiskAlert(
                code="ORDER_718_EARLY_WARNING",
                severity="warning",
                title=tr("risk.order718_early_title", lang),
                description=tr(
                    "risk.order718_early_desc",
                    lang,
                    max_senders=mobile.max_monthly_unique_senders,
                    max_amount=max_amount_str,
                ),
                amount_kzt=mobile.max_3m_amount_kzt,
                transaction_ids=[tx.id for tx in transactions if tx.category == CATEGORY_MOBILE_P2P_INCOME],
            )
        )
    if mixed.personal_expenses_kzt > 0 or mixed.p2p_on_business_account_kzt > 0:
        alerts.append(
            RiskAlert(
                code="MIXED_PERSONAL_BUSINESS",
                severity="critical" if mixed.risk_level == "critical" else "warning",
                title=tr("risk.mixed_title", lang),
                description=tr("risk.mixed_desc", lang),
                amount_kzt=mixed.personal_expenses_kzt + mixed.p2p_on_business_account_kzt,
                transaction_ids=mixed.personal_transaction_ids + mixed.p2p_transaction_ids,
            )
        )

    return RiskReport(
        art_286=art_286,
        mixed_personal=mixed,
        mobile_transfers=mobile,
        alerts=alerts,
    )
