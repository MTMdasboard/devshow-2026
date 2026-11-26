"""Симулятор налоговых режимов РК 2026: СНР (2%-6%) vs ОУР без НДС vs ОУР с НДС 16%."""

from __future__ import annotations

import re
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_B2B_EXPENSE_OUR,
    CATEGORY_B2B_EXPENSE_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN,
    CATEGORY_BANK_FEE,
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_OTHER_EXPENSE,
    CATEGORY_PAYROLL_TAX_EXPENSE,
    CATEGORY_REFUND_EXPENSE,
    CATEGORY_REFUND_INCOME,
    CIT_RATE_TOO,
    IIT_BASE_RATE_IP,
    IIT_HIGH_RATE_IP,
    IIT_PROGRESSIVE_THRESHOLD_KZT,
    MZP_2026,
    OPVR_RATE_2026,
    SNR_LIMIT_KZT,
    SNR_MAX_RATE,
    SNR_MIN_RATE,
    VAT_RATE,
    VAT_THRESHOLD_KZT,
)
from salyqradar.models import AnalysisParams, RegimeSimulation, Transaction
from salyqradar.parsers.common import parse_amount

_EXPLICIT_VAT_RE = re.compile(
    r"(?:сумма\s+)?ндс(?:\s*\d{1,2}\s*%)?\s*(?:[:\-=]\s*|\s+(?=\d[\d\s\xa0.,]*\s*(?:₸|тг|тенге|kzt)))(\d[\d\s\xa0.,]*)(?!\s*%)",
    re.IGNORECASE,
)


def calculate_our_income_tax(taxable_profit: Decimal, entity_type: str) -> Decimal:
    """Рассчитывает КПН 20% для ТОО или прогрессивный ИПН 10%/15% для ИП на ОУР."""
    if taxable_profit <= 0:
        return Decimal("0")
    if entity_type == "too":
        return taxable_profit * CIT_RATE_TOO

    if taxable_profit <= IIT_PROGRESSIVE_THRESHOLD_KZT:
        return taxable_profit * IIT_BASE_RATE_IP

    base_part = IIT_PROGRESSIVE_THRESHOLD_KZT * IIT_BASE_RATE_IP
    excess_part = (taxable_profit - IIT_PROGRESSIVE_THRESHOLD_KZT) * IIT_HIGH_RATE_IP
    return base_part + excess_part


def _estimate_input_vat_for_our_expense(tx: Transaction) -> Decimal:
    """Оценивает входящий НДС к зачёту по подтверждённой ОУР-закупке."""
    match = _EXPLICIT_VAT_RE.search(tx.purpose or "")
    if match:
        parsed = parse_amount(match.group(1))
        if parsed is not None and Decimal("0") < parsed < tx.amount:
            return parsed
    return tx.amount * VAT_RATE / (Decimal("1") + VAT_RATE)


def _estimate_ip_self_social_reference(transactions: list[Transaction], entity_type: str) -> Decimal:
    """Справочный расчёт минимальных ежемесячных взносов ИП за себя от МЗП 85 000 ₸."""
    if entity_type != "ip":
        return Decimal("0")
    months = len({tx.date.strftime("%Y-%m") for tx in transactions}) or 1
    # ОПВ 10% + ОПВР 3.5% + СО 5% от 1 МЗП + ВОСМС 5% от 1.4 МЗП
    monthly = (
        MZP_2026 * Decimal("0.10")
        + MZP_2026 * OPVR_RATE_2026
        + MZP_2026 * Decimal("0.05")
        + (MZP_2026 * Decimal("1.4")) * Decimal("0.05")
    )
    return monthly * Decimal(months)


def simulate_regimes(
    transactions: list[Transaction],
    params: AnalysisParams,
) -> list[RegimeSimulation]:
    """Моделирует налоговую нагрузку на реальных цифрах выписки для 3 режимов РК 2026."""
    if params.snr_rate < SNR_MIN_RATE or params.snr_rate > SNR_MAX_RATE:
        raise ValueError(
            f"Ставка СНР должна быть в диапазоне от {SNR_MIN_RATE} до {SNR_MAX_RATE} (получено: {params.snr_rate})."
        )
    if params.vat_mode not in {"included", "added"}:
        raise ValueError(f"Неподдерживаемый режим НДС: {params.vat_mode}")

    gross_business = sum(
        (tx.amount for tx in transactions if tx.category in {CATEGORY_BUSINESS_INCOME, CATEGORY_MOBILE_P2P_INCOME}),
        Decimal("0"),
    )
    refund_to_clients = sum(
        (tx.amount for tx in transactions if tx.category == CATEGORY_REFUND_EXPENSE),
        Decimal("0"),
    )
    net_revenue = max(Decimal("0"), gross_business - refund_to_clients)

    refund_from_suppliers = sum(
        (tx.amount for tx in transactions if tx.category == CATEGORY_REFUND_INCOME),
        Decimal("0"),
    )

    deductible_cats = {
        CATEGORY_B2B_EXPENSE_OUR,
        CATEGORY_PAYROLL_TAX_EXPENSE,
        CATEGORY_BANK_FEE,
        CATEGORY_OTHER_EXPENSE,
    }
    if params.include_unknown_b2b_in_deductions:
        deductible_cats.add(CATEGORY_B2B_EXPENSE_UNKNOWN)

    raw_deductible = sum((tx.amount for tx in transactions if tx.category in deductible_cats), Decimal("0"))
    deductible_expenses = max(Decimal("0"), raw_deductible - refund_from_suppliers)

    non_deductible_cats = {CATEGORY_B2B_EXPENSE_SNR}
    if not params.include_unknown_b2b_in_deductions:
        non_deductible_cats.add(CATEGORY_B2B_EXPENSE_UNKNOWN)
    non_deductible_snr = sum((tx.amount for tx in transactions if tx.category in non_deductible_cats), Decimal("0"))

    ip_social_ref = _estimate_ip_self_social_reference(transactions, params.entity_type)

    # 1. СНР на основе упрощённой декларации (2%-6%)
    snr_available = net_revenue <= SNR_LIMIT_KZT
    snr_tax = net_revenue * params.snr_rate
    snr_rate_pct = params.snr_rate * Decimal("100")
    snr_sim = RegimeSimulation(
        regime_code="snr",
        regime_name=f"СНР упрощённая декларация ({snr_rate_pct:.1f}%)",
        is_available=snr_available,
        availability_note=(
            "Режим доступен (в пределах годового лимита 600 000 МРП / 2,595 млрд ₸)."
            if snr_available
            else "Лимит СНР 600 000 МРП (2 595 000 000 ₸) превышен."
        ),
        revenue_base_kzt=net_revenue,
        deductible_expenses_kzt=Decimal("0"),
        non_deductible_snr_kzt=Decimal("0"),
        taxable_profit_kzt=net_revenue,
        income_tax_kzt=snr_tax,
        output_vat_kzt=Decimal("0"),
        input_vat_kzt=Decimal("0"),
        vat_payable_kzt=Decimal("0"),
        total_tax_kzt=snr_tax,
        effective_rate_percent=(snr_tax / net_revenue * Decimal("100")) if net_revenue > 0 else Decimal("0"),
        delta_vs_best_kzt=Decimal("0"),
        is_recommended=False,
        ip_self_social_reference_kzt=ip_social_ref,
        assumptions=[
            "Освобождение от НДС и социального налога сохранено.",
            "Предупреждение для B2B: клиенты на ОУР не смогут отнести покупки у вас на вычет по ст. 286 НК РК.",
        ],
    )

    # 2. ОУР без НДС
    our_no_vat_available = net_revenue <= VAT_THRESHOLD_KZT
    our_no_vat_profit = max(Decimal("0"), net_revenue - deductible_expenses)
    our_no_vat_tax = calculate_our_income_tax(our_no_vat_profit, params.entity_type)
    income_tax_label = "КПН 20%" if params.entity_type == "too" else "прогрессивный ИПН 10%/15%"
    our_no_vat_sim = RegimeSimulation(
        regime_code="our_no_vat",
        regime_name=f"ОУР без НДС ({income_tax_label})",
        is_available=our_no_vat_available,
        availability_note=(
            "Режим доступен (оборот в пределах порога НДС 10 000 МРП / 43,25 млн ₸)."
            if our_no_vat_available
            else "Режим недоступен: оборот превысил порог НДС 43 250 000 ₸ — требуется постановка на НДС."
        ),
        revenue_base_kzt=net_revenue,
        deductible_expenses_kzt=deductible_expenses,
        non_deductible_snr_kzt=non_deductible_snr,
        taxable_profit_kzt=our_no_vat_profit,
        income_tax_kzt=our_no_vat_tax,
        output_vat_kzt=Decimal("0"),
        input_vat_kzt=Decimal("0"),
        vat_payable_kzt=Decimal("0"),
        total_tax_kzt=our_no_vat_tax,
        effective_rate_percent=(our_no_vat_tax / net_revenue * Decimal("100")) if net_revenue > 0 else Decimal("0"),
        delta_vs_best_kzt=Decimal("0"),
        is_recommended=False,
        ip_self_social_reference_kzt=ip_social_ref,
        assumptions=[
            "Закупки у контрагентов на СНР исключены из вычетов по ст. 286 НК РК.",
            (
                "Неподтверждённые B2B-расходы консервативно не включены в вычеты до подтверждения ОУР."
                if not params.include_unknown_b2b_in_deductions
                else "Неподтверждённые B2B-расходы условно включены в вычеты."
            ),
        ],
    )

    # 3. ОУР с НДС 16%
    if params.vat_mode == "included":
        revenue_ex_vat = net_revenue / (Decimal("1") + VAT_RATE)
        output_vat = net_revenue - revenue_ex_vat
        vat_mode_note = "Модель «в том числе НДС» (16/116 от текущей выручки без повышения цен клиентам)."
    else:
        revenue_ex_vat = net_revenue
        output_vat = net_revenue * VAT_RATE
        vat_mode_note = "Модель «НДС 16% сверху» к текущей выручке."

    our_b2b_txs = [tx for tx in transactions if tx.category == CATEGORY_B2B_EXPENSE_OUR]
    raw_input_vat = sum((_estimate_input_vat_for_our_expense(tx) for tx in our_b2b_txs), Decimal("0"))
    raw_our_b2b_amount = sum((tx.amount for tx in our_b2b_txs), Decimal("0"))

    # Корректируем зачётный НДС на возвраты от поставщиков:
    # если возврат от поставщика с БИН/ИИН из ОУР-закупок или с упоминанием НДС — вычитаем его НДС напрямую,
    # иначе уменьшаем пропорционально доле ОУР-закупок в вычитаемых расходах.
    vat_refund_adjustment = Decimal("0")
    if refund_from_suppliers > 0 and raw_input_vat > 0 and raw_deductible > 0:
        our_bins = {tx.counterparty_bin_iin for tx in our_b2b_txs if tx.counterparty_bin_iin}
        refund_txs = [tx for tx in transactions if tx.category == CATEGORY_REFUND_INCOME]
        unmatched_refund = Decimal("0")
        for r_tx in refund_txs:
            purpose_low = (r_tx.purpose or "").lower()
            is_our_supplier_refund = (
                (r_tx.counterparty_bin_iin and r_tx.counterparty_bin_iin in our_bins)
                or "ндс" in purpose_low
                or "эсф" in purpose_low
            )
            if is_our_supplier_refund:
                vat_refund_adjustment += _estimate_input_vat_for_our_expense(r_tx)
            else:
                unmatched_refund += r_tx.amount
        if unmatched_refund > 0:
            our_share = min(Decimal("1"), raw_our_b2b_amount / raw_deductible)
            vat_refund_adjustment += unmatched_refund * our_share * VAT_RATE / (Decimal("1") + VAT_RATE)

    input_vat = max(Decimal("0"), raw_input_vat - vat_refund_adjustment)
    vat_payable = max(Decimal("0"), output_vat - input_vat)

    deductible_ex_vat = max(Decimal("0"), deductible_expenses - input_vat)
    profit_ex_vat = max(Decimal("0"), revenue_ex_vat - deductible_ex_vat)
    our_vat_income_tax = calculate_our_income_tax(profit_ex_vat, params.entity_type)
    our_vat_total = our_vat_income_tax + vat_payable

    our_vat_assumptions = [
        vat_mode_note,
        "Зачётный НДС (16/116) учтён только по подтверждённым ОУР-закупкам (при наличии ЭСФ).",
    ]
    if vat_refund_adjustment > 0:
        our_vat_assumptions.append("Зачётный НДС скорректирован на возвраты от поставщиков.")

    our_vat_sim = RegimeSimulation(
        regime_code="our_vat",
        regime_name=f"ОУР с НДС 16% ({income_tax_label} + НДС)",
        is_available=True,
        availability_note="Режим доступен без верхнего лимита по обороту.",
        revenue_base_kzt=revenue_ex_vat,
        deductible_expenses_kzt=deductible_ex_vat,
        non_deductible_snr_kzt=non_deductible_snr,
        taxable_profit_kzt=profit_ex_vat,
        income_tax_kzt=our_vat_income_tax,
        output_vat_kzt=output_vat,
        input_vat_kzt=input_vat,
        vat_payable_kzt=vat_payable,
        total_tax_kzt=our_vat_total,
        effective_rate_percent=(our_vat_total / net_revenue * Decimal("100")) if net_revenue > 0 else Decimal("0"),
        delta_vs_best_kzt=Decimal("0"),
        is_recommended=False,
        ip_self_social_reference_kzt=ip_social_ref,
        assumptions=our_vat_assumptions,
    )

    sims = [snr_sim, our_no_vat_sim, our_vat_sim]
    available_sims = [s for s in sims if s.is_available]
    best_sim = min(available_sims, key=lambda s: s.total_tax_kzt) if available_sims else min(sims, key=lambda s: s.total_tax_kzt)

    for sim in sims:
        sim.delta_vs_best_kzt = sim.total_tax_kzt - best_sim.total_tax_kzt
        sim.is_recommended = sim is best_sim

    return sims
