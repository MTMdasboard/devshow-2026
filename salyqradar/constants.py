"""Нормативные константы НК РК 2026, Приказа МФ РК № 718 и календарные утилиты РК."""

from __future__ import annotations

from datetime import date, timedelta
from decimal import Decimal

# Базовые расчётные показатели РК на 2026 год
MRP_2026 = Decimal("4325")
MZP_2026 = Decimal("85000")
OPVR_RATE_2026 = Decimal("0.035")

# Поддерживаемые языки интерфейса и отчётов
DEFAULT_LANG = "ru"
SUPPORTED_LANGS: frozenset[str] = frozenset({"ru", "kk"})

# Параметры НДС по НК РК 2026
VAT_THRESHOLD_MRP = 10_000
VAT_THRESHOLD_KZT = Decimal("43250000")  # 10 000 * 4 325 ₸
VAT_RATE = Decimal("0.16")
VAT_FILING_WORKDAYS = 5

# Параметры СНР на основе упрощённой декларации (2026)
SNR_LIMIT_MRP = 600_000
SNR_LIMIT_KZT = Decimal("2595000000")  # 600 000 * 4 325 ₸
SNR_IP_ACCOUNTING_LIMIT_MRP = 135_000
SNR_IP_ACCOUNTING_LIMIT_KZT = Decimal("583875000")  # 135 000 * 4 325 ₸
SNR_DEFAULT_RATE = Decimal("0.04")
SNR_MIN_RATE = Decimal("0.02")
SNR_MAX_RATE = Decimal("0.06")

# Ставки КПН / ИПН на общеустановленном режиме (ОУР)
CIT_RATE_TOO = Decimal("0.20")
IIT_BASE_RATE_IP = Decimal("0.10")
IIT_HIGH_RATE_IP = Decimal("0.15")
IIT_PROGRESSIVE_THRESHOLD_MRP = 230_000
IIT_PROGRESSIVE_THRESHOLD_KZT = Decimal("994750000")  # 230 000 * 4 325 ₸

# Критерии контроля мобильных переводов (Приказ МФ РК № 718 от 23.10.2026)
MOBILE_TRANSFER_SENDERS_LIMIT = 100
MOBILE_TRANSFER_CONSECUTIVE_MONTHS = 3
MOBILE_TRANSFER_AMOUNT_MRP = 360
MOBILE_TRANSFER_AMOUNT_KZT = Decimal("1557000")  # 360 * 4 325 ₸
MOBILE_TRANSFER_EARLY_WARNING_RATIO = Decimal("0.70")
MOBILE_TRANSFER_EARLY_SENDERS = 70
MOBILE_TRANSFER_EARLY_AMOUNT_KZT = Decimal("1089900")  # 70% от 1 557 000 ₸

# Допустимые категории классификации операций
CATEGORY_BUSINESS_INCOME = "business_income"
CATEGORY_MOBILE_P2P_INCOME = "mobile_p2p_income"
CATEGORY_REFUND_INCOME = "refund_income"
CATEGORY_OWN_TRANSFER = "own_transfer"
CATEGORY_B2B_EXPENSE_OUR = "b2b_expense_our"
CATEGORY_B2B_EXPENSE_SNR = "b2b_expense_snr"
CATEGORY_B2B_EXPENSE_UNKNOWN = "b2b_expense_unknown"
CATEGORY_PAYROLL_TAX_EXPENSE = "payroll_tax_expense"
CATEGORY_PERSONAL_EXPENSE = "personal_expense"
CATEGORY_REFUND_EXPENSE = "refund_expense"
CATEGORY_BANK_FEE = "bank_fee"
CATEGORY_OTHER_EXPENSE = "other_expense"

VALID_CATEGORIES: frozenset[str] = frozenset(
    {
        CATEGORY_BUSINESS_INCOME,
        CATEGORY_MOBILE_P2P_INCOME,
        CATEGORY_REFUND_INCOME,
        CATEGORY_OWN_TRANSFER,
        CATEGORY_B2B_EXPENSE_OUR,
        CATEGORY_B2B_EXPENSE_SNR,
        CATEGORY_B2B_EXPENSE_UNKNOWN,
        CATEGORY_PAYROLL_TAX_EXPENSE,
        CATEGORY_PERSONAL_EXPENSE,
        CATEGORY_REFUND_EXPENSE,
        CATEGORY_BANK_FEE,
        CATEGORY_OTHER_EXPENSE,
    }
)

# Допустимые режимы налогообложения контрагента
REGIME_OUR = "our"
REGIME_SNR = "snr"
REGIME_PERSON = "person"
REGIME_SELF = "self"
REGIME_STATE = "state"
REGIME_UNKNOWN = "unknown"

VALID_COUNTERPARTY_REGIMES: frozenset[str] = frozenset(
    {
        REGIME_OUR,
        REGIME_SNR,
        REGIME_PERSON,
        REGIME_SELF,
        REGIME_STATE,
        REGIME_UNKNOWN,
    }
)

# Государственные и национальные праздники РК (с учётом базовых переносов 2026–2027)
# Используется для расчёта 5 рабочих дней по НДС и переносов сроков налогового календаря.
KZ_HOLIDAYS_2026_2027: frozenset[date] = frozenset(
    {
        # 2026 год
        date(2026, 1, 1),   # Новый год
        date(2026, 1, 2),   # Новый год
        date(2026, 1, 7),   # Православное Рождество
        date(2026, 3, 8),   # Международный женский день (воскресенье)
        date(2026, 3, 9),   # Перенос с 8 марта
        date(2026, 3, 21),  # Наурыз мейрамы
        date(2026, 3, 22),  # Наурыз мейрамы
        date(2026, 3, 23),  # Наурыз мейрамы
        date(2026, 3, 24),  # Перенос за 21 марта (суббота)
        date(2026, 3, 25),  # Перенос за 22 марта (воскресенье)
        date(2026, 5, 1),   # Праздник единства народа Казахстана
        date(2026, 5, 7),   # День защитника Отечества
        date(2026, 5, 9),   # День Победы (суббота)
        date(2026, 5, 11),  # Перенос с 9 мая
        date(2026, 5, 27),  # Курбан-айт (первый день)
        date(2026, 7, 6),   # День Столицы
        date(2026, 8, 30),  # День Конституции (воскресенье)
        date(2026, 8, 31),  # Перенос с 30 августа
        date(2026, 10, 25), # День Республики (воскресенье)
        date(2026, 10, 26), # Перенос с 25 октября
        date(2026, 12, 16), # День Независимости
        # Начало 2027 года (для граничных расчётов в конце 2026 — начале 2027)
        date(2027, 1, 1),
        date(2027, 1, 2),
        date(2027, 1, 7),
        date(2027, 3, 8),
        date(2027, 3, 21),
        date(2027, 3, 22),
        date(2027, 3, 23),
    }
)


def is_workday_kz(target_date: date) -> bool:
    """Возвращает True, если дата является рабочим днём в РК (пн–пт, не праздник)."""
    return target_date.weekday() < 5 and target_date not in KZ_HOLIDAYS_2026_2027


def add_workdays_kz(start_date: date, workdays: int) -> date:
    """Прибавляет заданное количество рабочих дней РК к стартовой дате."""
    if workdays < 0:
        raise ValueError("Количество рабочих дней не может быть отрицательным.")
    current = start_date
    added = 0
    while added < workdays:
        current += timedelta(days=1)
        if is_workday_kz(current):
            added += 1
    return current


def adjust_to_next_workday_kz(target_date: date) -> date:
    """Переносит дату срока на ближайший следующий рабочий день, если она выпала на выходной/праздник."""
    current = target_date
    while not is_workday_kz(current):
        current += timedelta(days=1)
    return current
