"""Модульные тесты трекера порога НДС (10 000 МРП = 43 250 000 ₸) и расчёта 5 рабочих дней."""

from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_OWN_TRANSFER,
    CATEGORY_REFUND_EXPENSE,
    VAT_THRESHOLD_KZT,
    add_workdays_kz,
)
from salyqradar.models import Transaction
from salyqradar.tax_engine.vat_tracker import evaluate_vat_threshold


class VatTrackerTestCase(unittest.TestCase):
    """Тесты порога НДС и календарных правил РК 2026."""

    def test_exact_threshold_not_exceeded_vs_exceeded_by_1_tenge(self) -> None:
        tx_exact = [
            Transaction(
                id="tx_0001",
                date=date(2026, 9, 10),
                amount=VAT_THRESHOLD_KZT,
                direction="income",
                category=CATEGORY_BUSINESS_INCOME,
            ),
            # Собственный перевод не должен увеличивать порог НДС
            Transaction(
                id="tx_0002",
                date=date(2026, 9, 11),
                amount=Decimal("5000000"),
                direction="income",
                category=CATEGORY_OWN_TRANSFER,
            ),
        ]
        res_exact = evaluate_vat_threshold(tx_exact, reference_date=date(2026, 9, 15))
        self.assertFalse(res_exact.is_exceeded)
        self.assertEqual(res_exact.accumulated_turnover_kzt, Decimal("43250000"))
        self.assertEqual(res_exact.remaining_kzt, Decimal("0"))
        self.assertIsNone(res_exact.filing_deadline)

        tx_over = tx_exact + [
            Transaction(
                id="tx_0003",
                date=date(2026, 9, 14),
                amount=Decimal("1"),
                direction="income",
                category=CATEGORY_BUSINESS_INCOME,
            )
        ]
        res_over = evaluate_vat_threshold(tx_over, reference_date=date(2026, 9, 15))
        self.assertTrue(res_over.is_exceeded)
        self.assertEqual(res_over.exceeded_by_kzt, Decimal("1"))
        self.assertEqual(res_over.exceeded_date, date(2026, 9, 14))
        # 14.09.2026 (пн) + 5 рабочих дней = 21.09.2026 (пн)
        self.assertEqual(res_over.filing_deadline, date(2026, 9, 21))

    def test_workdays_deadline_skips_kz_holidays_and_weekends(self) -> None:
        # 23.10.2026 (пт); 24-сб, 25-вс, 26-пн (перенос Дня Республики) -> +5 р.д. = 02.11.2026 (пн)
        self.assertEqual(add_workdays_kz(date(2026, 10, 23), 5), date(2026, 11, 2))

    def test_refund_reduces_turnover_and_projection_works(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 1, 1), amount=Decimal("15000000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
            Transaction(id="tx_0002", date=date(2026, 4, 1), amount=Decimal("16000000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
            Transaction(id="tx_0003", date=date(2026, 4, 15), amount=Decimal("1000000"), direction="expense", category=CATEGORY_REFUND_EXPENSE),
        ]
        # Чистый оборот: 30 000 000 ₸ за период 01.01–15.04 (105 дней)
        res = evaluate_vat_threshold(txs, reference_date=date(2026, 4, 15))
        self.assertFalse(res.is_exceeded)
        self.assertEqual(res.accumulated_turnover_kzt, Decimal("30000000"))
        self.assertEqual(res.remaining_kzt, Decimal("13250000"))
        self.assertIsNotNone(res.projected_exceed_date)
        self.assertGreater(res.days_to_threshold or 0, 0)
        self.assertEqual(res.status_level, "warning")  # ~69.36%, но < 60 дней до порога!


if __name__ == "__main__":
    unittest.main()
