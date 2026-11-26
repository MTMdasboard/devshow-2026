"""Детерминированный классификатор банковских операций с поддержкой ручного переопределения."""

from __future__ import annotations

import re
from dataclasses import replace

from salyqradar.constants import (
    CATEGORY_B2B_EXPENSE_OUR,
    CATEGORY_B2B_EXPENSE_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN,
    CATEGORY_BANK_FEE,
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_OTHER_EXPENSE,
    CATEGORY_OWN_TRANSFER,
    CATEGORY_PAYROLL_TAX_EXPENSE,
    CATEGORY_PERSONAL_EXPENSE,
    CATEGORY_REFUND_EXPENSE,
    CATEGORY_REFUND_INCOME,
    REGIME_OUR,
    REGIME_PERSON,
    REGIME_SELF,
    REGIME_SNR,
    REGIME_STATE,
    REGIME_UNKNOWN,
    VALID_CATEGORIES,
    VALID_COUNTERPARTY_REGIMES,
)
from salyqradar.models import Transaction

_OWN_TRANSFER_MARKERS = (
    "между своими счетами",
    "перевод собственных средств",
    "собственных средств",
    "пополнение счёта собственными",
    "пополнение счета собственными",
    "на свой счёт",
    "на свой счет",
    "внесение наличной выручки",
    "снятие наличных в кассу",
    "перевод на собственный",
)

_REFUND_MARKERS = (
    "возврат",
    "refund",
    "сторнирован",
    "отмена оплаты",
)

_P2P_MARKERS = (
    "мобильный перевод",
    "p2p",
    "перевод от физлица",
    "перевод от частного лица",
    "перевод по номеру телефона",
    "kaspi перевод",
    "kaspi gold",
    "мгновенный перевод",
    "перевод на карту",
)

_BANK_FEE_MARKERS = (
    "комиссия банка",
    "комиссия за",
    "комиссия рко",
    "ркo",
    "обслуживание счета",
    "обслуживание счёта",
    "ведение счета",
    "ведение счёта",
    "sms-информирование",
    "смс-информирование",
    "тариф банка",
    "банковская комиссия",
)

_PAYROLL_TAX_MARKERS = (
    "заработная плата",
    "зарплата",
    "аванс по зп",
    "выплата зп",
    "опв",
    "опвр",
    "соцотчисления",
    "социальные отчисления",
    "осмс",
    "восмс",
    "социальный налог",
    "ипн",
    "кпн",
    "налог на добавленную стоимость",
    "уплата ндс",
    "уплата налога",
    "налоговый платеж",
    "налоговый платёж",
    "в бюджет",
    "угд",
    "комитет государственных доходов",
    "правительство для граждан",
)

_PERSONAL_EXPENSE_MARKERS = (
    "личные нужды",
    "личный перевод",
    "на личную карту",
    "личные расходы",
    "супермаркет",
    "продукты питания",
    "кафе",
    "ресторан",
    "доставка еды",
    "такси",
    "аптека",
    "одежда",
    "кино",
    "развлечения",
)

_OUR_MARKERS = (
    "в т.ч. ндс",
    "в т ч ндс",
    "в том числе ндс",
    "с ндс",
    "ндс 16%",
    "ндс 12%",
    "эсф",
    "режим оур",
    "на оур",
    "плательщик ндс",
)

_SNR_MARKERS = (
    "режим снр",
    "на снр",
    "снр упрощ",
    "упрощенная декларация",
    "упрощённая декларация",
    "упрощенка",
    "упрощёнка",
    "патент",
    "розничный налог",
)

_B2B_HINT_MARKERS = (
    "тоо ",
    "\"тоо",
    "ао ",
    "ип ",
    "кх ",
    "жшс",
    "llp",
    "по счету",
    "по счёту",
    "договор",
    "накладн",
    "акт ",
    "товар",
    "услуг",
    "работ",
    "аренда",
    "поставка",
    "оплата за",
    "счет на оплату",
    "счёт на оплату",
)


def _norm(text: str | None) -> str:
    """Нормализует текст к нижнему регистру для детерминированного сопоставления."""
    return re.sub(r"\s+", " ", (text or "").strip().lower()).replace("ё", "е")


def _category_from_regime(regime: str) -> str:
    """Связывает режим контрагента с категорией B2B-расхода."""
    if regime == REGIME_OUR:
        return CATEGORY_B2B_EXPENSE_OUR
    if regime == REGIME_SNR:
        return CATEGORY_B2B_EXPENSE_SNR
    return CATEGORY_B2B_EXPENSE_UNKNOWN


# Согласованный режим контрагента для каждой категории при ручном переопределении тега
_CATEGORY_DEFAULT_REGIME: dict[str, str] = {
    CATEGORY_BUSINESS_INCOME: REGIME_UNKNOWN,
    CATEGORY_MOBILE_P2P_INCOME: REGIME_PERSON,
    CATEGORY_REFUND_INCOME: REGIME_UNKNOWN,
    CATEGORY_OWN_TRANSFER: REGIME_SELF,
    CATEGORY_B2B_EXPENSE_OUR: REGIME_OUR,
    CATEGORY_B2B_EXPENSE_SNR: REGIME_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN: REGIME_UNKNOWN,
    CATEGORY_PAYROLL_TAX_EXPENSE: REGIME_STATE,
    CATEGORY_PERSONAL_EXPENSE: REGIME_PERSON,
    CATEGORY_REFUND_EXPENSE: REGIME_PERSON,
    CATEGORY_BANK_FEE: REGIME_OUR,
    CATEGORY_OTHER_EXPENSE: REGIME_UNKNOWN,
}


def _auto_classify_transaction(
    tx: Transaction,
    holder_bin: str | None,
    holder_name_norm: str,
) -> tuple[str, str, str]:
    """Определяет (category, counterparty_regime, reason) для одной операции."""
    purpose_n = _norm(tx.purpose)
    cp_n = _norm(tx.counterparty_name)
    raw_cat_n = _norm(tx.raw_category)
    combined = f"{raw_cat_n} {cp_n} {purpose_n}".strip()

    # 1. Переводы между своими счетами и собственные пополнения
    if holder_bin and tx.counterparty_bin_iin and tx.counterparty_bin_iin == holder_bin:
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, "Совпадает БИН/ИИН владельца счёта"
    if holder_name_norm and cp_n and cp_n == holder_name_norm:
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, "Совпадает наименование владельца счёта"
    if any(m in combined for m in _OWN_TRANSFER_MARKERS):
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, "Признак перевода между своими счетами"

    # 2. Возвраты средств
    if any(m in combined for m in _REFUND_MARKERS) and "налог" not in combined:
        if tx.direction == "income":
            return CATEGORY_REFUND_INCOME, REGIME_UNKNOWN, "Возврат средств от поставщика"
        return CATEGORY_REFUND_EXPENSE, REGIME_PERSON, "Возврат оплаты покупателю"

    # 3. Входящие операции
    if tx.direction == "income":
        if any(m in combined for m in _P2P_MARKERS) and "kaspi pay" not in combined:
            return CATEGORY_MOBILE_P2P_INCOME, REGIME_PERSON, "Входящий P2P / мобильный перевод от физлица"
        return CATEGORY_BUSINESS_INCOME, REGIME_UNKNOWN, "Выручка от реализации / бизнес-поступление"

    # 4. Расходы: банковские комиссии
    if any(m in combined for m in _BANK_FEE_MARKERS):
        return CATEGORY_BANK_FEE, REGIME_OUR, "Банковская комиссия / РКО"

    # 5. Расходы: зарплата, налоги и обязательные соцплатежи
    if any(m in combined for m in _PAYROLL_TAX_MARKERS):
        return CATEGORY_PAYROLL_TAX_EXPENSE, REGIME_STATE, "Зарплата, налоги или соцплатежи"

    # 6. Личные траты и смешение счетов
    if any(m in combined for m in _PERSONAL_EXPENSE_MARKERS):
        return CATEGORY_PERSONAL_EXPENSE, REGIME_PERSON, "Признаки личных расходов на бизнес-счёте"

    # 7. B2B-расходы и оценка режима поставщика (ст. 286 НК РК)
    has_ip_prefix = bool(re.search(r"(?:^|\s|\"|«)ип(?:\s|$|\"|»)", cp_n))
    is_b2b = bool(tx.counterparty_bin_iin) or any(m in combined for m in _B2B_HINT_MARKERS) or has_ip_prefix

    if is_b2b:
        if any(m in combined for m in _OUR_MARKERS):
            return CATEGORY_B2B_EXPENSE_OUR, REGIME_OUR, "B2B-расход с упоминанием НДС / ОУР"
        if any(m in combined for m in _SNR_MARKERS) or (has_ip_prefix and "без ндс" in combined):
            return CATEGORY_B2B_EXPENSE_SNR, REGIME_SNR, "B2B-расход у поставщика с признаками СНР (ст. 286 НК РК)"
        return (
            CATEGORY_B2B_EXPENSE_UNKNOWN,
            REGIME_UNKNOWN,
            "B2B-расход без подтверждённого режима контрагента (требует проверки по ст. 286 НК РК)",
        )

    return CATEGORY_OTHER_EXPENSE, REGIME_UNKNOWN, "Прочие операционные расходы"


def classify_transactions(
    transactions: list[Transaction],
    account_holder_bin: str | None = None,
    account_holder_name: str | None = None,
    tag_overrides: dict[str, str] | None = None,
    regime_overrides: dict[str, str] | None = None,
) -> list[Transaction]:
    """Классифицирует список операций и применяет ручные переопределения тегов и режимов."""
    tag_map = dict(tag_overrides or {})
    regime_map = dict(regime_overrides or {})

    for tx_id, category in tag_map.items():
        if category not in VALID_CATEGORIES:
            raise ValueError(f"Недопустимая категория '{category}' для операции {tx_id}.")

    for key, regime in regime_map.items():
        if regime not in VALID_COUNTERPARTY_REGIMES:
            raise ValueError(f"Недопустимый режим контрагента '{regime}' для ключа '{key}'.")

    holder_name_norm = _norm(account_holder_name)
    classified: list[Transaction] = []

    for tx in transactions:
        category, regime, reason = _auto_classify_transaction(tx, account_holder_bin, holder_name_norm)
        is_manual = False

        # Сначала применяем переопределение режима контрагента (по id транзакции или БИН/ИИН)
        override_regime = regime_map.get(tx.id)
        if override_regime is None and tx.counterparty_bin_iin:
            override_regime = regime_map.get(tx.counterparty_bin_iin)

        if override_regime is not None:
            regime = override_regime
            if tx.direction == "expense" and category in {
                CATEGORY_B2B_EXPENSE_OUR,
                CATEGORY_B2B_EXPENSE_SNR,
                CATEGORY_B2B_EXPENSE_UNKNOWN,
                CATEGORY_OTHER_EXPENSE,
            }:
                category = _category_from_regime(override_regime)
            is_manual = True
            reason = f"Режим контрагента уточнён вручную: {override_regime}"

        # Затем применяем прямое переопределение тега операции (приоритетно)
        if tx.id in tag_map:
            category = tag_map[tx.id]
            is_manual = True
            reason = f"Категория изменена вручную: {category}"
            regime = _CATEGORY_DEFAULT_REGIME[category]

        classified.append(
            replace(
                tx,
                category=category,
                counterparty_regime=regime,  # type: ignore[arg-type]
                is_manual_override=is_manual,
                reason=reason,
            )
        )

    return classified
