"""Модульные тесты симулятора налоговых режимов РК 2026 (СНР vs ОУР)."""

from __future__ import annotations

import unittest
from datetime import date
from decimal import Decimal

from salyqradar.constants import (
    CATEGORY_B2B_EXPENSE_OUR,
    CATEGORY_B2B_EXPENSE_SNR,
    CATEGORY_B2B_EXPENSE_UNKNOWN,
    CATEGORY_BUSINESS_INCOME,
    CATEGORY_REFUND_INCOME,
    IIT_PROGRESSIVE_THRESHOLD_KZT,
    SNR_LIMIT_KZT,
)
from salyqradar.models import AnalysisParams, Transaction
from salyqradar.tax_engine.simulator import calculate_our_income_tax, simulate_regimes


class SimulatorTestCase(unittest.TestCase):
    """Тесты расчётов СНР 2-6%, ОУР без НДС и ОУР с НДС 16%."""

    def test_progressive_ip_iit_around_230000_mrp(self) -> None:
        # До 994 750 000 ₸ — ставка 10%
        self.assertEqual(calculate_our_income_tax(IIT_PROGRESSIVE_THRESHOLD_KZT, "ip"), Decimal("99475000.00"))
        # На 1 000 000 000 ₸: 99 475 000 + (5 250 000 * 0.15) = 100 262 500
        self.assertEqual(calculate_our_income_tax(Decimal("1000000000"), "ip"), Decimal("100262500.00"))
        # Для ТОО плоские 20%
        self.assertEqual(calculate_our_income_tax(Decimal("1000000"), "too"), Decimal("200000.00"))

    def test_snr_rate_validation_and_range(self) -> None:
        txs = [Transaction(id="tx_0001", date=date(2026, 5, 1), amount=Decimal("10000000"), direction="income", category=CATEGORY_BUSINESS_INCOME)]

        for rate_str, expected in (("0.02", "200000"), ("0.04", "400000"), ("0.06", "600000")):
            sims = simulate_regimes(txs, AnalysisParams(entity_type="ip", snr_rate=Decimal(rate_str)))
            snr = next(s for s in sims if s.regime_code == "snr")
            self.assertEqual(snr.total_tax_kzt, Decimal(expected))

        with self.assertRaises(ValueError):
            simulate_regimes(txs, AnalysisParams(snr_rate=Decimal("0.01")))
        with self.assertRaises(ValueError):
            simulate_regimes(txs, AnalysisParams(snr_rate=Decimal("0.07")))

    def test_our_no_vat_unavailable_above_vat_threshold_and_snr_limit(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 6, 1), amount=Decimal("50000000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
        ]
        sims = simulate_regimes(txs, AnalysisParams(entity_type="too"))
        our_no_vat = next(s for s in sims if s.regime_code == "our_no_vat")
        self.assertFalse(our_no_vat.is_available)

        txs_huge = [
            Transaction(id="tx_0001", date=date(2026, 6, 1), amount=SNR_LIMIT_KZT + Decimal("1"), direction="income", category=CATEGORY_BUSINESS_INCOME),
        ]
        sims_huge = simulate_regimes(txs_huge, AnalysisParams(entity_type="too"))
        snr = next(s for s in sims_huge if s.regime_code == "snr")
        self.assertFalse(snr.is_available)

    def test_vat_modes_included_vs_added_and_unknown_b2b_conservative_flag(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 4, 1), amount=Decimal("11600000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
            Transaction(id="tx_0002", date=date(2026, 4, 5), amount=Decimal("5800000"), direction="expense", category=CATEGORY_B2B_EXPENSE_OUR, purpose="Оплата, в т.ч. НДС 16%"),
            Transaction(id="tx_0003", date=date(2026, 4, 6), amount=Decimal("1000000"), direction="expense", category=CATEGORY_B2B_EXPENSE_SNR),
            Transaction(id="tx_0004", date=date(2026, 4, 7), amount=Decimal("2000000"), direction="expense", category=CATEGORY_B2B_EXPENSE_UNKNOWN),
        ]

        sims_inc = simulate_regimes(txs, AnalysisParams(entity_type="too", vat_mode="included", include_unknown_b2b_in_deductions=False))
        vat_inc = next(s for s in sims_inc if s.regime_code == "our_vat")
        # Входящий НДС: 800 000, исходящий НДС: 1 600 000 -> НДС к уплате: 800 000
        self.assertEqual(vat_inc.output_vat_kzt, Decimal("1600000"))
        self.assertEqual(vat_inc.input_vat_kzt, Decimal("800000"))
        self.assertEqual(vat_inc.vat_payable_kzt, Decimal("800000"))
        # Прибыль без НДС: 10 000 000 - 5 000 000 = 5 000 000 -> КПН 20% = 1 000 000; всего = 1 800 000
        self.assertEqual(vat_inc.income_tax_kzt, Decimal("1000000"))
        self.assertEqual(vat_inc.total_tax_kzt, Decimal("1800000"))
        self.assertEqual(vat_inc.non_deductible_snr_kzt, Decimal("3000000"))

        # При оптимистичном включении unknown в вычеты прибыль снижается на 2 000 000 -> КПН меньше на 400 000
        sims_opt = simulate_regimes(txs, AnalysisParams(entity_type="too", vat_mode="included", include_unknown_b2b_in_deductions=True))
        vat_opt = next(s for s in sims_opt if s.regime_code == "our_vat")
        self.assertEqual(vat_opt.income_tax_kzt, Decimal("600000"))

        # Модель added (+16% сверху)
        sims_add = simulate_regimes(txs, AnalysisParams(entity_type="too", vat_mode="added"))
        vat_add = next(s for s in sims_add if s.regime_code == "our_vat")
        self.assertEqual(vat_add.output_vat_kzt, Decimal("1856000.00"))

        # Явно указанная сумма НДС в назначении платежа
        txs_explicit = [
            Transaction(id="tx_0001", date=date(2026, 4, 1), amount=Decimal("11600000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
            Transaction(id="tx_0002", date=date(2026, 4, 5), amount=Decimal("5800000"), direction="expense", category=CATEGORY_B2B_EXPENSE_OUR, purpose="Оплата по ЭСФ, НДС: 750 000 тг"),
        ]
        sims_exp = simulate_regimes(txs_explicit, AnalysisParams(entity_type="too", vat_mode="included"))
        vat_exp = next(s for s in sims_exp if s.regime_code == "our_vat")
        self.assertEqual(vat_exp.input_vat_kzt, Decimal("750000"))

    def test_zero_revenue_and_loss_produce_zero_tax(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 2, 1), amount=Decimal("500000"), direction="expense", category=CATEGORY_B2B_EXPENSE_OUR),
        ]
        sims = simulate_regimes(txs, AnalysisParams(entity_type="ip"))
        for sim in sims:
            self.assertEqual(sim.total_tax_kzt, Decimal("0"))

    def test_supplier_refund_adjusts_input_vat_and_deductible_ex_vat(self) -> None:
        txs = [
            Transaction(id="tx_0001", date=date(2026, 4, 1), amount=Decimal("11600000"), direction="income", category=CATEGORY_BUSINESS_INCOME),
            Transaction(id="tx_0002", date=date(2026, 4, 5), amount=Decimal("5800000"), direction="expense", category=CATEGORY_B2B_EXPENSE_OUR, counterparty_bin_iin="120540000301", purpose="Закуп с НДС 16%"),
            Transaction(id="tx_0003", date=date(2026, 4, 10), amount=Decimal("1160000"), direction="income", category=CATEGORY_REFUND_INCOME, counterparty_bin_iin="120540000301", purpose="Возврат от поставщика, в т.ч. НДС 16%"),
        ]
        sims = simulate_regimes(txs, AnalysisParams(entity_type="too", vat_mode="included"))
        vat_sim = next(s for s in sims if s.regime_code == "our_vat")
        # Закупка 5.8м (НДС 800к) - возврат 1.16м (НДС 160к) => зачётный НДС = 640к, расходы без НДС = 4.0м
        self.assertEqual(vat_sim.input_vat_kzt, Decimal("640000"))
        self.assertEqual(vat_sim.vat_payable_kzt, Decimal("960000"))
        self.assertEqual(vat_sim.deductible_expenses_kzt, Decimal("4000000"))
        self.assertEqual(vat_sim.taxable_profit_kzt, Decimal("6000000"))


if __name__ == "__main__":
    unittest.main()
