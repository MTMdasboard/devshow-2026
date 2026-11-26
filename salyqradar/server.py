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
from urllib.parse import unquote, urlparse

from salyqradar import AnalysisParams, ParseResult, analyze_statement, parse_statement
from salyqradar.constants import (
    SNR_DEFAULT_RATE,
    SNR_MAX_RATE,
    SNR_MIN_RATE,
    VALID_CATEGORIES,
    VALID_COUNTERPARTY_REGIMES,
)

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

    def to_public_dict(self) -> dict[str, Any]:
        """Возвращает публичное описание демо-кейса для GET /api/demos."""
        return {
            "id": self.demo_id,
            "filename": self.filename,
            "title": self.title,
            "description": self.description,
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


def _parse_snr_rate(raw_value: Any) -> Decimal:
    """Преобразует и проверяет ставку СНР в диапазоне [0.02, 0.06]."""
    if isinstance(raw_value, bool) or not isinstance(raw_value, (int, float, str, Decimal)):
        raise APIError(400, "bad_request", "Поле snr_rate должно быть числом от 0.02 до 0.06.")
    try:
        rate = Decimal(str(raw_value).strip())
    except InvalidOperation as exc:
        raise APIError(400, "bad_request", "Некорректный числовой формат поля snr_rate.") from exc
    if not rate.is_finite():
        raise APIError(422, "unprocessable_entity", "Ставка СНР должна быть конечным числом.")
    if rate < SNR_MIN_RATE or rate > SNR_MAX_RATE:
        raise APIError(
            422,
            "unprocessable_entity",
            f"Ставка СНР должна быть в диапазоне от {SNR_MIN_RATE} (2%) до {SNR_MAX_RATE} (6%).",
        )
    return rate


def _parse_overrides_map(
    raw_value: Any,
    field_name: str,
    allowed_values: frozenset[str],
    value_label: str,
) -> dict[str, str]:
    """Разбирает и валидирует словарь ручных переопределений (null/'' удаляют ключ)."""
    if not isinstance(raw_value, dict):
        raise APIError(400, "bad_request", f"Поле {field_name} должно быть JSON-объектом.")
    cleaned: dict[str, str] = {}
    for raw_key, raw_val in raw_value.items():
        if not isinstance(raw_key, str) or not raw_key.strip():
            raise APIError(400, "bad_request", f"Ключи в {field_name} должны быть непустыми строками.")
        if raw_val is None or raw_val == "":
            continue
        if not isinstance(raw_val, str):
            raise APIError(400, "bad_request", f"Значение в {field_name} для '{raw_key}' должно быть строкой.")
        if raw_val not in allowed_values:
            raise APIError(
                422,
                "unprocessable_entity",
                f"Недопустимое значение {value_label} '{raw_val}' для '{raw_key}'.",
            )
        cleaned[raw_key.strip()] = raw_val
    return cleaned


def parse_analysis_params(
    payload: Any,
    base: AnalysisParams | None = None,
) -> AnalysisParams:
    """Валидирует JSON-параметры расчёта и объединяет их с базовыми значениями."""
    if payload is None:
        return base or AnalysisParams()
    if not isinstance(payload, dict):
        raise APIError(400, "bad_request", "Параметры расчёта (params) должны быть JSON-объектом.")

    current = base or AnalysisParams()

    entity_type = current.entity_type
    if "entity_type" in payload:
        raw_entity = payload["entity_type"]
        if not isinstance(raw_entity, str):
            raise APIError(400, "bad_request", "Поле entity_type должно быть строкой ('ip' или 'too').")
        if raw_entity not in _VALID_ENTITY_TYPES:
            raise APIError(422, "unprocessable_entity", "Допустимые значения entity_type: 'ip' или 'too'.")
        entity_type = raw_entity  # type: ignore[assignment]

    current_regime = current.current_regime
    if "current_regime" in payload:
        raw_regime = payload["current_regime"]
        if not isinstance(raw_regime, str):
            raise APIError(400, "bad_request", "Поле current_regime должно быть строкой.")
        if raw_regime not in _VALID_REGIMES:
            raise APIError(
                422,
                "unprocessable_entity",
                "Допустимые значения current_regime: 'snr', 'our_no_vat', 'our_vat'.",
            )
        current_regime = raw_regime  # type: ignore[assignment]

    snr_rate = current.snr_rate
    if "snr_rate" in payload:
        snr_rate = _parse_snr_rate(payload["snr_rate"])

    vat_mode = current.vat_mode
    if "vat_mode" in payload:
        raw_vat = payload["vat_mode"]
        if not isinstance(raw_vat, str):
            raise APIError(400, "bad_request", "Поле vat_mode должно быть строкой ('included' или 'added').")
        if raw_vat not in _VALID_VAT_MODES:
            raise APIError(422, "unprocessable_entity", "Допустимые значения vat_mode: 'included' или 'added'.")
        vat_mode = raw_vat  # type: ignore[assignment]

    include_unknown = current.include_unknown_b2b_in_deductions
    if "include_unknown_b2b_in_deductions" in payload:
        raw_flag = payload["include_unknown_b2b_in_deductions"]
        if not isinstance(raw_flag, bool):
            raise APIError(400, "bad_request", "Поле include_unknown_b2b_in_deductions должно быть boolean.")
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
                raise APIError(
                    422,
                    "unprocessable_entity",
                    "Поле reference_date должно быть датой в формате ГГГГ-ММ-ДД.",
                ) from exc
        else:
            raise APIError(400, "bad_request", "Поле reference_date должно быть строкой ГГГГ-ММ-ДД или null.")

    tag_overrides = dict(current.tag_overrides)
    if "tag_overrides" in payload:
        tag_overrides = _parse_overrides_map(
            payload["tag_overrides"],
            "tag_overrides",
            VALID_CATEGORIES,
            "категории",
        )

    regime_overrides = dict(current.regime_overrides)
    if "regime_overrides" in payload:
        regime_overrides = _parse_overrides_map(
            payload["regime_overrides"],
            "regime_overrides",
            VALID_COUNTERPARTY_REGIMES,
            "режима контрагента",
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


def _parse_multipart_form(content_type: str, body: bytes) -> tuple[str | None, bytes | None, str | None]:
    """Разбирает multipart/form-data через email.parser.BytesParser (совместимо с Python 3.10–3.14)."""
    if not content_type.lower().startswith("multipart/form-data"):
        raise APIError(
            400,
            "bad_request",
            "Ожидается запрос формата multipart/form-data с файлом выписки в поле 'file'.",
        )

    raw_message = f"Content-Type: {content_type}\r\nMIME-Version: 1.0\r\n\r\n".encode("latin-1", errors="ignore") + body
    msg = email.parser.BytesParser(policy=email.policy.default).parsebytes(raw_message)
    if not msg.is_multipart():
        raise APIError(400, "bad_request", "Некорректная структура multipart/form-data запроса.")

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

    def _read_body_bytes(self, max_allowed_bytes: int) -> bytes:
        raw_len = self.headers.get("Content-Length")
        if raw_len is None:
            raise APIError(400, "bad_request", "Отсутствует обязательный заголовок Content-Length.")
        try:
            content_length = int(raw_len.strip())
        except ValueError as exc:
            raise APIError(400, "bad_request", "Некорректное значение заголовка Content-Length.") from exc
        if content_length < 0:
            raise APIError(400, "bad_request", "Отрицательный размер тела запроса не допускается.")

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
                f"Размер загружаемого файла превышает допустимый предел ({limit_mb:.2f} МБ).",
            )

        return self.rfile.read(content_length)

    def _read_json_body(self) -> dict[str, Any]:
        body = self._read_body_bytes(max_allowed_bytes=1_048_576)
        if not body.strip():
            return {}
        try:
            parsed = json.loads(body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as exc:
            raise APIError(400, "bad_request", "Тело запроса должно содержать корректный JSON в кодировке UTF-8.") from exc
        if not isinstance(parsed, dict):
            raise APIError(400, "bad_request", "Корневой элемент JSON-запроса должен быть объектом.")
        return parsed

    def _serve_static_file(self, rel_path: str) -> None:
        web_root = self.app_server.web_dir.resolve()
        clean_rel = unquote(rel_path).lstrip("/")
        if not clean_rel or "\\" in clean_rel:
            raise APIError(404, "not_found", "Статический файл не найден.")
        candidate = (web_root / clean_rel).resolve()
        try:
            is_inside = candidate.is_relative_to(web_root)
        except AttributeError:
            is_inside = str(candidate).startswith(str(web_root))

        if not is_inside or not candidate.is_file():
            raise APIError(404, "not_found", "Запрашиваемый файл веб-интерфейса не найден.")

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
        path = urlparse(self.path).path
        try:
            if path == "/":
                self._serve_static_file("index.html")
                return
            if path.startswith("/static/"):
                self._serve_static_file(path[len("/static/") :])
                return
            if path == "/api/health":
                self._send_json(
                    HTTPStatus.OK,
                    {
                        "status": "ok",
                        "service": "НалогРадар 2026 (SalyqRadar)",
                        "version": "0.2.0",
                        "active_sessions": self.app_server.session_store.count(),
                        "max_sessions": self.app_server.session_store.max_sessions,
                        "max_upload_bytes": self.app_server.max_upload_bytes,
                    },
                )
                return
            if path == "/api/demos":
                demos = [
                    case.to_public_dict()
                    for case in DEMO_CASES
                    if (self.app_server.demo_dir / case.filename).is_file()
                ]
                self._send_json(HTTPStatus.OK, {"demos": demos})
                return
            if path.startswith("/api/sessions/"):
                parts = path.strip("/").split("/")
                if len(parts) == 3 and parts[0] == "api" and parts[1] == "sessions":
                    session_id = parts[2]
                    session = self.app_server.session_store.get(session_id)
                    if session is None:
                        raise APIError(404, "not_found", "Сессия анализа не найдена или была удалена по лимиту памяти.")
                    self._send_json(HTTPStatus.OK, _build_session_response(session))
                    return
            raise APIError(404, "not_found", "Запрошенный маршрут не найден.")
        except APIError as err:
            self._send_error_json(err)
        except Exception:
            self._send_error_json(APIError(500, "internal_error", "Внутренняя ошибка сервера при обработке запроса."))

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
            raise APIError(404, "not_found", "Запрошенный маршрут API не найден.")
        except APIError as err:
            self._send_error_json(err)
        except Exception:
            self._send_error_json(APIError(500, "internal_error", "Внутренняя ошибка сервера при расчёте отчёта."))

    def _handle_analyze_demo(self) -> None:
        payload = self._read_json_body()
        demo_id = payload.get("demo_id")
        if not isinstance(demo_id, str) or not demo_id.strip():
            raise APIError(400, "bad_request", "Не указан обязательный строковый параметр demo_id.")

        case = _DEMO_MAP.get(demo_id.strip())
        if case is None:
            raise APIError(404, "not_found", f"Демо-выписка '{demo_id}' не найдена.")

        demo_file = self.app_server.demo_dir / case.filename
        if not demo_file.is_file():
            raise APIError(404, "not_found", f"Файл демо-выписки '{case.filename}' отсутствует на сервере.")

        default_params = parse_analysis_params(case.default_params)
        params_payload = payload.get("params")
        params = parse_analysis_params(params_payload, base=default_params) if params_payload is not None else default_params

        try:
            parse_result = parse_statement(demo_file)
        except (ValueError, ET.ParseError, zipfile.BadZipFile, UnicodeError) as exc:
            raise APIError(422, "unprocessable_entity", f"Не удалось разобрать демо-выписку: {exc}") from exc

        session = self.app_server.session_store.create(
            source_name=case.filename,
            parse_result=parse_result,
            params=params,
            demo_id=case.demo_id,
        )
        self._send_json(HTTPStatus.OK, _build_session_response(session))

    def _handle_analyze_upload(self) -> None:
        content_type = self.headers.get("Content-Type", "")
        max_body = self.app_server.max_upload_bytes + _MULTIPART_HEADER_OVERHEAD_BYTES
        body = self._read_body_bytes(max_allowed_bytes=max_body)

        filename, file_bytes, params_text = _parse_multipart_form(content_type, body)
        if file_bytes is None or filename is None:
            raise APIError(400, "bad_request", "В запросе отсутствует файл выписки (поле 'file').")
        if len(file_bytes) == 0:
            raise APIError(400, "bad_request", "Загруженный файл пустой (0 байт).")
        if len(file_bytes) > self.app_server.max_upload_bytes:
            limit_mb = self.app_server.max_upload_bytes / (1024 * 1024)
            raise APIError(
                413,
                "payload_too_large",
                f"Размер загружаемого файла превышает допустимый предел ({limit_mb:.2f} МБ).",
            )

        ext = Path(filename).suffix.lower()
        if ext not in _ALLOWED_EXTENSIONS:
            raise APIError(
                422,
                "unprocessable_entity",
                "Неподдерживаемый формат файла. Допустимы только .csv, .xlsx или .txt (1CClientBankExchange).",
            )

        params_payload: Any = None
        if params_text is not None and params_text.strip():
            try:
                params_payload = json.loads(params_text)
            except json.JSONDecodeError as exc:
                raise APIError(400, "bad_request", "Поле 'params' содержит некорректный JSON.") from exc
        params = parse_analysis_params(params_payload)

        try:
            parse_result = parse_statement(file_bytes, filename=filename)
        except (ValueError, ET.ParseError, zipfile.BadZipFile, UnicodeError) as exc:
            raise APIError(422, "unprocessable_entity", f"Ошибка разбора выписки: {exc}") from exc

        if not parse_result.transactions:
            raise APIError(
                422,
                "unprocessable_entity",
                "В загруженной выписке не найдено ни одной финансовой операции. Проверьте формат таблицы.",
            )

        session = self.app_server.session_store.create(
            source_name=filename,
            parse_result=parse_result,
            params=params,
            demo_id=None,
        )
        self._send_json(HTTPStatus.OK, _build_session_response(session))

    def _handle_recalculate(self, session_id: str) -> None:
        session = self.app_server.session_store.get(session_id)
        if session is None:
            raise APIError(404, "not_found", "Сессия анализа не найдена или была удалена по лимиту памяти.")

        payload = self._read_json_body()
        params_source = payload.get("params") if isinstance(payload.get("params"), dict) else payload
        updated_params = parse_analysis_params(params_source, base=session.params)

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
