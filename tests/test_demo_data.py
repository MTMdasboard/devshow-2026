"""Сквозные интеграционные тесты 3 синтетических демо-выписок из demo_data/."""

from __future__ import annotations

import json
import time
import unittest
from datetime import date
from decimal import Decimal
from pathlib import Path

from salyqradar import AnalysisParams, ParseResult, analyze_statement, audit_statement
from salyqradar.constants import CATEGORY_B2B_EXPENSE_OUR
from salyqradar.models import Transaction

DEMO_DIR = Path(__file__).resolve().parent.parent / "demo_data"


class DemoDataTestCase(unittest.TestCase):
    """Проверка полного цикла разбора и расчёта на всех 3 демо-кейсах."""

    def test_demo_1_too_vat_risk_xlsx(self) -> None:
        started = time.perf_counter()
        report = audit_statement(
            DEMO_DIR / "demo_too_vat_risk.xlsx",
            params=AnalysisParams(entity_type="too", current_regime="our_no_vat"),
        )
        elapsed = time.perf_counter() - started
        self.assertLess(elapsed, 2.0)

        self.assertEqual(report.source_format, "xlsx")
        self.assertTrue(report.vat_tracker.is_exceeded)
        self.assertEqual(report.vat_tracker.exceeded_date.isoformat(), "2026-10-14")
        self.assertEqual(report.vat_tracker.filing_deadline.isoformat(), "2026-10-21")
        self.assertEqual(report.risks.art_286.confirmed_snr_amount_kzt, Decimal("5200000"))
        self.assertEqual(report.risks.art_286.confirmed_tax_loss_kzt, Decimal("1040000"))
        self.assertEqual(report.risks.art_286.unknown_regime_amount_kzt, Decimal("1500000"))

        # Проверка мгновенного пересчёта при ручном подтверждении ОУР у неподтверждённого контрагента
        first_unk_id = report.risks.art_286.unknown_transaction_ids[0]
        recalculated = audit_statement(
            DEMO_DIR / "demo_too_vat_risk.xlsx",
            params=AnalysisParams(
                entity_type="too",
                current_regime="our_no_vat",
                regime_overrides={first_unk_id: "our"},
            ),
        )
        self.assertLess(recalculated.risks.art_286.unknown_regime_amount_kzt, report.risks.art_286.unknown_regime_amount_kzt)
        self.assertGreaterEqual(recalculated.summary.manual_overrides_count, 1)

        # Сериализация в JSON без ошибок
        payload = json.dumps(report.to_dict(), ensure_ascii=False)
        self.assertIn("43250000", payload)

    def test_demo_2_ip_mobile_transfers_csv(self) -> None:
        report = audit_statement(
            DEMO_DIR / "demo_ip_mobile_transfers.csv",
            params=AnalysisParams(entity_type="ip", current_regime="snr"),
        )
        self.assertEqual(report.source_format, "csv")
        self.assertEqual(report.detected_bank, "kaspi")
        self.assertTrue(report.risks.mobile_transfers.is_triggered)
        self.assertEqual(len(report.risks.mobile_transfers.triggered_windows), 1)
        self.assertGreater(report.risks.mixed_personal.personal_expenses_kzt, Decimal("0"))
        self.assertGreater(report.summary.excluded_own_transfers_kzt, Decimal("0"))

        # Ручное переопределение тега спорной операции
        unk_id = report.risks.art_286.unknown_transaction_ids[0]
        updated = audit_statement(
            DEMO_DIR / "demo_ip_mobile_transfers.csv",
            params=AnalysisParams(
                entity_type="ip",
                current_regime="snr",
                tag_overrides={unk_id: CATEGORY_B2B_EXPENSE_OUR},
            ),
        )
        self.assertEqual(updated.risks.art_286.unknown_regime_amount_kzt, Decimal("0"))
        self.assertEqual(updated.summary.manual_overrides_count, 1)

    def test_demo_3_b2b_regime_choice_1c(self) -> None:
        report = audit_statement(
            DEMO_DIR / "demo_b2b_regime_choice.txt",
            params=AnalysisParams(entity_type="too", current_regime="snr", snr_rate=Decimal("0.04")),
        )
        self.assertEqual(report.source_format, "1c_txt")
        self.assertFalse(report.vat_tracker.is_exceeded)
        self.assertIsNotNone(report.vat_tracker.projected_exceed_date)
        best = next(r for r in report.regime_comparison if r.is_recommended)
        self.assertEqual(best.regime_code, "our_no_vat")

    def test_net_cashflow_ignores_outgoing_and_incoming_own_transfers(self) -> None:
        parsed = ParseResult(
            source_format="csv",
            account_holder="ТОО Тест",
            account_holder_bin="210140000111",
            period_start=date(2026, 5, 1),
            period_end=date(2026, 5, 20),
            transactions=[
                Transaction(
                    id="tx_0001",
                    date=date(2026, 5, 5),
                    amount=Decimal("1000000"),
                    direction="income",
                    counterparty_name="ТОО Заказчик",
                    purpose="Оплата по счету № 1",
                ),
                Transaction(
                    id="tx_0002",
                    date=date(2026, 5, 10),
                    amount=Decimal("400000"),
                    direction="expense",
                    counterparty_name="ТОО Тест",
                    counterparty_bin_iin="210140000111",
                    purpose="Перевод между своими счетами",
                ),
                Transaction(
                    id="tx_0003",
                    date=date(2026, 5, 12),
                    amount=Decimal("250000"),
                    direction="income",
                    counterparty_name="ТОО Тест",
                    counterparty_bin_iin="210140000111",
                    purpose="Пополнение с собственного депозита",
                ),
            ],
        )
        report = analyze_statement(parsed, AnalysisParams(entity_type="too"))
        self.assertEqual(report.summary.gross_inflow_kzt, Decimal("1250000"))
        self.assertEqual(report.summary.net_revenue_kzt, Decimal("1000000"))
        self.assertEqual(report.summary.excluded_own_transfers_kzt, Decimal("650000"))
        self.assertEqual(report.summary.recognized_expenses_kzt, Decimal("0"))
        self.assertEqual(report.summary.net_cashflow_kzt, Decimal("1000000"))


if __name__ == "__main__":
    unittest.main()
