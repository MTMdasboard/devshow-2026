"""HTTP-сервер и JSON API «НалогРадар 2026» (SalyqRadar) на стандартной библиотеке Python."""

from __future__ import annotations

import argparse
import email.parser
import email.policy
import json
import mimetypes
import os
import threading
import uuid
import xml.etree.ElementTree as ET
import zipfile
from collections import OrderedDict
from dataclasses import dataclass, replace
from datetime import date
from decimal import Decimal, InvalidOperation
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, unquote, urlparse

from salyqradar import AnalysisParams, ParseResult, analyze_statement, parse_statement
from salyqradar.constants import (
    DEFAULT_LANG,
    SNR_DEFAULT_RATE,
    SNR_MAX_RATE,
    SNR_MIN_RATE,
    SUPPORTED_LANGS,
    VALID_CATEGORIES,
    VALID_COUNTERPARTY_REGIMES,
)
from salyqradar.i18n import tr

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEMO_DIR = PROJECT_ROOT / "demo_data"
WEB_DIR = Path(__file__).resolve().parent / "web"

DEFAULT_HOST = "127.0.0.1"
DEFAULT_PORT = 8000
DEFAULT_MAX_UPLOAD_BYTES = 10 * 1024 * 1024  # 10 МБ
DEFAULT_MAX_SESSIONS = 32
_MULTIPART_HEADER_OVERHEAD_BYTES = 65_536
_SOFT_DRAIN_OVER_LIMIT_BYTES = 1_048_576
_ALLOWED_EXTENSIONS = frozenset({".csv", ".xlsx", ".txt"})

_VALID_ENTITY_TYPES = frozenset({"ip", "too"})
_VALID_REGIMES = frozenset({"snr", "our_no_vat", "our_vat"})
_VALID_VAT_MODES = frozenset({"included", "added"})


class APIError(Exception):
    """Структурированная ошибка HTTP API с русскоязычным сообщением."""

    def __init__(self, status_code: int, status: str, message: str) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.status = status
        self.message = message


@dataclass(frozen=True)
class DemoCase:
    """Описание встроенной демонстрационной выписки."""

    demo_id: str
    filename: str
    title: str
    description: str
    source_format: str
    default_params: dict[str, Any]

    def to_public_dict(self, lang: str = DEFAULT_LANG) -> dict[str, Any]:
        """Возвращает публичное описание демо-кейса для GET /api/demos."""
        title = tr(f"demo.{self.demo_id}.title", lang) if lang == "kk" else self.title
        description = tr(f"demo.{self.demo_id}.desc", lang) if lang == "kk" else self.description
        return {
            "id": self.demo_id,
            "filename": self.filename,
            "title": title,
            "description": description,
            "format": self.source_format,
            "default_params": dict(self.default_params),
        }


DEMO_CASES: tuple[DemoCase, ...] = (
    DemoCase(
        demo_id="too_vat_risk",
        filename="demo_too_vat_risk.xlsx",
        title="ТОО «Демо Логистик Сервис» — порог НДС и ст. 286",
        description=(
            "Выписка Halyk (.xlsx) за январь–октябрь 2026: превышение порога 43,25 млн ₸, "
            "дедлайн 5 рабочих дней и потери вычетов по закупкам у поставщиков на СНР."
        ),
        source_format="xlsx",
        default_params={
            "entity_type": "too",
            "current_regime": "our_no_vat",
            "snr_rate": 0.04,
            "vat_mode": "included",
            "include_unknown_b2b_in_deductions": False,
        },
    ),
    DemoCase(
        demo_id="ip_mobile_transfers",
        filename="demo_ip_mobile_transfers.csv",
        title="ИП «Демо Кофейня Самал» — мобильные переводы № 718",
        description=(
            "Выписка Kaspi (.csv) за III квартал 2026: 3 месяца подряд с 100+ отправителями и суммой > 360 МРП, "
            "а также смешение личных расходов на бизнес-счёте."
        ),
        source_format="csv",
        default_params={
            "entity_type": "ip",
            "current_regime": "snr",
            "snr_rate": 0.04,
            "vat_mode": "included",
            "include_unknown_b2b_in_deductions": False,
        },
    ),
    DemoCase(
        demo_id="b2b_regime_choice",
        filename="demo_b2b_regime_choice.txt",
        title="ТОО «Демо B2B Торговля» — выбор режима СНР vs ОУР",
        description=(
            "Выписка 1CClientBankExchange (.txt) за 9 месяцев 2026: прогноз даты пробития порога НДС "
            "и сравнение налоговой нагрузки СНР vs ОУР без НДС vs ОУР с НДС 16%."
        ),
        source_format="1c_txt",
        default_params={
            "entity_type": "too",
            "current_regime": "snr",
            "snr_rate": 0.04,
            "vat_mode": "included",
            "include_unknown_b2b_in_deductions": False,
        },
    ),
)
_DEMO_MAP: dict[str, DemoCase] = {case.demo_id: case for case in DEMO_CASES}


@dataclass
class AnalysisSession:
    """Активная сессия анализа выписки в оперативной памяти."""

    session_id: str
    source_name: str
    demo_id: str | None
    parse_result: ParseResult
    params: AnalysisParams


class SessionStore:
    """Потокобезопасное хранилище активных сессий с LRU-ограничением объёма."""

    def __init__(self, max_sessions: int = DEFAULT_MAX_SESSIONS) -> None:
        if max_sessions < 1:
            raise ValueError("Лимит активных сессий должен быть >= 1.")
        self._max_sessions = max_sessions
        self._lock = threading.Lock()
        self._sessions: OrderedDict[str, AnalysisSession] = OrderedDict()

    @property
    def max_sessions(self) -> int:
        return self._max_sessions

    def count(self) -> int:
        with self._lock:
            return len(self._sessions)

    def create(
        self,
        source_name: str,
        parse_result: ParseResult,
        params: AnalysisParams,
        demo_id: str | None = None,
    ) -> AnalysisSession:
        session_id = uuid.uuid4().hex
        session = AnalysisSession(
            session_id=session_id,
            source_name=source_name,
            demo_id=demo_id,
            parse_result=parse_result,
            params=params,
        )
        with self._lock:
            self._sessions[session_id] = session
            self._sessions.move_to_end(session_id)
            while len(self._sessions) > self._max_sessions:
                self._sessions.popitem(last=False)
        return session

    def get(self, session_id: str) -> AnalysisSession | None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is not None:
                self._sessions.move_to_end(session_id)
            return session

    def update_params(self, session_id: str, params: AnalysisParams) -> AnalysisSession | None:
        with self._lock:
            session = self._sessions.get(session_id)
            if session is None:
                return None
            session.params = params
            self._sessions.move_to_end(session_id)
            return session


def load_dotenv(env_path: Path | None = None) -> None:
    """Читает локальный .env на stdlib без перезаписи уже заданных переменных окружения."""
    target = env_path or (PROJECT_ROOT / ".env")
    if not target.is_file():
        return
    try:
        content = target.read_text(encoding="utf-8")
    except OSError:
        return

    for raw_line in content.splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip()
        if not key:
            continue
        if len(value) >= 2 and ((value[0] == '"' and value[-1] == '"') or (value[0] == "'" and value[-1] == "'")):
            value = value[1:-1]
        os.environ.setdefault(key, value)


def _parse_int_env(name: str, default: int, minimum: int = 1) -> int:
    raw = os.environ.get(name)
    if raw is None or not raw.strip():
        return default
    try:
        parsed = int(raw.strip())
    except ValueError:
        return default
    return parsed if parsed >= minimum else default


def _parse_snr_rate(raw_value: Any, lang: str = DEFAULT_LANG) -> Decimal:
    """Преобразует и проверяет ставку СНР в диапазоне [0.02, 0.06]."""
    if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float, str, Decimal)):
        raise APIError(400, "bad_request", tr("api.err_snr_type", lang))
    try:
        rate = Decimal(str(raw_value).strip())
    except InvalidOperation as exc:
        raise APIError(400, "bad_request", tr("api.err_snr_format", lang)) from exc
    if not rate.is_finite():
        raise APIError(422, "unprocessable_entity", tr("api.err_snr_finite", lang))
    if rate < SNR_MIN_RATE or rate > SNR_MAX_RATE:
        raise APIError(
            422,
            "unprocessable_entity",
            tr("api.err_snr_range", lang, min_rate=SNR_MIN_RATE, max_rate=SNR_MAX_RATE),
        )
    return rate


def _parse_overrides_map(
    raw_value: Any,
    field_name: str,
    allowed_values: frozenset[str],
    value_label: str,
    lang: str = DEFAULT_LANG,
) -> dict[str, str]:
    """Разбирает и валидирует словарь ручных переопределений (null/'' удаляют ключ)."""
    if not isinstance(raw_value, dict):
        raise APIError(400, "bad_request", tr("api.err_overrides_dict", lang, field_name=field_name))
    cleaned: dict[str, str] = {}
    for raw_key, raw_val in raw_value.items():
        if not isinstance(raw_key, str) or not raw_key.strip():
            raise APIError(400, "bad_request", tr("api.err_overrides_key", lang, field_name=field_name))
        if raw_val is None or raw_val == "":
            continue
        if not isinstance(raw_val, str):
            raise APIError(400, "bad_request", tr("api.err_overrides_val_type", lang, field_name=field_name, raw_key=raw_key))
        if raw_val not in allowed_values:
            raise APIError(
                422,
                "unprocessable_entity",
                tr("api.err_overrides_val_invalid", lang, value_label=value_label, raw_val=raw_val, raw_key=raw_key),
            )
        cleaned[raw_key.strip()] = raw_val
    return cleaned


def _resolve_lang_value(raw_lang: Any, fallback_lang: str = DEFAULT_LANG) -> str:
    """Проверяет и нормализует значение поля lang с выбросом APIError при ошибке."""
    if not isinstance(raw_lang, str):
        raise APIError(400, "bad_request", tr("api.err_lang_type", fallback_lang))
    cleaned = raw_lang.strip().lower()
    if cleaned not in SUPPORTED_LANGS:
        raise APIError(422, "unprocessable_entity", tr("api.err_lang_value", fallback_lang))
    return cleaned


def parse_analysis_params(
    payload: Any,
    base: AnalysisParams | None = None,
    lang_hint: str | None = None,
) -> AnalysisParams:
    """Валидирует JSON-параметры расчёта и объединяет их с базовыми значениями."""
    current = base or AnalysisParams()
    default_lang = _resolve_lang_value(lang_hint, current.lang) if lang_hint is not None else current.lang

    if payload is None:
        return replace(current, lang=default_lang) if default_lang != current.lang else current
    if not isinstance(payload, dict):
        raise APIError(400, "bad_request", tr("api.err_params_dict", default_lang))

    lang = default_lang
    if "lang" in payload:
        lang = _resolve_lang_value(payload["lang"], default_lang)

    entity_type = current.entity_type
    if "entity_type" in payload:
        raw_entity = payload["entity_type"]
        if not isinstance(raw_entity, str):
            raise APIError(400, "bad_request", tr("api.err_entity_type_str", lang))
        if raw_entity not in _VALID_ENTITY_TYPES:
            raise APIError(422, "unprocessable_entity", tr("api.err_entity_type_val", lang))
        entity_type = raw_entity  # type: ignore[assignment]

    current_regime = current.current_regime
    if "current_regime" in payload:
        raw_regime = payload["current_regime"]
        if not isinstance(raw_regime, str):
            raise APIError(400, "bad_request", tr("api.err_current_regime_str", lang))
        if raw_regime not in _VALID_REGIMES:
            raise APIError(422, "unprocessable_entity", tr("api.err_current_regime_val", lang))
        current_regime = raw_regime  # type: ignore[assignment]

    snr_rate = current.snr_rate
    if "snr_rate" in payload:
        snr_rate = _parse_snr_rate(payload["snr_rate"], lang=lang)

    vat_mode = current.vat_mode
    if "vat_mode" in payload:
        raw_vat = payload["vat_mode"]
        if not isinstance(raw_vat, str):
            raise APIError(400, "bad_request", tr("api.err_vat_mode_str", lang))
        if raw_vat not in _VALID_VAT_MODES:
            raise APIError(422, "unprocessable_entity", tr("api.err_vat_mode_val", lang))
        vat_mode = raw_vat  # type: ignore[assignment]

    include_unknown = current.include_unknown_b2b_in_deductions
    if "include_unknown_b2b_in_deductions" in payload:
        raw_flag = payload["include_unknown_b2b_in_deductions"]
        if not isinstance(raw_flag, bool):
            raise APIError(400, "bad_request", tr("api.err_include_unknown_bool", lang))
        include_unknown = raw_flag

    reference_date = current.reference_date
    if "reference_date" in payload:
        raw_date = payload["reference_date"]
        if raw_date is None or raw_date == "":
            reference_date = None
        elif isinstance(raw_date, str):
            try:
                reference_date = date.fromisoformat(raw_date.strip())
            except ValueError as exc:
                raise APIError(422, "unprocessable_entity", tr("api.err_ref_date_format", lang)) from exc
        else:
            raise APIError(400, "bad_request", tr("api.err_ref_date_type", lang))

    tag_overrides = dict(current.tag_overrides)
    if "tag_overrides" in payload:
        tag_overrides = _parse_overrides_map(
            payload["tag_overrides"],
            "tag_overrides",
            VALID_CATEGORIES,
            tr("api.label_category", lang),
            lang=lang,
        )

    regime_overrides = dict(current.regime_overrides)
    if "regime_overrides" in payload:
        regime_overrides = _parse_overrides_map(
            payload["regime_overrides"],
            "regime_overrides",
            VALID_COUNTERPARTY_REGIMES,
            tr("api.label_regime", lang),
            lang=lang,
        )

    return replace(
        current,
        entity_type=entity_type,
        current_regime=current_regime,
        snr_rate=snr_rate,
        reference_date=reference_date,
        vat_mode=vat_mode,
        include_unknown_b2b_in_deductions=include_unknown,
        tag_overrides=tag_overrides,
        regime_overrides=regime_overrides,
        lang=lang,  # type: ignore[arg-type]
    )


def _build_session_response(session: AnalysisSession) -> dict[str, Any]:
    """Запускает налоговый движок по кешированному ParseResult и формирует JSON-ответ."""
    try:
        report = analyze_statement(session.parse_result, params=session.params)
    except ValueError as exc:
        raise APIError(422, "unprocessable_entity", str(exc)) from exc

    return {
        "session_id": session.session_id,
        "source_name": session.source_name,
        "demo_id": session.demo_id,
        "report": report.to_dict(),
    }


def _parse_multipart_form(
    content_type: str,
    body: bytes,
    lang: str = DEFAULT_LANG,
) -> tuple[str | None, bytes | None, str | None]:
    """Разбирает multipart/form-data через email.parser.BytesParser (совместимо с Python 3.10–3.14)."""
    if not content_type.lower().startswith("multipart/form-data"):
        raise APIError(400, "bad_request", tr("api.err_multipart_expected", lang))

    raw_message = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1", errors="ignore") + body
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw_message)
    if not msg.is_multipart():
        raise APIError(400, "bad_request", tr("api.err_multipart_invalid", lang))

    filename: str | None = None
    file_bytes: bytes | None = None
    params_text: str | None = None

    for part in msg.iter_parts():
        field_name = part.get_param("name", header="content-disposition")
        if field_name == "file" and file_bytes is None:
            raw_fname = part.get_filename()
            filename = Path(raw_fname).name if raw_fname else "statement.csv"
            payload = part.get_payload(decode=True)
            if payload is None:
                raw_text = part.get_payload()
                payload = raw_text.encode("utf-8") if isinstance(raw_text, str) else b""
            file_bytes = payload
        elif field_name == "params" and params_text is None:
            payload = part.get_payload(decode=True)
            if payload is not None:
                params_text = payload.decode("utf-8", errors="replace")
            else:
                raw_text = part.get_payload()
                params_text = raw_text if isinstance(raw_text, str) else ""

    return filename, file_bytes, params_text


class SalyqRadarHTTPServer(ThreadingHTTPServer):
    """Многопоточный HTTP-сервер с привязкой к хранилищу сессий и настройкам лимитов."""

    daemon_threads = True
    allow_reuse_address = True

    def __init__(
        self,
        server_address: tuple[str, int],
        session_store: SessionStore | None = None,
        max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
        demo_dir: Path = DEMO_DIR,
        web_dir: Path = WEB_DIR,
        quiet_logs: bool = False,
    ) -> None:
        self.session_store = session_store or SessionStore()
        self.max_upload_bytes = max_upload_bytes
        self.demo_dir = demo_dir
        self.web_dir = web_dir
        self.quiet_logs = quiet_logs
        super().__init__(server_address, SalyqRadarRequestHandler)


class SalyqRadarRequestHandler(BaseHTTPRequestHandler):
    """Обработчик статики веб-дашборда и JSON API «НалогРадар 2026»."""

    protocol_version = "HTTP/1.0"

    @property
    def app_server(self) -> SalyqRadarHTTPServer:
        return self.server  # type: ignore[return-value]

    def log_message(self, format: str, *args: Any) -> None:
        if not self.app_server.quiet_logs:
            super().log_message(format, *args)

    def _send_bytes(self, status_code: int, content_type: str, body: bytes) -> None:
        self.send_response(status_code)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.end_headers()
        self.wfile.write(body)

    def _send_json(self, status_code: int, payload: dict[str, Any]) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self._send_bytes(status_code, "application/json; charset=utf-8", body)

    def _send_error_json(self, err: APIError) -> None:
        self._send_json(
            err.status_code,
            {
                "error": {
                    "code": err.status_code,
                    "status": err.status,
                    "message": err.message,
                }
            },
        )

    def _get_query_lang(self, strict: bool = True) -> str:
        query = parse_qs(urlparse(self.path).query, keep_blank_values=True)
        if "lang" not in query or not query["lang"]:
            return DEFAULT_LANG
        raw_lang = query["lang"][0]
        if not strict:
            return raw_lang.strip().lower() if raw_lang.strip().lower() in SUPPORTED_LANGS else DEFAULT_LANG
        return _resolve_lang_value(raw_lang, DEFAULT_LANG)

    def _read_body_bytes(self, max_allowed_bytes: int, lang: str = DEFAULT_LANG) -> bytes:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            raise APIError(400, "bad_request", tr("api.err_content_length_missing", lang))
        try:
            content_length = int(raw_len.strip())
        except ValueError as exc:
            raise APIError(400, "bad_request", tr("api.err_content_length_invalid", lang)) from exc
        if content_length < 0:
            raise APIError(400, "bad_request", tr("api.err_content_length_negative", lang))

        if content_length > max_allowed_bytes:
            # Дочитываем умеренное превышение, чтобы клиент корректно получил JSON-ответ 413
            if content_length <= max_allowed_bytes + _SOFT_DRAIN_OVER_LIMIT_BYTES:
                remaining = content_length
                while remaining > 0:
                    chunk = self.rfile.read(min(65_536, remaining))
                    if not chunk:
                        break
                    remaining -= len(chunk)
            limit_mb = self.app_server.max_upload_bytes / (1024 * 1024)
            raise APIError(
                413,
                "payload_too_large",
                tr("api.err_payload_too_large", lang, limit_mb=f"{limit_mb:.2f}"),
            )

        return self.rfile.read(content_length)

    def _read_json_body(self, lang: str = DEFAULT_LANG) -> dict[str, Any]:
        body = self._read_body_bytes(max_allowed_bytes=1_048_576, lang=lang)
        if not body.strip():
            return {}
        try:
            parsed = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise APIError(400, "bad_request", tr("api.err_json_utf8", lang)) from exc
        if not isinstance(parsed, dict):
            raise APIError(400, "bad_request", tr("api.err_json_object", lang))
        return parsed

    def _serve_static_file(self, rel_path: str, lang: str = DEFAULT_LANG) -> None:
        web_root = self.app_server.web_dir.resolve()
        clean_rel = unquote(rel_path).lstrip("/")
        if not clean_rel or "\\" in clean_rel:
            raise APIError(404, "not_found", tr("api.err_static_not_found", lang))
        candidate = (web_root / clean_rel).resolve()
        try:
            is_inside = candidate.is_relative_to(web_root)
        except AttributeError:
            is_inside = str(candidate).startswith(str(web_root))

        if not is_inside or not candidate.is_file():
            raise APIError(404, "not_found", tr("api.err_web_file_not_found", lang))

        mime_type, _ = mimetypes.guess_type(str(candidate))
        if candidate.suffix == ".css":
            content_type = "text/css; charset=utf-8"
        elif candidate.suffix == ".js":
            content_type = "application/javascript; charset=utf-8"
        elif candidate.suffix == ".html":
            content_type = "text/html; charset=utf-8"
        else:
            content_type = mime_type or "application/octet-stream"

        self._send_bytes(HTTPStatus.OK, content_type, candidate.read_bytes())

    def do_GET(self) -> None:
        parsed_url = urlparse(self.path)
        path = parsed_url.path
        try:
            if path == "/":
                self._serve_static_file("index.html")
                return
            if path.startswith("/static/"):
                self._serve_static_file(path[len("/static/") :])
                return
            if path == "/api/health":
                lang = self._get_query_lang(strict=True)
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": tr("api.service_name", lang),
                        "version": "0.2.0",
                        "active_sessions": self.app_server.session_store.count(),
                        "max_sessions": self.app_server.session_store.max_sessions,
                        "max_upload_bytes": self.app_server.max_upload_bytes,
                    },
                )
                return
            if path == "/api/demos":
                lang = self._get_query_lang(strict=True)
                demos = [
                    case.to_public_dict(lang=lang)
                    for case in DEMO_CASES
                    if (self.app_server.demo_dir / case.filename).is_file()
                ]
                self._send_json(HTTPStatus.OK, {"demos": demos})
                return
            if path.startswith("/api/sessions/"):
                parts = path.strip("/").split("/")
                if len(parts) == 3 and parts[0] == "api" and parts[1] == "sessions":
                    query_has_lang = "lang" in parse_qs(parsed_url.query, keep_blank_values=True)
                    lang = self._get_query_lang(strict=True) if query_has_lang else DEFAULT_LANG
                    session_id = parts[2]
                    session = self.app_server.session_store.get(session_id)
                    if session is None:
                        raise APIError(404, "not_found", tr("api.err_session_not_found", lang))
                    if query_has_lang and lang != session.params.lang:
                        view_session = AnalysisSession(
                            session_id=session.session_id,
                            source_name=session.source_name,
                            demo_id=session.demo_id,
                            parse_result=session.parse_result,
                            params=replace(session.params, lang=lang),  # type: ignore[arg-type]
                        )
                        self._send_json(HTTPStatus.OK, _build_session_response(view_session))
                    else:
                        self._send_json(HTTPStatus.OK, _build_session_response(session))
                    return
            lang = self._get_query_lang(strict=False)
            raise APIError(404, "not_found", tr("api.err_route_not_found", lang))
        except APIError as err:
            self._send_error_json(err)
        except Exception:
            lang = self._get_query_lang(strict=False)
            self._send_error_json(APIError(500, "internal_error", tr("api.err_internal_get", lang)))

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        try:
            if path == "/api/analyze/demo":
                self._handle_analyze_demo()
                return
            if path == "/api/analyze/upload":
                self._handle_analyze_upload()
                return
            if path.startswith("/api/sessions/") and path.endswith("/recalculate"):
                parts = path.strip("/").split("/")
                if len(parts) == 4 and parts[0] == "api" and parts[1] == "sessions" and parts[3] == "recalculate":
                    self._handle_recalculate(parts[2])
                    return
            lang = self._get_query_lang(strict=False)
            raise APIError(404, "not_found", tr("api.err_api_route_not_found", lang))
        except APIError as err:
            self._send_error_json(err)
        except Exception:
            lang = self._get_query_lang(strict=False)
            self._send_error_json(APIError(500, "internal_error", tr("api.err_internal_post", lang)))

    def _handle_analyze_demo(self) -> None:
        query_lang = self._get_query_lang(strict=True)
        payload = self._read_json_body(lang=query_lang)
        top_lang = payload.get("lang")
        lang_hint = _resolve_lang_value(top_lang, query_lang) if top_lang is not None else query_lang

        params_payload = payload.get("params")
        # Сначала валидируем params, чтобы определить язык ошибок для demo_id
        lang = lang_hint
        if isinstance(params_payload, dict) and "lang" in params_payload:
            lang = _resolve_lang_value(params_payload["lang"], lang_hint)

        demo_id = payload.get("demo_id")
        if not isinstance(demo_id, str) or not demo_id.strip():
            raise APIError(400, "bad_request", tr("api.err_demo_id_missing", lang))

        case = _DEMO_MAP.get(demo_id.strip())
        if case is None:
            raise APIError(404, "not_found", tr("api.err_demo_not_found", lang, demo_id=demo_id))

        demo_file = self.app_server.demo_dir / case.filename
        if not demo_file.is_file():
            raise APIError(404, "not_found", tr("api.err_demo_file_missing", lang, filename=case.filename))

        default_params = parse_analysis_params(case.default_params, lang_hint=lang_hint)
        params = (
            parse_analysis_params(params_payload, base=default_params, lang_hint=lang_hint)
            if params_payload is not None
            else default_params
        )

        try:
            parse_result = parse_statement(demo_file)
        except (ValueError, ET.ParseError, zipfile.BadZipFile, UnicodeError) as exc:
            raise APIError(422, "unprocessable_entity", tr("api.err_demo_parse", params.lang, exc=exc)) from exc

        session = self.app_server.session_store.create(
            source_name=case.filename,
            parse_result=parse_result,
            params=params,
            demo_id=case.demo_id,
        )
        self._send_json(HTTPStatus.OK, _build_session_response(session))

    def _handle_analyze_upload(self) -> None:
        query_lang = self._get_query_lang(strict=True)
        content_type = self.headers.get("Content-Type", "")
        max_body = self.app_server.max_upload_bytes + _MULTIPART_HEADER_OVERHEAD_BYTES
        body = self._read_body_bytes(max_allowed_bytes=max_body, lang=query_lang)

        filename, file_bytes, params_text = _parse_multipart_form(content_type, body, lang=query_lang)

        params_payload: Any = None
        effective_lang = query_lang
        if params_text is not None and params_text.strip():
            try:
                params_payload = json.loads(params_text)
            except json.JSONDecodeError as exc:
                raise APIError(400, "bad_request", tr("api.err_params_json", query_lang)) from exc
            if isinstance(params_payload, dict) and "lang" in params_payload:
                effective_lang = _resolve_lang_value(params_payload["lang"], query_lang)

        if file_bytes is None or filename is None:
            raise APIError(400, "bad_request", tr("api.err_file_missing", effective_lang))
        if len(file_bytes) == 0:
            raise APIError(400, "bad_request", tr("api.err_file_empty", effective_lang))
        if len(file_bytes) > self.app_server.max_upload_bytes:
            limit_mb = self.app_server.max_upload_bytes / (1024 * 1024)
            raise APIError(
                413,
                "payload_too_large",
                tr("api.err_payload_too_large", effective_lang, limit_mb=f"{limit_mb:.2f}"),
            )

        ext = Path(filename).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise APIError(422, "unprocessable_entity", tr("api.err_unsupported_ext", effective_lang))

        params = parse_analysis_params(params_payload, lang_hint=query_lang)

        try:
            parse_result = parse_statement(file_bytes, filename=filename)
        except (ValueError, ET.ParseError, zipfile.BadZipFile, UnicodeError) as exc:
            raise APIError(422, "unprocessable_entity", tr("api.err_upload_parse", params.lang, exc=exc)) from exc

        if not parse_result.transactions:
            raise APIError(422, "unprocessable_entity", tr("api.err_no_transactions", params.lang))

        session = self.app_server.session_store.create(
            source_name=filename,
            parse_result=parse_result,
            params=params,
            demo_id=None,
        )
        self._send_json(HTTPStatus.OK, _build_session_response(session))

    def _handle_recalculate(self, session_id: str) -> None:
        query_has_lang = "lang" in parse_qs(urlparse(self.path).query, keep_blank_values=True)
        query_lang = self._get_query_lang(strict=True) if query_has_lang else None

        session = self.app_server.session_store.get(session_id)
        if session is None:
            err_lang = query_lang or DEFAULT_LANG
            raise APIError(404, "not_found", tr("api.err_session_not_found", err_lang))

        read_lang = query_lang or session.params.lang
        payload = self._read_json_body(lang=read_lang)
        params_source = payload.get("params") if isinstance(payload.get("params"), dict) else payload
        top_lang = payload.get("lang") if "params" in payload else None
        lang_hint = _resolve_lang_value(top_lang, read_lang) if top_lang is not None else query_lang
        updated_params = parse_analysis_params(params_source, base=session.params, lang_hint=lang_hint)

        # Проверяем расчёт до фиксации новых параметров в сессии
        preview_session = AnalysisSession(
            session_id=session.session_id,
            source_name=session.source_name,
            demo_id=session.demo_id,
            parse_result=session.parse_result,
            params=updated_params,
        )
        response_data = _build_session_response(preview_session)
        self.app_server.session_store.update_params(session_id, updated_params)
        self._send_json(HTTPStatus.OK, response_data)


def create_server(
    host: str = DEFAULT_HOST,
    port: int = DEFAULT_PORT,
    max_upload_bytes: int = DEFAULT_MAX_UPLOAD_BYTES,
    max_sessions: int = DEFAULT_MAX_SESSIONS,
    quiet_logs: bool = False,
) -> SalyqRadarHTTPServer:
    """Создаёт настроенный экземпляр HTTP-сервера «НалогРадар 2026»."""
    store = SessionStore(max_sessions=max_sessions)
    return SalyqRadarHTTPServer(
        (host, port),
        session_store=store,
        max_upload_bytes=max_upload_bytes,
        quiet_logs=quiet_logs,
    )


def main(argv: list[str] | None = None) -> None:
    """Точка входа CLI для запуска локального веб-сервера «НалогРадар 2026»."""
    load_dotenv()

    env_host = os.environ.get("SALYQRADAR_HOST", DEFAULT_HOST).strip() or DEFAULT_HOST
    env_port = _parse_int_env("SALYQRADAR_PORT", DEFAULT_PORT, minimum=0)
    env_max_upload = _parse_int_env("SALYQRADAR_MAX_UPLOAD_BYTES", DEFAULT_MAX_UPLOAD_BYTES, minimum=1024)
    env_max_sessions = _parse_int_env("SALYQRADAR_MAX_SESSIONS", DEFAULT_MAX_SESSIONS, minimum=1)

    parser = argparse.ArgumentParser(description="Запуск веб-сервера «НалогРадар 2026» (SalyqRadar)")
    parser.add_argument("--host", default=env_host, help=f"Адрес прослушивания (по умолчанию {env_host})")
    parser.add_argument("--port", type=int, default=env_port, help=f"Порт сервера (по умолчанию {env_port})")
    args = parser.parse_args(argv)

    server = create_server(
        host=args.host,
        port=args.port,
        max_upload_bytes=env_max_upload,
        max_sessions=env_max_sessions,
    )
    bound_host, bound_port = server.server_address[:2]
    print(f"НалогРадар 2026 (SalyqRadar) запущен: http://{bound_host}:{bound_port}")
    print("Нажмите Ctrl+C для остановки сервера.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nСервер остановлен.")
    finally:
        server.server_close()


__all__ = [
    "APIError",
    "DEMO_CASES",
    "SalyqRadarHTTPServer",
    "SalyqRadarRequestHandler",
    "SessionStore",
    "create_server",
    "load_dotenv",
    "main",
    "parse_analysis_params",
]
