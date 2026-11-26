"""Модульные тесты классификатора операций и ручного переопределения тегов."""

from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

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
    REGIME_SNR,
    REGIME_UNKNOWN,
)
from salyqradar.models import Transaction
from salyqradar.tax_engine.classifier import classify_transactions


class ClassifierTestCase(unittest.TestCase):
    """Тесты правил классификации и ручных оверрайдов."""

    def _sample_txs(self) -> list[Transaction]:
        d = date(2026, 6, 1)
        return [
            Transaction(id="tx_0001", date=d, amount=Decimal("100000"), direction="income", counterparty_name="ТОО Покупатель", purpose="Оплата по счету № 1"),
            Transaction(id="tx_0002", date=d, amount=Decimal("5000"), direction="income", counterparty_name="Алиев А.А.", raw_category="Мобильный перевод", purpose="Kaspi перевод от физлица"),
            Transaction(id="tx_0003", date=d, amount=Decimal("200000"), direction="income", counterparty_name="ТОО Наш", counterparty_bin_iin="210140000111", purpose="Перевод со второго счёта"),
            Transaction(id="tx_0004", date=d, amount=Decimal("30000"), direction="income", counterparty_name="ТОО Поставщик", purpose="Возврат переплаты от поставщика"),
            Transaction(id="tx_0005", date=d, amount=Decimal("25000"), direction="expense", counterparty_name="Иванов И.И.", purpose="Возврат оплаты покупателю"),
            Transaction(id="tx_0006", date=d, amount=Decimal("120000"), direction="expense", counterparty_name="ТОО ОУР Поставщик", counterparty_bin_iin="180140000222", purpose="Закуп по ЭСФ, в т.ч. НДС 16%"),
            Transaction(id="tx_0007", date=d, amount=Decimal("90000"), direction="expense", counterparty_name="ИП Упрощёнка", counterparty_bin_iin="900101300333", purpose="Услуги без НДС"),
            Transaction(id="tx_0008", date=d, amount=Decimal("60000"), direction="expense", counterparty_name="ТОО Спорный", counterparty_bin_iin="190540000444", purpose="Оплата по счету № 55"),
            Transaction(id="tx_0009", date=d, amount=Decimal("400000"), direction="expense", counterparty_name="Реестр ЗП", purpose="Заработная плата и ОПВР за май"),
            Transaction(id="tx_0010", date=d, amount=Decimal("3500"), direction="expense", counterparty_name="Банк", purpose="Комиссия банка за РКО"),
            Transaction(id="tx_0011", date=d, amount=Decimal("15000"), direction="expense", counterparty_name="Супермаркет", purpose="Покупка продуктов (личные нужды)"),
        ]

    def test_auto_classification_all_core_categories(self) -> None:
        raw = self._sample_txs()
        classified = classify_transactions(raw, account_holder_bin="210140000111", account_holder_name="ТОО Наш")
        cats = {t.id: t.category for t in classified}

        self.assertEqual(cats["tx_0001"], CATEGORY_BUSINESS_INCOME)
        self.assertEqual(cats["tx_0002"], CATEGORY_MOBILE_P2P_INCOME)
        self.assertEqual(cats["tx_0003"], CATEGORY_OWN_TRANSFER)
        self.assertEqual(cats["tx_0004"], CATEGORY_REFUND_INCOME)
        self.assertEqual(cats["tx_0005"], CATEGORY_REFUND_EXPENSE)
        self.assertEqual(cats["tx_0006"], CATEGORY_B2B_EXPENSE_OUR)
        self.assertEqual(cats["tx_0007"], CATEGORY_B2B_EXPENSE_SNR)
        self.assertEqual(cats["tx_0008"], CATEGORY_B2B_EXPENSE_UNKNOWN)
        self.assertEqual(cats["tx_0009"], CATEGORY_PAYROLL_TAX_EXPENSE)
        self.assertEqual(cats["tx_0010"], CATEGORY_BANK_FEE)
        self.assertEqual(cats["tx_0011"], CATEGORY_PERSONAL_EXPENSE)
        # Исходные объекты не мутируются
        self.assertFalse(raw[7].is_manual_override)

    def test_manual_tag_and_regime_overrides(self) -> None:
        raw = self._sample_txs()
        classified = classify_transactions(
            raw,
            account_holder_bin="210140000111",
            tag_overrides={"tx_0011": CATEGORY_B2B_EXPENSE_SNR},
            regime_overrides={"190540000444": REGIME_OUR},
        )
        by_id = {t.id: t for t in classified}

        self.assertEqual(by_id["tx_0008"].category, CATEGORY_B2B_EXPENSE_OUR)
        self.assertEqual(by_id["tx_0008"].counterparty_regime, REGIME_OUR)
        self.assertTrue(by_id["tx_0008"].is_manual_override)

        self.assertEqual(by_id["tx_0011"].category, CATEGORY_B2B_EXPENSE_SNR)
        self.assertEqual(by_id["tx_0011"].counterparty_regime, REGIME_SNR)
        self.assertTrue(by_id["tx_0011"].is_manual_override)

    def test_tag_overrides_synchronizes_counterparty_regime_for_all_categories(self) -> None:
        raw = self._sample_txs()
        classified = classify_transactions(
            raw,
            account_holder_bin="210140000111",
            regime_overrides={"tx_0007": REGIME_SNR, "tx_0006": REGIME_OUR},
            tag_overrides={
                "tx_0007": CATEGORY_B2B_EXPENSE_UNKNOWN,
                "tx_0006": CATEGORY_OTHER_EXPENSE,
                "tx_0004": CATEGORY_REFUND_INCOME,
                "tx_0008": CATEGORY_BANK_FEE,
            },
        )
        by_id = {t.id: t for t in classified}

        self.assertEqual(by_id["tx_0007"].counterparty_regime, REGIME_UNKNOWN)
        self.assertEqual(by_id["tx_0006"].counterparty_regime, REGIME_UNKNOWN)
        self.assertEqual(by_id["tx_0004"].counterparty_regime, REGIME_UNKNOWN)
        self.assertEqual(by_id["tx_0008"].counterparty_regime, REGIME_OUR)

    def test_invalid_override_raises_value_error(self) -> None:
        with self.assertRaises(ValueError):
            classify_transactions(self._sample_txs(), tag_overrides={"tx_0001": "bad_tag"})
        with self.assertRaises(ValueError):
            classify_transactions(self._sample_txs(), regime_overrides={"tx_0008": "bad_regime"})


if __name__ == "__main__":
    unittest.main()
