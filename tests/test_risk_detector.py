"""Модульные тесты детектора рисков (ст. 286 НК РК, смешение счетов, Приказ МФ РК № 718)."""

from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_B2B_EXPENSE_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN,
    CATEGORY_MOBILE_P2P_INCOME,
    CATEGORY_PERSONAL_EXPENSE,
    MOBILE_TRANSFER_AMOUNT_KZT,
)
from salyqradar.models import AnalysisParams, Transaction
from salyqradar.tax_engine.risk_detector import detect_risks


class RiskDetectorTestCase(unittest.TestCase):
    """Тесты граничных условий риск-радара 2026."""

    def _make_p2p_month(
        self,
        year: int,
        month: int,
        unique_senders: int,
        total_amount: Decimal,
        repeat_per_sender: int = 1,
        start_id: int = 1,
    ) -> list[Transaction]:
        txs: list[Transaction] = []
        total_ops = unique_senders * repeat_per_sender
        base_amt = (total_amount // total_ops)
        remainder = total_amount - base_amt * total_ops

        idx = start_id
        for s in range(unique_senders):
            for r in range(repeat_per_sender):
                amt = base_amt + (remainder if idx == start_id else Decimal("0"))
                txs.append(
                    Transaction(
                        id=f"tx_{idx:04d}",
                        date=date(year, month, (s % 28) + 1),
                        amount=amt,
                        direction="income",
                        counterparty_name=f"Отправитель {s:03d}",
                        category=CATEGORY_MOBILE_P2P_INCOME,
                    )
                )
                idx += 1
        return txs

    def test_order_718_exact_amount_boundary_and_exceed(self) -> None:
        # 100 уникальных отправителей 3 мес подряд, сумма ровно 1 557 000 ₸ -> НЕ превышает (> 360 МРП)
        txs_exact: list[Transaction] = []
        for m_offset, m in enumerate((7, 8, 9)):
            txs_exact.extend(self._make_p2p_month(2026, m, 100, Decimal("519000"), start_id=m_offset * 200 + 1))

        res_exact = detect_risks(txs_exact, AnalysisParams(entity_type="ip"))
        self.assertEqual(res_exact.mobile_transfers.max_3m_amount_kzt, MOBILE_TRANSFER_AMOUNT_KZT)
        self.assertFalse(res_exact.mobile_transfers.is_triggered)
        self.assertTrue(res_exact.mobile_transfers.is_early_warning)

        # +1 ₸ -> превышает 1 557 000 ₸ -> срабатывает!
        txs_over = txs_exact + [
            Transaction(
                id="tx_9999",
                date=date(2026, 9, 28),
                amount=Decimal("1"),
                direction="income",
                counterparty_name="Отправитель 000",
                category=CATEGORY_MOBILE_P2P_INCOME,
            )
        ]
        res_over = detect_risks(txs_over, AnalysisParams(entity_type="ip"))
        self.assertTrue(res_over.mobile_transfers.is_triggered)
        self.assertEqual(res_over.mobile_transfers.risk_level, "critical")

    def test_order_718_deduplication_and_non_consecutive_months(self) -> None:
        # 150 переводов всего, но от 10 уникальных лиц -> не срабатывает
        txs_dup: list[Transaction] = []
        for m_idx, m in enumerate((1, 2, 3)):
            txs_dup.extend(self._make_p2p_month(2026, m, 10, Decimal("700000"), repeat_per_sender=15, start_id=m_idx * 200 + 1))
        res_dup = detect_risks(txs_dup, AnalysisParams(entity_type="ip"))
        self.assertFalse(res_dup.mobile_transfers.is_triggered)
        self.assertEqual(res_dup.mobile_transfers.max_monthly_unique_senders, 10)

        # Разрыв между месяцами (июль, август, октябрь — пропущен сентябрь) -> не 3 подряд,
        # а 3-месячное календарное окно объединяет максимум [июль, август, сентябрь(0)] = 1 400 000 ₸
        txs_gap: list[Transaction] = []
        for m_idx, m in enumerate((7, 8, 10)):
            txs_gap.extend(self._make_p2p_month(2026, m, 101, Decimal("700000"), start_id=m_idx * 200 + 1))
        res_gap = detect_risks(txs_gap, AnalysisParams(entity_type="ip"))
        self.assertFalse(res_gap.mobile_transfers.is_triggered)
        self.assertTrue(res_gap.mobile_transfers.is_early_warning)
        self.assertEqual(res_gap.mobile_transfers.max_3m_amount_kzt, Decimal("1400000"))

        # Разрыв >= 3 месяцев (январь 600к и май 600к) не должен суммироваться в одном 3-месячном окне
        txs_wide_gap = self._make_p2p_month(2026, 1, 10, Decimal("600000"), start_id=1) + self._make_p2p_month(
            2026, 5, 10, Decimal("600000"), start_id=50
        )
        res_wide_gap = detect_risks(txs_wide_gap, AnalysisParams(entity_type="ip"))
        self.assertEqual(res_wide_gap.mobile_transfers.max_3m_amount_kzt, Decimal("600000"))

    def test_order_718_anonymous_senders_warning(self) -> None:
        txs = [
            Transaction(
                id="tx_0001",
                date=date(2026, 5, 10),
                amount=Decimal("15000"),
                direction="income",
                counterparty_name="Неизвестно",
                purpose="Пополнение без имени",
                category=CATEGORY_MOBILE_P2P_INCOME,
            )
        ]
        res = detect_risks(txs, AnalysisParams(entity_type="ip"))
        self.assertEqual(res.mobile_transfers.max_monthly_unique_senders, 0)
        self.assertEqual(len(res.mobile_transfers.warnings), 1)

    def test_art_286_and_mixed_personal_for_too_and_ip(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 6, 1), amount=Decimal("1000000"), direction="expense", category=CATEGORY_B2B_EXPENSE_SNR),
            Transaction(id="tx_0002", date=date(2026, 6, 2), amount=Decimal("500000"), direction="expense", category=CATEGORY_B2B_EXPENSE_UNKNOWN),
            Transaction(id="tx_0003", date=date(2026, 6, 3), amount=Decimal("50000"), direction="expense", category=CATEGORY_PERSONAL_EXPENSE),
        ]
        res_too = detect_risks(txs, AnalysisParams(entity_type="too"))
        self.assertEqual(res_too.art_286.applied_tax_rate_percent, Decimal("20"))
        self.assertEqual(res_too.art_286.confirmed_tax_loss_kzt, Decimal("200000"))
        self.assertEqual(res_too.art_286.potential_tax_loss_kzt, Decimal("300000"))
        self.assertEqual(res_too.mixed_personal.personal_expenses_kzt, Decimal("50000"))

        res_ip_high = detect_risks(
            txs,
            AnalysisParams(entity_type="ip"),
            estimated_taxable_profit=Decimal("1000000000"),
        )
        self.assertEqual(res_ip_high.art_286.applied_tax_rate_percent, Decimal("15"))
        self.assertEqual(res_ip_high.art_286.confirmed_tax_loss_kzt, Decimal("150000"))


if __name__ == "__main__":
    unittest.main()
