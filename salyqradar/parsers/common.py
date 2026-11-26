"""Общие утилиты разбора строк, сумм, дат и маппинга колонок банковских выписок РК."""

from __future__ import annotations

import re
from datetime import date, datetime, timedelta
from decimal import Decimal, InvalidOperation
from typing import Any

from salyqradar.models import ParseResult, Transaction

# Шаблоны для извлечения БИН/ИИН (12 цифр) и IBAN (KZ + 18 алфавитно-цифровых символов)
_IBAN_RE = re.compile(r"\bKZ[A-Z0-9]{18}\b", re.IGNORECASE)
_EXPLICIT_BIN_IIN_RE = re.compile(
    r"(?:БИН|ИИН|БСН|ЖСН|BIN|IIN)\s*[:№#\-]?\s*(\d{12})(?!\d)",
    re.IGNORECASE,
)
_ANY_12_DIGITS_RE = re.compile(r"(?<!\d)(\d{12})(?!\d)")

# Итоговые и служебные строки выписок, которые не являются транзакциями
_SUMMARY_ROW_MARKERS = (
    "итого",
    "всего",
    "входящий остаток",
    "исходящий остаток",
    "остаток на начало",
    "остаток на конец",
    "оборот за период",
    "барлығы",
    "жиыны",
    "бастапқы қалдық",
    "соңғы қалдық",
    "кіріс қалдық",
    "шығыс қалдық",
    "кезеңдегі айналым",
    "total",
    "opening balance",
    "closing balance",
)


def decode_bytes(data: bytes) -> tuple[str, str, list[str]]:
    """Декодирует байты файла с автоопределением UTF-8 / UTF-8-SIG / CP1251 / UTF-16."""
    warnings: list[str] = []
    if data.startswith(b"\xef\xbb\xbf"):
        return data.decode("utf-8-sig"), "utf-8-sig", warnings
    if data.startswith((b"\xff\xfe", b"\xfe\xff")):
        return data.decode("utf-16"), "utf-16", warnings

    for encoding in ("utf-8", "cp1251"):
        try:
            return data.decode(encoding), encoding, warnings
        except UnicodeDecodeError:
            continue

    warnings.append("Не удалось точно определить кодировку файла; применена cp1251 с заменой символов.")
    return data.decode("cp1251", errors="replace"), "cp1251", warnings


def normalize_header(text: str) -> str:
    """Нормализует имя столбца к нижнему регистру с единичными пробелами."""
    cleaned = re.sub(r"[\s\xa0\u202f]+", " ", text or "").strip().lower()
    cleaned = cleaned.replace("ё", "е")
    return cleaned


def parse_amount(raw: Any) -> Decimal | None:
    """Преобразует строковое или числовое представление суммы в Decimal."""
    if raw is None:
        return None
    if isinstance(raw, Decimal):
        return raw
    if isinstance(raw, bool):
        return None
    if isinstance(raw, (int, float)):
        try:
            return Decimal(str(raw))
        except InvalidOperation:
            return None

    text = str(raw).strip()
    if not text or text in {"-", "—", "–"}:
        return None

    negative = False
    if text.startswith("(") and text.endswith(")"):
        negative = True
        text = text[1:-1].strip()

    # Удаляем символы валюты и пробелы-разделители тысяч
    text = re.sub(r"(?:KZT|тг\.?|тенге|теңге|₸)", "", text, flags=re.IGNORECASE)
    text = text.replace("\xa0", "").replace("\u202f", "").replace(" ", "").replace("'", "")
    text = text.replace("−", "-").replace("—", "-")

    if text.startswith("-"):
        negative = True
        text = text[1:]
    elif text.startswith("+"):
        text = text[1:]

    if not text:
        return None

    # Определяем десятичный разделитель при наличии точек и/или запятых
    if "," in text and "." in text:
        last_comma = text.rfind(",")
        last_dot = text.rfind(".")
        if last_comma > last_dot:
            text = text.replace(".", "").replace(",", ".")
        else:
            text = text.replace(",", "")
    elif "," in text:
        comma_count = text.count(",")
        if comma_count > 1:
            text = text.replace(",", "")
        else:
            left, right = text.split(",", 1)
            if len(right) == 3 and left.isdigit() and 1 <= len(left) <= 3:
                # Формат тысяч вроде 1,500
                text = left + right
            else:
                text = f"{left}.{right}"
    elif text.count(".") > 1:
        parts = text.split(".")
        if len(parts[-1]) <= 2:
            text = "".join(parts[:-1]) + "." + parts[-1]
        else:
            text = "".join(parts)

    try:
        value = Decimal(text)
    except InvalidOperation:
        return None

    return -value if negative and value > 0 else value


def excel_serial_to_date(serial: float) -> date | None:
    """Конвертирует серийную дату Excel (система 1900 года) в объект date."""
    if serial < 1 or serial > 2958465:
        return None
    days = int(serial)
    # Стандартная поправка Excel на фиктивный високосный 1900 год
    return date(1899, 12, 30) + timedelta(days=days)


def parse_date(raw: Any) -> date | None:
    """Разбирает дату из строки или числа Excel в объект datetime.date."""
    if raw is None:
        return None
    if isinstance(raw, datetime):
        return raw.date()
    if isinstance(raw, date):
        return raw
    if isinstance(raw, (int, float)) and not isinstance(raw, bool):
        return excel_serial_to_date(float(raw))

    text = str(raw).strip()
    if not text:
        return None

    # Если передано строковое число Excel (например, "46100" или "46100.5")
    if re.fullmatch(r"\d{5}(?:\.\d+)?", text):
        serial = float(text)
        if 30000 <= serial <= 70000:
            return excel_serial_to_date(serial)

    # Убираем временную часть после пробела или 'T'
    date_part = text.split("T", 1)[0].split(" ", 1)[0].strip()

    for fmt in ("%d.%m.%Y", "%Y-%m-%d", "%d/%m/%Y", "%d.%m.%y", "%Y.%m.%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(date_part, fmt).date()
        except ValueError:
            continue
    return None


def extract_bin_iin(text: str | None) -> str | None:
    """Извлекает 12-значный БИН/ИИН из текста, не путая его с IBAN."""
    if not text:
        return None
    explicit = _EXPLICIT_BIN_IIN_RE.search(text)
    if explicit:
        return explicit.group(1)

    without_iban = _IBAN_RE.sub(" ", text)
    match = _ANY_12_DIGITS_RE.search(without_iban)
    if match:
        return match.group(1)
    return None


def _match_column_role(header: str) -> str | None:
    """Сопоставляет заголовок колонки с унифицированной ролью."""
    if not header:
        return None

    # Важно проверять более специфичные шаблоны раньше общих
    if any(
        k in header
        for k in (
            "бин/иин",
            "иин/бин",
            "бсн/жсн",
            "жсн/бсн",
            "бин контрагента",
            "иин контрагента",
            "контрагент бсн",
            "контрагент жсн",
            "бсн контрагент",
            "жсн контрагент",
        )
    ) or header in {
        "бин",
        "иин",
        "бсн",
        "жсн",
        "bin",
        "iin",
        "bin/iin",
        "бсн/жсн",
        "жсн/бсн",
    }:
        return "bin_iin"
    if any(
        k in header
        for k in (
            "дата операции",
            "дата проводки",
            "дата и время",
            "операция күні",
            "өткізу күні",
            "күні мен уақыты",
            "operation date",
        )
    ) or header in {
        "дата",
        "күні",
        "күн",
        "date",
    }:
        return "date"
    if any(k in header for k in ("приход", "кредит", "поступлен", "зачислен", "кіріс", "түсім", "есепке алу", "credit", "income")):
        return "income"
    if any(k in header for k in ("расход", "дебет", "списан", "шығыс", "есептен шығару", "debit", "expense")):
        return "expense"
    if (
        any(k in header for k in ("тип операции", "вид операции", "операция түрі", "төлем түрі", "категория", "санат", "operation", "type"))
        or header == "операция"
    ):
        return "operation_type"
    if any(k in header for k in ("назначение", "описание", "комментарий", "төлем мақсаты", "мақсаты", "сипаттама", "түсініктеме", "purpose", "description")):
        return "purpose"
    if any(
        k in header
        for k in ("номер документа", "№ документа", "№ док", "документ", "құжат нөмірі", "құжат №", "құжат", "document", "референс")
    ):
        return "document_number"
    if header in {"валюта", "currency", "вал.", "вал"}:
        return "currency"
    if any(k in header for k in ("отправитель", "плательщик", "жіберуші", "төлеуші", "sender", "payer")):
        return "sender"
    if any(k in header for k in ("получатель", "бенефициар", "алушы", "receiver", "beneficiary")):
        return "receiver"
    if any(k in header for k in ("контрагент", "корреспондент", "наименование", "атауы", "детали", "мәліметтер", "counterparty")):
        return "counterparty"
    if any(k in header for k in ("сумма", "сомасы", "сома", "amount", "sum")):
        return "amount"
    return None


def _find_header_row(rows: list[list[str]]) -> tuple[int, dict[str, int]]:
    """Находит индекс строки заголовка таблицы и карту ролей колонок."""
    best_idx = -1
    best_map: dict[str, int] = {}
    best_score = 0

    for idx, row in enumerate(rows[:40]):
        role_map: dict[str, int] = {}
        for col_idx, cell in enumerate(row):
            role = _match_column_role(normalize_header(cell))
            if role and role not in role_map:
                role_map[role] = col_idx

        has_date = "date" in role_map
        has_money = "income" in role_map or "expense" in role_map or "amount" in role_map
        score = len(role_map) + (2 if has_date else 0) + (2 if has_money else 0)
        if has_date and has_money and score > best_score:
            best_score = score
            best_idx = idx
            best_map = role_map

    return best_idx, best_map


def _detect_bank_and_meta(
    preamble_rows: list[list[str]],
    raw_headers: list[str],
) -> tuple[str, str | None, str | None, str | None]:
    """Определяет банк и метаданные владельца счёта по шапке выписки."""
    preamble_text = "\n".join(" ".join(c for c in r if c) for r in preamble_rows)
    headers_text = " ".join(raw_headers)
    combined = f"{preamble_text}\n{headers_text}".lower()

    detected_bank = "generic"
    if "kaspi" in combined or "каспи" in combined:
        detected_bank = "kaspi"
    elif "halyk" in combined or "халык" in combined or "халық" in combined or "народный банк" in combined:
        detected_bank = "halyk"

    account_holder: str | None = None
    account_holder_bin: str | None = None
    account_number: str | None = None

    for row in preamble_rows:
        non_empty_cells = [c.strip() for c in row if c and c.strip()]
        if not non_empty_cells:
            continue
        row_text = " ".join(non_empty_cells)
        low = row_text.lower()

        if account_holder is None:
            for idx, cell_val in enumerate(non_empty_cells):
                cell_low = cell_val.lower()
                if any(
                    k in cell_low
                    for k in ("клиент:", "клиент атауы:", "наименование:", "атауы:", "компания:", "ұйым:")
                ):
                    candidate = cell_val.split(":", 1)[1].strip() if ":" in cell_val else ""
                    if not candidate and idx + 1 < len(non_empty_cells):
                        candidate = non_empty_cells[idx + 1]
                    if candidate and not candidate.lower().startswith("kz"):
                        account_holder = candidate
                        break
                elif cell_low.startswith(("ип ", "тоо ", "жшс ", "жк ", "шқ ")):
                    account_holder = cell_val
                    break

        if account_holder_bin is None:
            found_bin = extract_bin_iin(row_text)
            if found_bin:
                account_holder_bin = found_bin

        if account_number is None:
            iban_match = _IBAN_RE.search(row_text)
            if iban_match:
                account_number = iban_match.group(0).upper()

    return detected_bank, account_holder, account_holder_bin, account_number


def map_table_rows(
    rows: list[list[str]],
    source_format: str,
    initial_warnings: list[str] | None = None,
) -> ParseResult:
    """Преобразует матрицу строк таблицы (CSV или XLSX) в унифицированный ParseResult."""
    warnings = list(initial_warnings or [])
    if not rows:
        warnings.append("Файл не содержит строк для разбора.")
        return ParseResult(transactions=[], source_format=source_format, warnings=warnings)

    header_idx, col_map = _find_header_row(rows)
    if header_idx < 0:
        raise ValueError(
            "Не удалось определить строку заголовков выписки (ожидаются столбцы даты и суммы/прихода/расхода)."
        )

    preamble = rows[:header_idx]
    header_row = rows[header_idx]
    detected_bank, holder, holder_bin, account_number = _detect_bank_and_meta(preamble, header_row)

    transactions: list[Transaction] = []
    skipped_rows = 0

    for raw_row in rows[header_idx + 1 :]:
        if not any(cell.strip() for cell in raw_row):
            continue

        row_joined_low = " ".join(cell.strip().lower() for cell in raw_row if cell.strip())
        if any(marker in row_joined_low for marker in _SUMMARY_ROW_MARKERS):
            continue

        def cell(role: str) -> str:
            idx = col_map.get(role)
            if idx is None or idx >= len(raw_row):
                return ""
            return raw_row[idx].strip()

        tx_date = parse_date(cell("date"))
        if tx_date is None:
            skipped_rows += 1
            continue

        raw_cat = cell("operation_type") or None
        income_val = parse_amount(cell("income")) if "income" in col_map else None
        expense_val = parse_amount(cell("expense")) if "expense" in col_map else None
        single_amount = parse_amount(cell("amount")) if "amount" in col_map else None

        direction: str | None = None
        amount: Decimal | None = None

        if income_val is not None and income_val > 0 and (expense_val is None or expense_val == 0):
            direction = "income"
            amount = abs(income_val)
        elif expense_val is not None and expense_val != 0 and (income_val is None or income_val == 0):
            direction = "expense"
            amount = abs(expense_val)
        elif single_amount is not None and single_amount != 0:
            op_low = (raw_cat or "").lower()
            if single_amount < 0:
                direction = "expense"
            elif any(k in op_low for k in ("приход", "поступлен", "зачислен", "продажа", "оплата от", "кіріс", "түсім", "сату", "есепке алу", "төлем түсімі", "credit")):
                direction = "income"
            elif any(k in op_low for k in ("расход", "списание", "покупка", "платеж", "платёж", "комиссия", "шығыс", "есептен шығару", "сатып алу", "төлеу", "төлем", "debit")):
                direction = "expense"
            else:
                direction = "income" if single_amount > 0 else "expense"
            amount = abs(single_amount)

        if direction is None or amount is None or amount <= 0:
            skipped_rows += 1
            continue

        # Выбираем контрагента: приоритетно общая колонка, иначе Отправитель/Получатель по направлению
        counterparty = cell("counterparty")
        if not counterparty:
            if direction == "income":
                counterparty = cell("sender") or cell("receiver")
            else:
                counterparty = cell("receiver") or cell("sender")

        purpose = cell("purpose")
        bin_iin = extract_bin_iin(cell("bin_iin")) or extract_bin_iin(counterparty) or extract_bin_iin(purpose)
        doc_num = cell("document_number") or None
        currency = (cell("currency") or "KZT").upper()
        if currency in {"₸", "ТГ", "ТЕНГЕ", "ТЕҢГЕ"}:
            currency = "KZT"
        if currency != "KZT":
            warnings.append(f"Операция от {tx_date.isoformat()} содержит валюту {currency} (расчёты ведутся в KZT).")

        tx_id = f"tx_{len(transactions) + 1:04d}"
        transactions.append(
            Transaction(
                id=tx_id,
                date=tx_date,
                amount=amount,
                direction=direction,  # type: ignore[arg-type]
                currency=currency,
                counterparty_name=counterparty,
                counterparty_bin_iin=bin_iin,
                purpose=purpose,
                document_number=doc_num,
                source_format=source_format,  # type: ignore[arg-type]
                raw_category=raw_cat,
                account_number=account_number,
            )
        )

    if skipped_rows:
        warnings.append(f"Пропущено неинформативных или некорректных строк: {skipped_rows}.")

    dates = [t.date for t in transactions]
    return ParseResult(
        transactions=transactions,
        source_format=source_format,  # type: ignore[arg-type]
        detected_bank=detected_bank,
        account_holder=holder,
        account_holder_bin=holder_bin,
        account_number=account_number,
        period_start=min(dates) if dates else None,
        period_end=max(dates) if dates else None,
        warnings=warnings,
    )
