"""Парсер банковских выписок в текстовом формате 1CClientBankExchange (.txt)."""

from __future__ import annotations

from collections import Counter

from salyqradar.models import ParseResult, Transaction
from salyqradar.parsers.common import decode_bytes, extract_bin_iin, parse_amount, parse_date


def _infer_own_accounts(docs: list[dict[str, str]], header_accounts: set[str]) -> set[str]:
    """Возвращает множество собственных счетов организации по шапке и статистике документов."""
    if header_accounts:
        return header_accounts

    counter: Counter[str] = Counter()
    for doc in docs:
        for key in ("ПлательщикСчет", "ПолучательСчет"):
            acc = doc.get(key, "").strip()
            if acc:
                counter[acc] += 1
    if not counter:
        return set()
    most_common_acc, _ = counter.most_common(1)[0]
    return {most_common_acc}


def parse_clientbank(data: bytes) -> ParseResult:
    """Разбирает выписку формата 1CClientBankExchange (.txt) в ParseResult."""
    text, _, warnings = decode_bytes(data)
    lines = [line.rstrip("\r\n") for line in text.splitlines()]

    if not any(line.strip().startswith("1CClientBankExchange") for line in lines[:5]):
        warnings.append("Отсутствует заголовок 1CClientBankExchange; применена эвристика секций документов.")

    header_accounts: set[str] = set()
    docs: list[dict[str, str]] = []
    current_doc: dict[str, str] | None = None
    in_header = True

    for raw_line in lines:
        line = raw_line.strip()
        if not line:
            continue

        if line.startswith("СекцияДокумент="):
            in_header = False
            current_doc = {"ТипДокумента": line.split("=", 1)[1].strip()}
            continue

        if line == "КонецДокумента":
            if current_doc is not None:
                docs.append(current_doc)
                current_doc = None
            continue

        if line == "КонецФайла":
            break

        if "=" not in line:
            continue

        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()

        if in_header:
            if key == "РасчСчет" and value:
                header_accounts.add(value)
        elif current_doc is not None:
            current_doc[key] = value

    own_accounts = _infer_own_accounts(docs, header_accounts)
    primary_account = next(iter(sorted(own_accounts)), None)

    account_holder: str | None = None
    account_holder_bin: str | None = None
    transactions: list[Transaction] = []
    skipped = 0

    for doc in docs:
        payer_acc = doc.get("ПлательщикСчет", "").strip()
        receiver_acc = doc.get("ПолучательСчет", "").strip()
        payer_name = doc.get("Плательщик1") or doc.get("Плательщик", "")
        receiver_name = doc.get("Получатель1") or doc.get("Получатель", "")
        payer_bin = extract_bin_iin(doc.get("ПлательщикИНН", "") or payer_name)
        receiver_bin = extract_bin_iin(doc.get("ПолучательИНН", "") or receiver_name)

        date_in = parse_date(doc.get("ДатаПоступило"))
        date_out = parse_date(doc.get("ДатаСписано"))
        doc_date = parse_date(doc.get("Дата"))

        direction: str | None = None
        if receiver_acc in own_accounts and payer_acc not in own_accounts:
            direction = "income"
            account_holder = account_holder or receiver_name or None
            account_holder_bin = account_holder_bin or receiver_bin
        elif payer_acc in own_accounts and receiver_acc not in own_accounts:
            direction = "expense"
            account_holder = account_holder or payer_name or None
            account_holder_bin = account_holder_bin or payer_bin
        elif date_in is not None and date_out is None:
            direction = "income"
        elif date_out is not None and date_in is None:
            direction = "expense"
        elif payer_acc in own_accounts and receiver_acc in own_accounts:
            # Внутренний перевод между своими счетами в рамках одной выписки
            direction = "expense" if date_out is not None else "income"
            account_holder = account_holder or payer_name or receiver_name or None
            account_holder_bin = account_holder_bin or payer_bin or receiver_bin

        tx_date = (date_in if direction == "income" else date_out) or doc_date or date_in or date_out
        amount = parse_amount(doc.get("Сумма"))
        if direction is None or tx_date is None or amount is None or amount <= 0:
            skipped += 1
            continue

        if direction == "income":
            counterparty_name = payer_name
            counterparty_bin = payer_bin
        else:
            counterparty_name = receiver_name
            counterparty_bin = receiver_bin

        purpose = doc.get("НазначениеПлатежа", "")
        doc_num = doc.get("Номер") or None
        raw_cat = doc.get("ТипДокумента") or None

        transactions.append(
            Transaction(
                id=f"tx_{len(transactions) + 1:04d}",
                date=tx_date,
                amount=abs(amount),
                direction=direction,  # type: ignore[arg-type]
                currency="KZT",
                counterparty_name=counterparty_name,
                counterparty_bin_iin=counterparty_bin,
                purpose=purpose,
                document_number=doc_num,
                source_format="1c_txt",
                raw_category=raw_cat,
                account_number=primary_account,
            )
        )

    if skipped:
        warnings.append(f"Пропущено документов без даты, суммы или направления: {skipped}.")

    dates = [t.date for t in transactions]
    return ParseResult(
        transactions=transactions,
        source_format="1c_txt",
        detected_bank="1c",
        account_holder=account_holder,
        account_holder_bin=account_holder_bin,
        account_number=primary_account,
        period_start=min(dates) if dates else None,
        period_end=max(dates) if dates else None,
        warnings=warnings,
    )
