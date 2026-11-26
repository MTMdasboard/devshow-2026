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
    DEFAULT_LANG,
    REGIME_OUR,
    REGIME_PERSON,
    REGIME_SELF,
    REGIME_SNR,
    REGIME_STATE,
    REGIME_UNKNOWN,
    VALID_CATEGORIES,
    VALID_COUNTERPARTY_REGIMES,
)
from salyqradar.i18n import normalize_lang, tr
from salyqradar.models import Transaction

_WORD_ALPHABET = r"a-zа-яёәғқңөұүһі0-9"


def _compile_word_markers(*markers: str) -> re.Pattern[str]:
    """Компилирует регулярное выражение для поиска коротких маркеров по границам слов."""
    escaped = "|".join(re.escape(m) for m in markers)
    return re.compile(rf"(?<![{_WORD_ALPHABET}])(?:{escaped})(?![{_WORD_ALPHABET}])", re.IGNORECASE)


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
    "өз шоттары арасындағы аударым",
    "өз шоттары арасында",
    "меншікті қаражат",
    "жеке қаражат",
    "өз шотына",
    "өз шотын толықтыру",
    "қолма-қол түсімді енгізу",
    "кассаға қолма-қол алу",
)

_REFUND_MARKERS = (
    "возврат",
    "refund",
    "сторнирован",
    "отмена оплаты",
    "қайтару",
    "қайтарыл",
    "төлемді қайтару",
    "қаражатты қайтару",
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
    "мобильді аударым",
    "жеке тұлғадан аударым",
    "телефон нөмірі бойынша аударым",
    "жедел аударым",
    "картаға аударым",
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
    "банк комиссиясы",
    "банктік комиссия",
    "шотқа қызмет көрсету",
    "шотты жүргізу",
    "есеп айырысу-кассалық қызмет",
    "банк тарифі",
    "смс-хабарлау",
    "sms-хабарлау",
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
    "жалақы",
    "еңбекақы",
    "әлеуметтік салық",
    "әлеуметтік аударым",
    "міндетті зейнетақы жарна",
    "қосылған құн салығы",
    "ққс төлеу",
    "салық төлеу",
    "салықтық төлем",
    "бюджетке",
    "мемлекеттік кірістер",
    "азаматтарға арналған үкімет",
)
_PAYROLL_TAX_WORD_RE = _compile_word_markers("мзж", "жмзж", "әа", "мәмс", "жтс", "ктс", "мкд", "екқ")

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
    "жеке шығындар",
    "жеке қажеттіліктер",
    "жеке мұқтаждықтар",
    "жеке аударым",
    "жеке картаға",
    "азық-түлік",
    "дәріхана",
    "киім",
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
    "ққс-пен",
    "ққс қоса",
    "ққс есебімен",
    "ққс 16%",
    "ққс 12%",
    "ққс төлеуші",
    "жбр режимі",
)
_OUR_WORD_RE = _compile_word_markers("эшф", "жбр")
_KZ_VAT_WORD_RE = _compile_word_markers("ққс")
_NO_VAT_MARKERS = ("без ндс", "ққс-сыз", "ққс сыз", "ққс жоқ")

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
    "оңайлатылған декларация",
    "оңайлатылған",
    "аср режимі",
    "бөлшек салық",
)
_SNR_WORD_RE = _compile_word_markers("аср")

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
    "шот бойынша",
    "төлем шоты",
    "шарт",
    "жүкқұжат",
    "акті",
    "тауар",
    "қызмет",
    "жұмыс",
    "жалға алу",
    "жеткізу",
    "үшін төлем",
)
_B2B_ORG_WORD_RE = _compile_word_markers("жшс", "шқ", "ақ")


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
    lang: str = DEFAULT_LANG,
) -> tuple[str, str, str]:
    """Определяет (category, counterparty_regime, reason) для одной операции."""
    purpose_n = _norm(tx.purpose)
    cp_n = _norm(tx.counterparty_name)
    raw_cat_n = _norm(tx.raw_category)
    combined = f"{raw_cat_n} {cp_n} {purpose_n}".strip()

    # 1. Переводы между своими счетами и собственные пополнения
    if holder_bin and tx.counterparty_bin_iin and tx.counterparty_bin_iin == holder_bin:
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, tr("classifier.own_bin", lang)
    if holder_name_norm and cp_n and cp_n == holder_name_norm:
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, tr("classifier.own_name", lang)
    if any(m in combined for m in _OWN_TRANSFER_MARKERS):
        return CATEGORY_OWN_TRANSFER, REGIME_SELF, tr("classifier.own_marker", lang)

    # 2. Возвраты средств
    if any(m in combined for m in _REFUND_MARKERS) and "налог" not in combined and "салық" not in combined:
        if tx.direction == "income":
            return CATEGORY_REFUND_INCOME, REGIME_UNKNOWN, tr("classifier.refund_income", lang)
        return CATEGORY_REFUND_EXPENSE, REGIME_PERSON, tr("classifier.refund_expense", lang)

    # 3. Входящие операции
    if tx.direction == "income":
        if any(m in combined for m in _P2P_MARKERS) and "kaspi pay" not in combined:
            return CATEGORY_MOBILE_P2P_INCOME, REGIME_PERSON, tr("classifier.mobile_p2p", lang)
        return CATEGORY_BUSINESS_INCOME, REGIME_UNKNOWN, tr("classifier.business_income", lang)

    # 4. Расходы: банковские комиссии
    if any(m in combined for m in _BANK_FEE_MARKERS):
        return CATEGORY_BANK_FEE, REGIME_OUR, tr("classifier.bank_fee", lang)

    # 5. Расходы: зарплата, налоги и обязательные соцплатежи
    if any(m in combined for m in _PAYROLL_TAX_MARKERS) or _PAYROLL_TAX_WORD_RE.search(combined):
        return CATEGORY_PAYROLL_TAX_EXPENSE, REGIME_STATE, tr("classifier.payroll_tax", lang)

    # 6. Личные траты и смешение счетов
    if any(m in combined for m in _PERSONAL_EXPENSE_MARKERS):
        return CATEGORY_PERSONAL_EXPENSE, REGIME_PERSON, tr("classifier.personal_expense", lang)

    # 7. B2B-расходы и оценка режима поставщика (ст. 286 НК РК)
    has_ip_prefix = bool(re.search(r"(?:^|\s|\"|«)(?:ип|жк)(?:\s|$|\"|»)", cp_n))
    is_b2b = (
        bool(tx.counterparty_bin_iin)
        or any(m in combined for m in _B2B_HINT_MARKERS)
        or bool(_B2B_ORG_WORD_RE.search(cp_n))
        or has_ip_prefix
    )

    if is_b2b:
        has_no_vat = any(m in combined for m in _NO_VAT_MARKERS)
        has_our = (
            any(m in combined for m in _OUR_MARKERS)
            or bool(_OUR_WORD_RE.search(combined))
            or (bool(_KZ_VAT_WORD_RE.search(combined)) and not has_no_vat)
        )
        if has_our:
            return CATEGORY_B2B_EXPENSE_OUR, REGIME_OUR, tr("classifier.b2b_our", lang)
        has_snr = (
            any(m in combined for m in _SNR_MARKERS)
            or bool(_SNR_WORD_RE.search(combined))
            or (has_ip_prefix and has_no_vat)
        )
        if has_snr:
            return CATEGORY_B2B_EXPENSE_SNR, REGIME_SNR, tr("classifier.b2b_snr", lang)
        return CATEGORY_B2B_EXPENSE_UNKNOWN, REGIME_UNKNOWN, tr("classifier.b2b_unknown", lang)

    return CATEGORY_OTHER_EXPENSE, REGIME_UNKNOWN, tr("classifier.other_expense", lang)


def classify_transactions(
    transactions: list[Transaction],
    account_holder_bin: str | None = None,
    account_holder_name: str | None = None,
    tag_overrides: dict[str, str] | None = None,
    regime_overrides: dict[str, str] | None = None,
    lang: str = DEFAULT_LANG,
) -> list[Transaction]:
    """Классифицирует список операций и применяет ручные переопределения тегов и режимов."""
    resolved_lang = normalize_lang(lang)
    tag_map = dict(tag_overrides or {})
    regime_map = dict(regime_overrides or {})

    for tx_id, category in tag_map.items():
        if category not in VALID_CATEGORIES:
            raise ValueError(tr("classifier.invalid_category", resolved_lang, category=category, tx_id=tx_id))

    for key, regime in regime_map.items():
        if regime not in VALID_COUNTERPARTY_REGIMES:
            raise ValueError(tr("classifier.invalid_regime", resolved_lang, regime=regime, key=key))

    holder_name_norm = _norm(account_holder_name)
    classified: list[Transaction] = []

    for tx in transactions:
        category, regime, reason = _auto_classify_transaction(
            tx,
            account_holder_bin,
            holder_name_norm,
            lang=resolved_lang,
        )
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
            reason = tr("classifier.manual_regime", resolved_lang, regime=override_regime)

        # Затем применяем прямое переопределение тега операции (приоритетно)
        if tx.id in tag_map:
            category = tag_map[tx.id]
            is_manual = True
            reason = tr("classifier.manual_tag", resolved_lang, category=category)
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
