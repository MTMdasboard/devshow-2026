"""Модульные тесты налогового календаря РК 2026–2027."""

from __future__ import annotations

import unittest
from datetime import date

from salyqradar.models import AnalysisParams, VatTrackerResult
from salyqradar.tax_engine.calendar import build_tax_calendar


class CalendarTestCase(unittest.TestCase):
    """Тесты формирования контрольных дат налогового календаря."""

    def test_snr_calendar_includes_910_and_monthly_with_weekend_shift(self) -> None:
        vat_ok = VatTrackerResult(target_year=2026, is_exceeded=False)
        events = build_tax_calendar(
            AnalysisParams(entity_type="ip", current_regime="snr"),
            vat_ok,
            reference_date=date(2026, 8, 1),
        )
        codes = {e.form_code for e in events}
        self.assertIn("910.00", codes)
        self.assertIn("Ежемесячно", codes)
        # 15.08.2026 — суббота, переносится на понедельник 17.08.2026
        f910_submit = next(e for e in events if e.form_code == "910.00" and e.category == "reporting")
        self.assertEqual(f910_submit.due_date, date(2026, 8, 17))

    def test_exceeded_vat_adds_urgent_registration_and_300_form(self) -> None:
        vat_exceeded = VatTrackerResult(
            target_year=2026,
            is_exceeded=True,
            exceeded_date=date(2026, 10, 14),
            filing_deadline=date(2026, 10, 21),
        )
        events = build_tax_calendar(
            AnalysisParams(entity_type="too", current_regime="snr"),
            vat_exceeded,
            reference_date=date(2026, 10, 15),
        )
        urgent_vat = next((e for e in events if e.form_code == "НДС-учёт"), None)
        self.assertIsNotNone(urgent_vat)
        self.assertEqual(urgent_vat.urgency, "urgent")
        self.assertEqual(urgent_vat.due_date, date(2026, 10, 21))
        self.assertIn("300.00", {e.form_code for e in events})


if __name__ == "__main__":
    unittest.main()
