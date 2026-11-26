"""Модульные тесты парсеров банковских выписок (.csv, .xlsx, 1CClientBankExchange)."""

from __future__ import annotations

import io
import unittest
import zipfile
from datetime import date
from decimal import Decimal
from xml.sax.saxutils import escape

from salyqradar.parsers import detect_statement_format, parse_statement
from salyqradar.parsers.common import extract_bin_iin, parse_amount, parse_date


def _build_xlsx_bytes(rows: list[list[tuple[str, str]]]) -> bytes:
    """Собирает минимальный тестовый .xlsx в памяти. Каждый элемент — (тип: s|inline|num|date_num, значение)."""
    shared: list[str] = []
    ss_map: dict[str, int] = {}

    def ss(val: str) -> int:
        if val not in ss_map:
            ss_map[val] = len(shared)
            shared.append(val)
        return ss_map[val]

    def col_ref(c_idx: int, r_idx: int) -> str:
        name = ""
        n = c_idx + 1
        while n > 0:
            n, rem = divmod(n - 1, 26)
            name = chr(ord("A") + rem) + name
        return f"{name}{r_idx}"

    rows_xml: list[str] = []
    for r_i, row in enumerate(rows, start=1):
        cells_xml: list[str] = []
        for c_i, (kind, val) in enumerate(row):
            if kind == "empty":
                continue
            ref = col_ref(c_i, r_i)
            if kind == "s":
                cells_xml.append(f'<c r="{ref}" t="s"><v>{ss(val)}</v></c>')
            elif kind == "inline":
                cells_xml.append(f'<c r="{ref}" t="inlineStr"><is><t>{escape(val)}</t></is></c>')
            elif kind == "date_num":
                cells_xml.append(f'<c r="{ref}" s="1"><v>{val}</v></c>')
            else:
                cells_xml.append(f'<c r="{ref}"><v>{val}</v></c>')
        rows_xml.append(f'<row r="{r_i}">{"".join(cells_xml)}</row>')

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", compression=zipfile.ZIP_DEFLATED) as zf:
        zf.writestr(
            "[Content_Types].xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">'
            '<Default Extension="rels" ContentType="application/vnd.openxmlformats-openxmlformats-package.relationships+xml"/>'
            '<Default Extension="xml" ContentType="application/xml"/>'
            '<Override PartName="/xl/workbook.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet.main+xml"/>'
            '<Override PartName="/xl/worksheets/sheet1.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.worksheet+xml"/>'
            '<Override PartName="/xl/styles.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.styles+xml"/>'
            '<Override PartName="/xl/sharedStrings.xml" ContentType="application/vnd.openxmlformats-officedocument.spreadsheetml.sharedStrings+xml"/>'
            "</Types>",
        )
        zf.writestr(
            "_rels/.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="xl/workbook.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "xl/workbook.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<workbook xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main" '
            'xmlns:r="http://schemas.openxmlformats.org/officeDocument/2006/relationships">'
            '<sheets><sheet name="Sheet1" sheetId="1" r:id="rId1"/></sheets></workbook>',
        )
        zf.writestr(
            "xl/_rels/workbook.xml.rels",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">'
            '<Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/worksheet" Target="worksheets/sheet1.xml"/>'
            '<Relationship Id="rId2" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/styles" Target="styles.xml"/>'
            '<Relationship Id="rId3" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/sharedStrings" Target="sharedStrings.xml"/>'
            "</Relationships>",
        )
        zf.writestr(
            "xl/styles.xml",
            '<?xml version="1.0" encoding="UTF-8"?>'
            '<styleSheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">'
            '<cellXfs count="2"><xf numFmtId="0"/><xf numFmtId="14"/></cellXfs></styleSheet>',
        )
        ss_xml = "".join(f"<si><t>{escape(s)}</t></si>" for s in shared)
        zf.writestr(
            "xl/sharedStrings.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><sst xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main">{ss_xml}</sst>',
        )
        zf.writestr(
            "xl/worksheets/sheet1.xml",
            f'<?xml version="1.0" encoding="UTF-8"?><worksheet xmlns="http://schemas.openxmlformats.org/spreadsheetml/2006/main"><sheetData>{"".join(rows_xml)}</sheetData></worksheet>',
        )
    return buf.getvalue()


class ParsersTestCase(unittest.TestCase):
    """Тесты парсеров и вспомогательных функций."""

    def test_amount_and_date_and_bin_helpers(self) -> None:
        self.assertEqual(parse_amount("1 250 000,50 ₸"), Decimal("1250000.50"))
        self.assertEqual(parse_amount("-45\xa0000.00 KZT"), Decimal("-45000.00"))
        self.assertEqual(parse_amount("1,250"), Decimal("1250"))
        self.assertEqual(parse_date("14.10.2026 15:30:00"), date(2026, 10, 14))
        self.assertEqual(parse_date("2026-03-01"), date(2026, 3, 1))
        self.assertEqual(extract_bin_iin("ИИК KZ116017131000000111 БИН 210340000111"), "210340000111")
        self.assertIsNone(extract_bin_iin("ИИК KZ116017131000000111 без реквизитов"))

    def test_csv_cp1251_semicolon_with_kaspi_preamble(self) -> None:
        csv_text = "\n".join(
            [
                "Выписка Kaspi Business",
                "Клиент: ИП Тест;ИИН: 900101300111",
                "Дата;Операция;Контрагент;Сумма;Назначение платежа",
                "10.05.2026;Продажа;ТОО Альфа БИН 180140000222;150 000,00;Оплата за услуги",
                "12.05.2026;Платеж;ИП Бета;-40 000,00;Покупка без НДС",
                "Итого;;;-;",
            ]
        )
        res = parse_statement(csv_text.encode("cp1251"), filename="kaspi.csv")
        self.assertEqual(res.source_format, "csv")
        self.assertEqual(res.detected_bank, "kaspi")
        self.assertEqual(res.account_holder_bin, "900101300111")
        self.assertEqual(len(res.transactions), 2)
        self.assertEqual(res.transactions[0].direction, "income")
        self.assertEqual(res.transactions[0].amount, Decimal("150000.00"))
        self.assertEqual(res.transactions[0].counterparty_bin_iin, "180140000222")
        self.assertEqual(res.transactions[1].direction, "expense")
        self.assertEqual(res.transactions[1].amount, Decimal("40000.00"))

    def test_csv_utf8_comma_with_income_expense_columns(self) -> None:
        csv_text = "\n".join(
            [
                'Дата операции,Получатель,Отправитель,Приход,Расход,Назначение платежа',
                '2026-07-01,"ИП Получатель","ТОО Заказчик","500,000.00","","Оплата по счету"',
                '2026-07-02,"ТОО Поставщик","ИП Получатель","","120000.50","Закуп товара"',
            ]
        )
        res = parse_statement(csv_text.encode("utf-8-sig"), filename="halyk.csv")
        self.assertEqual(len(res.transactions), 2)
        self.assertEqual(res.transactions[0].direction, "income")
        self.assertEqual(res.transactions[0].counterparty_name, "ТОО Заказчик")
        self.assertEqual(res.transactions[1].direction, "expense")
        self.assertEqual(res.transactions[1].counterparty_name, "ТОО Поставщик")
        self.assertEqual(res.transactions[1].amount, Decimal("120000.50"))

    def test_xlsx_shared_inline_and_excel_date_and_empty_cells(self) -> None:
        # 46125 -> 2026-04-13
        rows = [
            [("s", "Halyk Onlinebank выписка")],
            [("s", "Дата операции"), ("s", "Контрагент"), ("s", "Приход"), ("s", "Расход"), ("s", "Назначение")],
            [("date_num", "46125"), ("inline", "ТОО Покупатель"), ("num", "250000"), ("empty", ""), ("s", "Выручка")],
            [("date_num", "46126"), ("s", "ИП Поставщик"), ("empty", ""), ("num", "75000"), ("inline", "Закуп без НДС")],
        ]
        xlsx_bytes = _build_xlsx_bytes(rows)
        self.assertEqual(detect_statement_format(xlsx_bytes), "xlsx")
        res = parse_statement(xlsx_bytes)
        self.assertEqual(res.source_format, "xlsx")
        self.assertEqual(res.detected_bank, "halyk")
        self.assertEqual(len(res.transactions), 2)
        self.assertEqual(res.transactions[0].date, date(2026, 4, 13))
        self.assertEqual(res.transactions[0].direction, "income")
        self.assertEqual(res.transactions[0].amount, Decimal("250000"))
        self.assertEqual(res.transactions[1].date, date(2026, 4, 14))
        self.assertEqual(res.transactions[1].direction, "expense")
        self.assertEqual(res.transactions[1].amount, Decimal("75000"))

    def test_clientbank_1c_cp1251_and_utf8(self) -> None:
        raw_1c = "\r\n".join(
            [
                "1CClientBankExchange",
                "ВерсияФормата=1.03",
                "РасчСчет=KZ111111111111111111",
                "СекцияДокумент=Платежное поручение",
                "Номер=10",
                "Дата=05.08.2026",
                "Сумма=300000.00",
                "ДатаПоступило=05.08.2026",
                "Плательщик1=ТОО Клиент",
                "ПлательщикИНН=190140000101",
                "ПлательщикСчет=KZ222222222222222222",
                "Получатель1=ТОО НашБизнес",
                "ПолучательИНН=200240000202",
                "ПолучательСчет=KZ111111111111111111",
                "НазначениеПлатежа=Оплата по договору",
                "КонецДокумента",
                "СекцияДокумент=Платежное поручение",
                "Номер=11",
                "Дата=06.08.2026",
                "Сумма=80000.00",
                "ДатаСписано=06.08.2026",
                "Плательщик1=ТОО НашБизнес",
                "ПлательщикИНН=200240000202",
                "ПлательщикСчет=KZ111111111111111111",
                "Получатель1=ИП Поставщик",
                "ПолучательИНН=890101300303",
                "ПолучательСчет=KZ333333333333333333",
                "НазначениеПлатежа=Услуги без НДС",
                "КонецДокумента",
                "КонецФайла",
            ]
        )
        for enc in ("cp1251", "utf-8"):
            res = parse_statement(raw_1c.encode(enc), filename="extract.txt")
            self.assertEqual(res.source_format, "1c_txt")
            self.assertEqual(res.account_holder_bin, "200240000202")
            self.assertEqual(len(res.transactions), 2)
            self.assertEqual(res.transactions[0].direction, "income")
            self.assertEqual(res.transactions[0].counterparty_name, "ТОО Клиент")
            self.assertEqual(res.transactions[1].direction, "expense")
            self.assertEqual(res.transactions[1].counterparty_bin_iin, "890101300303")

    def test_kazakh_csv_headers_summary_rows_and_bin_iin(self) -> None:
        self.assertEqual(extract_bin_iin("ЖШС Алтын БСН: 180540000123"), "180540000123")
        self.assertEqual(extract_bin_iin("Төлеуші ЖСН 900101300456"), "900101300456")

        csv_text = "\n".join(
            [
                "Halyk Onlinebank үзіндісі",
                "Клиент атауы: ЖШС Даму Жол;БСН 210540000777",
                "Күні;Операция түрі;Контрагент;БСН/ЖСН;Кіріс;Шығыс;Төлем мақсаты;Құжат нөмірі;Валюта",
                ";;;Бастапқы қалдық;500 000,00;;;;",
                "10.06.2026;Түсім;ЖШС Тапсырыс беруші;180140000222;150 000,00;;Шот бойынша төлем;101;теңге",
                "12.06.2026;Шығыс;ЖК Серіктес;910101300333;;80 000,00;Қызметтер ҚҚС-сыз;102;₸",
                "13.06.2026;Шығыс;Cloud Hosting;;100.00;;Жазылым;;USD",
                "Барлығы;;;;150 000,00;80 000,00;;;",
                "Жиыны;;;;150 000,00;80 000,00;;;",
                "Соңғы қалдық;;;;570 000,00;;;;",
            ]
        )
        res = parse_statement(csv_text.encode("utf-8-sig"), filename="kz_statement.csv")
        self.assertEqual(res.detected_bank, "halyk")
        self.assertEqual(res.account_holder, "ЖШС Даму Жол")
        self.assertEqual(res.account_holder_bin, "210540000777")
        self.assertEqual(len(res.transactions), 3)
        self.assertEqual(res.transactions[0].direction, "income")
        self.assertEqual(res.transactions[0].currency, "KZT")
        self.assertEqual(res.transactions[0].counterparty_bin_iin, "180140000222")
        self.assertEqual(res.transactions[1].direction, "expense")
        self.assertEqual(res.transactions[1].amount, Decimal("80000.00"))
        self.assertEqual(res.transactions[2].currency, "USD")
        self.assertTrue(any("USD" in w for w in res.warnings))

    def test_kazakh_single_amount_and_sender_receiver_columns(self) -> None:
        csv_text = "\n".join(
            [
                "Операция күні;Операция түрі;Жіберуші;Алушы;Сомасы;Төлем мақсаты",
                "15.07.2026;Түсім;ЖШС Сатып алушы;ЖК Біз;250 000,00;Тауар үшін төлем",
                "16.07.2026;Шығыс;ЖК Біз;ЖШС Жеткізуші;95 000,00;Жеткізу ақысы ЭШФ",
            ]
        )
        res = parse_statement(csv_text.encode("utf-8"), filename="kz_single.csv")
        self.assertEqual(len(res.transactions), 2)
        self.assertEqual(res.transactions[0].direction, "income")
        self.assertEqual(res.transactions[0].counterparty_name, "ЖШС Сатып алушы")
        self.assertEqual(res.transactions[0].amount, Decimal("250000.00"))
        self.assertEqual(res.transactions[1].direction, "expense")
        self.assertEqual(res.transactions[1].counterparty_name, "ЖШС Жеткізуші")
        self.assertEqual(res.transactions[1].amount, Decimal("95000.00"))


if __name__ == "__main__":
    unittest.main()
