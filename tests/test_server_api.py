"""Интеграционные тесты HTTP API и раздачи статики «НалогРадар 2026»."""

from __future__ import annotations

import json
import threading
import unittest
import urllib.error
import urllib.request
from pathlib import Path

from salyqradar.server import DEMO_DIR, create_server


def _encode_multipart(
    field_name: str,
    filename: str,
    file_bytes: bytes,
    extra_fields: dict[str, str] | None = None,
) -> tuple[bytes, str]:
    """Собирает корректное тело multipart/form-data на стандартной библиотеке."""
    boundary = "----SalyqRadarBoundary7MA4YWxkTrZu0gW"
    parts: list[bytes] = []

    if extra_fields:
        for key, value in extra_fields.items():
            parts.append(
                (
                    f"--{boundary}\r\n"
                    f'Content-Disposition: form-data; name="{key}"\r\n\r\n'
                    f"{value}\r\n"
                ).encode("utf-8")
            )

    parts.append(
        (
            f"--{boundary}\r\n"
            f'Content-Disposition: form-data; name="{field_name}"; filename="{filename}"\r\n'
            f"Content-Type: application/octet-stream\r\n\r\n"
        ).encode("utf-8")
        + file_bytes
        + b"\r\n"
    )
    parts.append(f"--{boundary}--\r\n".encode("utf-8"))
    body = b"".join(parts)
    content_type = f"multipart/form-data; boundary={boundary}"
    return body, content_type


class ServerAPITestCase(unittest.TestCase):
    """Проверка эндпоинтов HTTP API, статики, сессий и обработки ошибок."""

    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(host="127.0.0.1", port=0, quiet_logs=True)
        cls.port = cls.server.server_address[1]
        cls.base_url = f"http://127.0.0.1:{cls.port}"
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=3)

    def _request(
        self,
        method: str,
        path: str,
        data: bytes | None = None,
        headers: dict[str, str] | None = None,
        base_url: str | None = None,
    ) -> tuple[int, str, bytes]:
        url = f"{base_url or self.base_url}{path}"
        req = urllib.request.Request(url, data=data, headers=headers or {}, method=method)
        try:
            with urllib.request.urlopen(req, timeout=10) as resp:
                return resp.status, resp.headers.get("Content-Type", ""), resp.read()
        except urllib.error.HTTPError as err:
            with err:
                return err.code, err.headers.get("Content-Type", ""), err.read()

    def _json_request(
        self,
        method: str,
        path: str,
        payload: dict | None = None,
        base_url: str | None = None,
    ) -> tuple[int, dict]:
        data = json.dumps(payload).encode("utf-8") if payload is not None else None
        headers = {"Content-Type": "application/json; charset=utf-8"} if payload is not None else {}
        status, ctype, raw = self._request(method, path, data=data, headers=headers, base_url=base_url)
        self.assertIn("application/json", ctype)
        return status, json.loads(raw.decode("utf-8"))

    def test_static_serving_and_traversal_protection(self) -> None:
        status_idx, ctype_idx, body_idx = self._request("GET", "/")
        self.assertEqual(status_idx, 200)
        self.assertIn("text/html", ctype_idx)
        html_text = body_idx.decode("utf-8")
        self.assertIn("НалогРадар 2026", html_text)
        self.assertIn("btn-print-report", html_text)
        self.assertIn("print-header", html_text)
        self.assertIn("print-tx-section", html_text)
        self.assertIn("data:image/svg+xml", html_text)

        status_css, ctype_css, body_css = self._request("GET", "/static/styles.css")
        self.assertEqual(status_css, 200)
        self.assertIn("text/css", ctype_css)
        css_text = body_css.decode("utf-8")
        self.assertIn("--primary", css_text)
        self.assertIn("@media print", css_text)
        self.assertIn("break-inside: avoid", css_text)

        status_js, ctype_js, body_js = self._request("GET", "/static/app.js")
        self.assertEqual(status_js, 200)
        self.assertIn("javascript", ctype_js)
        js_text = body_js.decode("utf-8")
        self.assertIn("/api/analyze/demo", js_text)
        self.assertIn("window.print", js_text)
        self.assertIn("renderPrintHeader", js_text)

        # Попытка обхода каталога должна отдавать 404
        status_trav, _, err_trav = self._request("GET", "/static/../models.py")
        self.assertEqual(status_trav, 404)
        self.assertIn("error", json.loads(err_trav.decode("utf-8")))

        # Неизвестный маршрут API -> 404 JSON
        status_api404, err_api = self._json_request("GET", "/api/nonexistent")
        self.assertEqual(status_api404, 404)
        self.assertEqual(err_api["error"]["code"], 404)

    def test_health_and_demos_list(self) -> None:
        status_h, health = self._json_request("GET", "/api/health")
        self.assertEqual(status_h, 200)
        self.assertEqual(health["status"], "ok")
        self.assertGreaterEqual(health["max_sessions"], 1)

        status_d, demos_payload = self._json_request("GET", "/api/demos")
        self.assertEqual(status_d, 200)
        demos = demos_payload["demos"]
        self.assertEqual(len(demos), 3)
        self.assertEqual(
            {d["id"] for d in demos},
            {"too_vat_risk", "ip_mobile_transfers", "b2b_regime_choice"},
        )

    def test_analyze_all_three_demos_and_errors(self) -> None:
        for demo_id in ("too_vat_risk", "ip_mobile_transfers", "b2b_regime_choice"):
            status, res = self._json_request("POST", "/api/analyze/demo", {"demo_id": demo_id})
            self.assertEqual(status, 200)
            self.assertEqual(res["demo_id"], demo_id)
            self.assertTrue(res["session_id"])
            self.assertGreater(res["report"]["summary"]["total_transactions"], 0)

        # Проверка 404 на неизвестный demo_id и 400 на кривой запрос
        status_404, err_404 = self._json_request("POST", "/api/analyze/demo", {"demo_id": "missing_demo"})
        self.assertEqual(status_404, 404)
        self.assertEqual(err_404["error"]["code"], 404)

        status_400, _, raw_400 = self._request(
            "POST",
            "/api/analyze/demo",
            data=b"{bad json",
            headers={"Content-Type": "application/json"},
        )
        self.assertEqual(status_400, 400)
        self.assertIn("error", json.loads(raw_400.decode("utf-8")))

    def test_upload_csv_and_xlsx_and_recalculate_overrides(self) -> None:
        csv_content = "\n".join(
            [
                "Дата;Операция;Контрагент;Сумма;Назначение платежа",
                "10.05.2026;Продажа;ТОО Заказчик БИН 180140000222;5000000;Оплата за услуги",
                "12.05.2026;Платеж;ТОО Поставщик БИН 190140000333;-1000000;Поставка материалов",
                "15.05.2026;Платеж;ИП Упрощенец БИН 910101300444;-400000;Услуги без НДС",
            ]
        ).encode("utf-8")

        body, ctype = _encode_multipart(
            "file",
            "test_statement.csv",
            csv_content,
            extra_fields={"params": json.dumps({"entity_type": "too", "current_regime": "our_no_vat"})},
        )
        status, _, raw = self._request("POST", "/api/analyze/upload", data=body, headers={"Content-Type": ctype})
        self.assertEqual(status, 200)
        created = json.loads(raw.decode("utf-8"))
        session_id = created["session_id"]
        report = created["report"]
        self.assertEqual(report["summary"]["total_transactions"], 3)
        self.assertEqual(report["risks"]["art_286"]["unknown_regime_amount_kzt"], 1000000.0)
        self.assertEqual(report["risks"]["art_286"]["confirmed_snr_amount_kzt"], 400000.0)

        # Получаем состояние сессии через GET
        status_get, fetched = self._json_request("GET", f"/api/sessions/{session_id}")
        self.assertEqual(status_get, 200)
        self.assertEqual(fetched["session_id"], session_id)

        # Пересчёт: подтверждаем ОУР у неизвестного поставщика и меняем параметры расчёта
        unknown_id = report["risks"]["art_286"]["unknown_transaction_ids"][0]
        status_recalc, updated = self._json_request(
            "POST",
            f"/api/sessions/{session_id}/recalculate",
            {
                "entity_type": "ip",
                "current_regime": "snr",
                "snr_rate": 0.03,
                "vat_mode": "added",
                "include_unknown_b2b_in_deductions": True,
                "regime_overrides": {unknown_id: "our"},
            },
        )
        self.assertEqual(status_recalc, 200)
        upd_report = updated["report"]
        self.assertEqual(upd_report["params"]["entity_type"], "ip")
        self.assertEqual(upd_report["params"]["snr_rate"], 0.03)
        self.assertEqual(upd_report["params"]["vat_mode"], "added")
        self.assertEqual(upd_report["risks"]["art_286"]["unknown_regime_amount_kzt"], 0.0)
        self.assertEqual(upd_report["summary"]["manual_overrides_count"], 1)

        # Пересчёт через tag_overrides и последующий сброс через null
        snr_id = upd_report["risks"]["art_286"]["snr_transaction_ids"][0]
        status_tag, tagged = self._json_request(
            "POST",
            f"/api/sessions/{session_id}/recalculate",
            {"tag_overrides": {snr_id: "b2b_expense_our"}},
        )
        self.assertEqual(status_tag, 200)
        self.assertEqual(tagged["report"]["risks"]["art_286"]["confirmed_snr_amount_kzt"], 0.0)
        # Важно: regime_overrides из предыдущего шага не потерялись при передаче только tag_overrides
        self.assertEqual(tagged["report"]["summary"]["manual_overrides_count"], 2)

        # Сброс tag_overrides через null
        status_reset, reset_res = self._json_request(
            "POST",
            f"/api/sessions/{session_id}/recalculate",
            {"tag_overrides": {snr_id: None}},
        )
        self.assertEqual(status_reset, 200)
        self.assertEqual(reset_res["report"]["risks"]["art_286"]["confirmed_snr_amount_kzt"], 400000.0)

        # Также проверяем загрузку реального .xlsx файла из demo_data
        xlsx_bytes = Path(DEMO_DIR / "demo_too_vat_risk.xlsx").read_bytes()
        xlsx_body, xlsx_ctype = _encode_multipart("file", "uploaded.xlsx", xlsx_bytes)
        status_x, _, raw_x = self._request("POST", "/api/analyze/upload", data=xlsx_body, headers={"Content-Type": xlsx_ctype})
        self.assertEqual(status_x, 200)
        self.assertEqual(json.loads(raw_x.decode("utf-8"))["report"]["source_format"], "xlsx")

    def test_upload_and_recalculate_validation_errors(self) -> None:
        # 422: неподдерживаемое расширение
        bad_ext_body, bad_ext_ct = _encode_multipart("file", "scan.pdf", b"%PDF-1.4")
        st_ext, _, raw_ext = self._request("POST", "/api/analyze/upload", data=bad_ext_body, headers={"Content-Type": bad_ext_ct})
        self.assertEqual(st_ext, 422)
        self.assertIn("формат", json.loads(raw_ext.decode("utf-8"))["error"]["message"].lower())

        # 400: пустой файл
        empty_body, empty_ct = _encode_multipart("file", "empty.csv", b"")
        st_empty, _, _ = self._request("POST", "/api/analyze/upload", data=empty_body, headers={"Content-Type": empty_ct})
        self.assertEqual(st_empty, 400)

        # 422: повреждённый xlsx
        corrupt_body, corrupt_ct = _encode_multipart("file", "broken.xlsx", b"not-a-zip-archive")
        st_corrupt, _, _ = self._request("POST", "/api/analyze/upload", data=corrupt_body, headers={"Content-Type": corrupt_ct})
        self.assertEqual(st_corrupt, 422)

        # 422: пересчёт с недопустимой ставкой СНР и недопустимой категорией
        _, demo_res = self._json_request("POST", "/api/analyze/demo", {"demo_id": "too_vat_risk"})
        sid = demo_res["session_id"]

        st_rate, err_rate = self._json_request("POST", f"/api/sessions/{sid}/recalculate", {"snr_rate": 0.15})
        self.assertEqual(st_rate, 422)
        self.assertEqual(err_rate["error"]["code"], 422)

        st_cat, err_cat = self._json_request(
            "POST",
            f"/api/sessions/{sid}/recalculate",
            {"tag_overrides": {"tx_0001": "invalid_category"}},
        )
        self.assertEqual(st_cat, 422)
        self.assertEqual(err_cat["error"]["code"], 422)

        # 404: несуществующая сессия
        st_no_sess, _ = self._json_request("POST", "/api/sessions/doesnotexist/recalculate", {"entity_type": "ip"})
        self.assertEqual(st_no_sess, 404)

    def test_upload_limit_413_and_session_eviction(self) -> None:
        limited_server = create_server(
            host="127.0.0.1",
            port=0,
            max_upload_bytes=1024,
            max_sessions=2,
            quiet_logs=True,
        )
        limited_thread = threading.Thread(target=limited_server.serve_forever, daemon=True)
        limited_thread.start()
        limited_url = f"http://127.0.0.1:{limited_server.server_address[1]}"

        try:
            # 1. Проверка 413 при превышении лимита 1024 байт
            oversized = b"a" * 2500
            body, ctype = _encode_multipart("file", "big.csv", oversized)
            st_413, _, raw_413 = self._request(
                "POST",
                "/api/analyze/upload",
                data=body,
                headers={"Content-Type": ctype},
                base_url=limited_url,
            )
            self.assertEqual(st_413, 413)
            self.assertEqual(json.loads(raw_413.decode("utf-8"))["error"]["code"], 413)

            # 2. Проверка LRU-вытеснения сессий при max_sessions=2
            _, s1 = self._json_request("POST", "/api/analyze/demo", {"demo_id": "too_vat_risk"}, base_url=limited_url)
            _, s2 = self._json_request("POST", "/api/analyze/demo", {"demo_id": "ip_mobile_transfers"}, base_url=limited_url)
            _, s3 = self._json_request("POST", "/api/analyze/demo", {"demo_id": "b2b_regime_choice"}, base_url=limited_url)

            st_1, _ = self._json_request("GET", f"/api/sessions/{s1['session_id']}", base_url=limited_url)
            st_2, _ = self._json_request("GET", f"/api/sessions/{s2['session_id']}", base_url=limited_url)
            st_3, _ = self._json_request("GET", f"/api/sessions/{s3['session_id']}", base_url=limited_url)
            self.assertEqual(st_1, 404)
            self.assertEqual(st_2, 200)
            self.assertEqual(st_3, 200)
        finally:
            limited_server.shutdown()
            limited_server.server_close()
            limited_thread.join(timeout=3)

    def test_kazakh_lang_in_demos_upload_and_recalculate_preserves_overrides(self) -> None:
        # 1. Список демо-кейсов на казахском языке и 422 на неподдерживаемый lang
        st_demos, demos_kk = self._json_request("GET", "/api/demos?lang=kk")
        self.assertEqual(st_demos, 200)
        self.assertIn("ЖШС", demos_kk["demos"][0]["title"])
        self.assertIn("АЕК", demos_kk["demos"][1]["description"])

        st_bad_lang, err_bad_lang = self._json_request("GET", "/api/demos?lang=en")
        self.assertEqual(st_bad_lang, 422)
        self.assertEqual(err_bad_lang["error"]["code"], 422)

        # 2. Анализ демо на казахском языке (проверяем НДС, алерты, симулятор и календарь)
        st_demo, demo_kk = self._json_request(
            "POST",
            "/api/analyze/demo",
            {"demo_id": "too_vat_risk", "params": {"lang": "kk"}},
        )
        self.assertEqual(st_demo, 200)
        rep_kk = demo_kk["report"]
        self.assertEqual(rep_kk["params"]["lang"], "kk")
        self.assertIn("АЕК", rep_kk["vat_tracker"]["note"])
        self.assertTrue(any("286-бабы" in a["title"] for a in rep_kk["risks"]["alerts"]))
        self.assertTrue(any("АСР" in r["regime_name"] for r in rep_kk["regime_comparison"]))
        cal_codes = {ev["form_code"] for ev in rep_kk["calendar"]}
        self.assertIn("ҚҚС-есеп", cal_codes)
        self.assertIn("Ай сайын", cal_codes)

        # 3. Загрузка казахскоязычного CSV с lang="kk" и проверка переключения языка с сохранением правок
        kz_csv = "\n".join(
            [
                "Күні;Операция түрі;Контрагент;БСН/ЖСН;Кіріс;Шығыс;Төлем мақсаты;Валюта",
                "10.05.2026;Түсім;ЖШС Тапсырыс;180140000222;4000000;;Шот бойынша төлем;теңге",
                "12.05.2026;Шығыс;ЖШС Серіктес;190140000333;;1000000;Тауар жеткізу;KZT",
                "15.05.2026;Шығыс;ЖК Арман;910101300444;;300000;Қызметтер ҚҚС-сыз;KZT",
                "16.05.2026;Шығыс;Cloud;;500;;Жазылым;USD",
            ]
        ).encode("utf-8")
        body, ctype = _encode_multipart(
            "file",
            "kz_upload.csv",
            kz_csv,
            extra_fields={"params": json.dumps({"entity_type": "too", "current_regime": "our_no_vat", "lang": "kk"})},
        )
        st_up, _, raw_up = self._request("POST", "/api/analyze/upload", data=body, headers={"Content-Type": ctype})
        self.assertEqual(st_up, 200)
        up_data = json.loads(raw_up.decode("utf-8"))
        sid = up_data["session_id"]
        self.assertTrue(any("USD" in w and "валютасы" in w for w in up_data["report"]["warnings"]))

        unk_id = up_data["report"]["risks"]["art_286"]["unknown_transaction_ids"][0]
        snr_id = up_data["report"]["risks"]["art_286"]["snr_transaction_ids"][0]

        # Добавляем ручные правки и переключаемся на русский язык
        st_ru, rec_ru = self._json_request(
            "POST",
            f"/api/sessions/{sid}/recalculate",
            {
                "lang": "ru",
                "regime_overrides": {unk_id: "our"},
                "tag_overrides": {snr_id: "b2b_expense_our"},
            },
        )
        self.assertEqual(st_ru, 200)
        self.assertEqual(rec_ru["report"]["params"]["lang"], "ru")
        self.assertEqual(rec_ru["report"]["summary"]["manual_overrides_count"], 2)
        self.assertIn("МРП", rec_ru["report"]["vat_tracker"]["note"])

        # Возвращаемся на казахский — ручные правки обязаны сохраниться
        st_back_kk, rec_kk = self._json_request(
            "POST",
            f"/api/sessions/{sid}/recalculate",
            {"lang": "kk"},
        )
        self.assertEqual(st_back_kk, 200)
        self.assertEqual(rec_kk["report"]["params"]["lang"], "kk")
        self.assertEqual(rec_kk["report"]["summary"]["manual_overrides_count"], 2)
        self.assertEqual(rec_kk["report"]["risks"]["art_286"]["confirmed_snr_amount_kzt"], 0.0)
        self.assertIn("АЕК", rec_kk["report"]["vat_tracker"]["note"])

        # Локализованная ошибка API при lang="kk"
        st_err, err_kk = self._json_request(
            "POST",
            f"/api/sessions/{sid}/recalculate",
            {"lang": "kk", "snr_rate": 0.2},
        )
        self.assertEqual(st_err, 422)
        self.assertIn("АСР", err_kk["error"]["message"])


if __name__ == "__main__":
    unittest.main()
