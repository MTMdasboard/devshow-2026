"use strict";

// Справочники категорий и режимов контрагентов (синхронизированы с salyqradar/constants.py)
const CATEGORY_OPTIONS = [
  { value: "business_income", label: "Выручка / бизнес-поступление" },
  { value: "mobile_p2p_income", label: "Мобильный перевод (P2P)" },
  { value: "refund_income", label: "Возврат от поставщика" },
  { value: "own_transfer", label: "Перевод между своими счетами" },
  { value: "b2b_expense_our", label: "B2B-расход (поставщик ОУР)" },
  { value: "b2b_expense_snr", label: "B2B-расход (поставщик СНР, ст. 286)" },
  { value: "b2b_expense_unknown", label: "B2B-расход (режим не подтверждён)" },
  { value: "payroll_tax_expense", label: "Зарплата, налоги и соцплатежи" },
  { value: "personal_expense", label: "Личные расходы" },
  { value: "refund_expense", label: "Возврат оплаты покупателю" },
  { value: "bank_fee", label: "Комиссия банка / РКО" },
  { value: "other_expense", label: "Прочие расходы" },
];

const REGIME_OPTIONS = [
  { value: "our", label: "ОУР (вычет разрешён)" },
  { value: "snr", label: "СНР (риск ст. 286)" },
  { value: "person", label: "Физлицо" },
  { value: "self", label: "Свои счета" },
  { value: "state", label: "Бюджет / сотрудники" },
  { value: "unknown", label: "Не подтверждён" },
];

const BANK_LABELS = {
  kaspi: "Kaspi Business",
  halyk: "Halyk Onlinebank",
  "1c": "1CClientBankExchange",
  generic: "Банковская выписка",
};

const FORMAT_LABELS = {
  xlsx: "XLSX",
  csv: "CSV",
  "1c_txt": "1С (.txt)",
};

const ENTITY_LABELS = { ip: "ИП", too: "ТОО" };
const CURRENT_REGIME_LABELS = {
  snr: "СНР упрощённая декларация",
  our_no_vat: "ОУР без НДС",
  our_vat: "ОУР с НДС 16%",
};

const CATEGORY_LABEL_MAP = Object.fromEntries(CATEGORY_OPTIONS.map((o) => [o.value, o.label]));
const REGIME_LABEL_MAP = Object.fromEntries(REGIME_OPTIONS.map((o) => [o.value, o.label]));

const PAGE_SIZE = 50;
let snrRateDebounceTimer = null;

const state = {
  demos: [],
  sessionId: null,
  sourceName: "",
  demoId: null,
  report: null,
  tagOverrides: {},
  regimeOverrides: {},
  filter: "all",
  search: "",
  alertFilterIds: null,
  page: 1,
  showAllRows: false,
  isBusy: false,
};

const el = {};

function cacheElements() {
  const ids = [
    "session-meta", "meta-source", "meta-bank", "meta-period", "meta-holder",
    "btn-reset-overrides", "overrides-count-badge", "btn-print-report",
    "drop-zone", "file-input", "btn-pick-file", "demo-buttons",
    "intake-loading-indicator", "server-status-pill",
    "error-banner", "warnings-banner", "empty-state", "dashboard", "recalc-indicator",
    "print-generated-at", "print-meta-source", "print-meta-bank",
    "print-meta-period", "print-meta-holder", "print-meta-params",
    "print-tx-summary", "print-tx-body",
    "param-entity-type", "param-current-regime", "param-snr-rate", "param-snr-rate-label",
    "param-vat-mode", "param-include-unknown",
    "kpi-net-revenue", "kpi-gross-inflow", "kpi-expenses", "kpi-tx-count",
    "kpi-own-transfers", "kpi-net-cashflow", "kpi-refunds",
    "vat-status-badge", "vat-accumulated", "vat-remaining-label", "vat-remaining",
    "vat-threshold", "vat-progress-fill", "vat-progress-percent", "vat-forecast-text",
    "vat-note", "vat-svg-container",
    "risks-count-badge", "risk-alerts-list", "risk-286-snr-amount", "risk-286-snr-loss",
    "risk-286-unk-amount", "risk-286-potential-loss", "risk-mixed-personal",
    "risk-mixed-p2p", "risk-mixed-level", "mobile-summary-badge", "mobile-stats-body",
    "regime-cards", "regime-svg-container",
    "tx-visible-count", "tx-search", "tx-filter-pills", "btn-clear-alert-filter",
    "tx-tbody", "tx-pagination", "tx-page-info", "btn-prev-page", "btn-next-page", "btn-toggle-all",
    "calendar-list",
  ];
  for (const id of ids) {
    el[id] = document.getElementById(id);
  }
}

function escapeHtml(text) {
  return String(text ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

const kztFmt = new Intl.NumberFormat("ru-RU", { maximumFractionDigits: 0 });
const kztPreciseFmt = new Intl.NumberFormat("ru-RU", { minimumFractionDigits: 2, maximumFractionDigits: 2 });

function formatKzt(value, precise = false) {
  const num = Number(value || 0);
  const formatted = precise ? kztPreciseFmt.format(num) : kztFmt.format(Math.round(num));
  return `${formatted}\u00A0₸`;
}

function formatShortKzt(value) {
  const num = Number(value || 0);
  if (Math.abs(num) >= 1_000_000) {
    return `${(num / 1_000_000).toFixed(2).replace(/\.?0+$/, "")}M`;
  }
  if (Math.abs(num) >= 1_000) {
    return `${Math.round(num / 1_000)}k`;
  }
  return `${Math.round(num)}`;
}

function formatTxReason(reason) {
  const text = String(reason || "");
  return text.replace(/:\s*(our|snr|person|self|state|unknown)\s*$/i, (_, code) => {
    const label = REGIME_LABEL_MAP[code.toLowerCase()];
    return label ? `: ${label}` : `: ${code}`;
  });
}

function setLoadingState(text) {
  const msg = text || "";
  el["recalc-indicator"].textContent = msg;
  el["intake-loading-indicator"].textContent = msg;
  state.isBusy = Boolean(msg);
  el["demo-buttons"].querySelectorAll(".demo-btn").forEach((btn) => {
    btn.disabled = state.isBusy;
  });
}

function formatDateRu(isoDate) {
  if (!isoDate) return "—";
  const parts = String(isoDate).split("-");
  if (parts.length !== 3) return isoDate;
  return `${parts[2]}.${parts[1]}.${parts[0]}`;
}

function showError(message) {
  if (!message) {
    el["error-banner"].classList.add("hidden");
    el["error-banner"].textContent = "";
    return;
  }
  el["error-banner"].textContent = message;
  el["error-banner"].classList.remove("hidden");
}

async function apiRequest(url, options = {}) {
  const response = await fetch(url, options);
  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    const errMsg = data?.error?.message || `Ошибка сервера (код ${response.status}).`;
    throw new Error(errMsg);
  }
  return data;
}

async function loadServerAndDemos() {
  try {
    const [health, demosData] = await Promise.all([
      apiRequest("/api/health"),
      apiRequest("/api/demos"),
    ]);
    el["server-status-pill"].textContent = `Сервер активен · лимит ${Math.round(health.max_upload_bytes / (1024 * 1024))} МБ`;
    state.demos = demosData.demos || [];
    renderDemoButtons();
  } catch (err) {
    el["server-status-pill"].textContent = "Сервер недоступен";
    showError(err.message);
  }
}

function renderDemoButtons() {
  if (!state.demos.length) {
    el["demo-buttons"].innerHTML = `<div class="demo-loading">Демо-выписки не найдены.</div>`;
    return;
  }
  el["demo-buttons"].innerHTML = state.demos
    .map((demo) => {
      const isActive = state.demoId === demo.id;
      const fmtLabel = FORMAT_LABELS[demo.format] || demo.format;
      return `
        <button type="button" class="demo-btn ${isActive ? "active" : ""}" data-demo-id="${escapeHtml(demo.id)}">
          <span class="demo-btn-fmt">${escapeHtml(fmtLabel)}</span>
          <span class="demo-btn-title">${escapeHtml(demo.title)}</span>
          <span class="demo-btn-desc">${escapeHtml(demo.description)}</span>
        </button>
      `;
    })
    .join("");
}

function applySessionPayload(payload) {
  showError("");
  state.sessionId = payload.session_id;
  state.sourceName = payload.source_name;
  state.demoId = payload.demo_id || null;
  state.report = payload.report;
  state.tagOverrides = { ...(payload.report?.params?.tag_overrides || {}) };
  state.regimeOverrides = { ...(payload.report?.params?.regime_overrides || {}) };
  state.filter = "all";
  state.search = "";
  state.alertFilterIds = null;
  state.page = 1;
  state.showAllRows = false;

  el["tx-search"].value = "";
  el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => {
    p.classList.toggle("active", p.dataset.filter === "all");
  });

  renderDemoButtons();
  renderAll();
}

async function runDemo(demoId) {
  showError("");
  setLoadingState("Загрузка демо…");
  try {
    const data = await apiRequest("/api/analyze/demo", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ demo_id: demoId }),
    });
    applySessionPayload(data);
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
  }
}

async function uploadStatementFile(file) {
  if (!file) return;
  showError("");
  setLoadingState("Разбор файла…");

  const params = state.report
    ? collectControlParams()
    : {
        entity_type: el["param-entity-type"].value,
        current_regime: el["param-current-regime"].value,
        snr_rate: Number(el["param-snr-rate"].value),
        vat_mode: el["param-vat-mode"].value,
        include_unknown_b2b_in_deductions: el["param-include-unknown"].checked,
      };

  const formData = new FormData();
  formData.append("file", file, file.name);
  formData.append("params", JSON.stringify(params));

  try {
    const data = await apiRequest("/api/analyze/upload", {
      method: "POST",
      body: formData,
    });
    applySessionPayload(data);
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
    el["file-input"].value = "";
  }
}

function collectControlParams() {
  return {
    entity_type: el["param-entity-type"].value,
    current_regime: el["param-current-regime"].value,
    snr_rate: Number(el["param-snr-rate"].value),
    vat_mode: el["param-vat-mode"].value,
    include_unknown_b2b_in_deductions: el["param-include-unknown"].checked,
    tag_overrides: state.tagOverrides,
    regime_overrides: state.regimeOverrides,
  };
}

async function recalculateSession(overrideUpdates = null) {
  if (!state.sessionId) return;
  showError("");
  setLoadingState("Пересчёт…");

  const bodyPayload = {
    ...collectControlParams(),
    ...(overrideUpdates || {}),
  };

  try {
    const data = await apiRequest(`/api/sessions/${encodeURIComponent(state.sessionId)}/recalculate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(bodyPayload),
    });
    state.report = data.report;
    state.tagOverrides = { ...(data.report?.params?.tag_overrides || {}) };
    state.regimeOverrides = { ...(data.report?.params?.regime_overrides || {}) };
    renderAll();
  } catch (err) {
    showError(err.message);
  } finally {
    setLoadingState("");
  }
}

function renderAll() {
  const report = state.report;
  if (!report) return;

  el["empty-state"].classList.add("hidden");
  el["dashboard"].classList.remove("hidden");
  el["session-meta"].classList.remove("hidden");

  renderHeaderMeta(report);
  renderPrintHeader(report);
  renderWarnings(report);
  syncControlInputs(report.params);
  renderKpis(report.summary);
  renderVatTracker(report.vat_tracker);
  renderRisks(report.risks);
  renderSimulator(report.regime_comparison);
  renderTransactionsTable(report.transactions);
  renderPrintTransactions(report.transactions);
  renderCalendar(report.calendar);
}

function buildHolderLabel(report) {
  const holder = String(report.account_holder || "").trim();
  const bin = String(report.account_holder_bin || "").trim();
  if (holder && bin) {
    return holder.includes(bin) ? holder : `${holder} · БИН/ИИН ${bin}`;
  }
  return holder || (bin ? `БИН/ИИН ${bin}` : "Владелец счёта не указан в шапке");
}

function renderHeaderMeta(report) {
  el["meta-source"].textContent = state.sourceName;
  el["meta-bank"].textContent = BANK_LABELS[report.detected_bank] || report.detected_bank;
  const start = formatDateRu(report.summary.period_start);
  const end = formatDateRu(report.summary.period_end);
  el["meta-period"].textContent = `${start} — ${end}`;
  el["meta-holder"].textContent = buildHolderLabel(report);

  const overridesCount = report.summary.manual_overrides_count || 0;
  el["overrides-count-badge"].textContent = String(overridesCount);
  el["btn-reset-overrides"].classList.toggle("hidden", overridesCount === 0);
}

function renderPrintHeader(report) {
  const params = report.params || {};
  const start = formatDateRu(report.summary.period_start);
  const end = formatDateRu(report.summary.period_end);
  const entityLabel = ENTITY_LABELS[params.entity_type] || params.entity_type;
  const regimeLabel = CURRENT_REGIME_LABELS[params.current_regime] || params.current_regime;
  const snrPct = `${(Number(params.snr_rate || 0.04) * 100).toFixed(1)}%`;
  const vatLabel = params.vat_mode === "added" ? "сверху (+16%)" : "в том числе (16/116)";
  const unknownLabel = params.include_unknown_b2b_in_deductions ? "условно включены" : "исключены (консервативно)";
  const overridesCount = report.summary.manual_overrides_count || 0;

  el["print-generated-at"].textContent = new Date().toLocaleString("ru-RU");
  el["print-meta-source"].textContent = state.sourceName || "—";
  el["print-meta-bank"].textContent = BANK_LABELS[report.detected_bank] || report.detected_bank || "—";
  el["print-meta-period"].textContent = `${start} — ${end}`;
  el["print-meta-holder"].textContent = buildHolderLabel(report);
  el["print-meta-params"].textContent =
    `${entityLabel} · Текущий режим: ${regimeLabel} · Ставка СНР: ${snrPct} · НДС: ${vatLabel} · Неподтв. B2B: ${unknownLabel} · Ручных правок: ${overridesCount}`;
}

function renderWarnings(report) {
  const warnings = report.warnings || [];
  if (!warnings.length) {
    el["warnings-banner"].classList.add("hidden");
    el["warnings-banner"].innerHTML = "";
    return;
  }
  el["warnings-banner"].innerHTML = `<strong>Предупреждения разбора:</strong> ${warnings.map(escapeHtml).join(" · ")}`;
  el["warnings-banner"].classList.remove("hidden");
}

function syncControlInputs(params) {
  if (!params) return;
  el["param-entity-type"].value = params.entity_type;
  el["param-current-regime"].value = params.current_regime;
  el["param-snr-rate"].value = String(params.snr_rate);
  el["param-snr-rate-label"].textContent = `${(Number(params.snr_rate) * 100).toFixed(1)}%`;
  el["param-vat-mode"].value = params.vat_mode;
  el["param-include-unknown"].checked = Boolean(params.include_unknown_b2b_in_deductions);
}

function renderKpis(summary) {
  el["kpi-net-revenue"].textContent = formatKzt(summary.net_revenue_kzt);
  el["kpi-gross-inflow"].textContent = `Валовый приход: ${formatKzt(summary.gross_inflow_kzt)}`;
  el["kpi-expenses"].textContent = formatKzt(summary.recognized_expenses_kzt);
  el["kpi-tx-count"].textContent = `Операций: ${summary.total_transactions} · правок: ${summary.manual_overrides_count}`;
  el["kpi-own-transfers"].textContent = formatKzt(summary.excluded_own_transfers_kzt);
  el["kpi-net-cashflow"].textContent = formatKzt(summary.net_cashflow_kzt);
  el["kpi-net-cashflow"].className = `kpi-value tabular-nums ${summary.net_cashflow_kzt < 0 ? "text-danger" : "text-ok"}`;
  el["kpi-refunds"].textContent = `Возвраты клиентам: ${formatKzt(summary.refunds_to_customers_kzt)}`;
}

function renderVatTracker(vat) {
  const statusMap = {
    ok: { text: "Безопасная зона", cls: "badge-ok" },
    warning: { text: "Зона внимания (>=70%)", cls: "badge-warning" },
    critical: { text: "Критическое сближение", cls: "badge-critical" },
    exceeded: { text: "Порог превышен!", cls: "badge-critical" },
  };
  const st = statusMap[vat.status_level] || statusMap.ok;
  el["vat-status-badge"].textContent = st.text;
  el["vat-status-badge"].className = `badge ${st.cls}`;

  el["vat-accumulated"].textContent = formatKzt(vat.accumulated_turnover_kzt);
  el["vat-threshold"].textContent = formatKzt(vat.threshold_kzt);

  if (vat.is_exceeded) {
    el["vat-remaining-label"].textContent = "Превышение порога";
    el["vat-remaining"].textContent = `+${formatKzt(vat.exceeded_by_kzt)}`;
    el["vat-remaining"].className = "metric-big tabular-nums text-danger";
  } else {
    el["vat-remaining-label"].textContent = "Остаток до порога";
    el["vat-remaining"].textContent = formatKzt(vat.remaining_kzt);
    el["vat-remaining"].className = "metric-big tabular-nums";
  }

  const pct = Math.max(0, Number(vat.progress_percent || 0));
  el["vat-progress-fill"].style.width = `${Math.min(100, pct).toFixed(1)}%`;
  el["vat-progress-fill"].className = `progress-fill ${vat.status_level}`;
  el["vat-progress-percent"].textContent = `${pct.toFixed(1)}% от лимита 10 000 МРП`;

  if (vat.is_exceeded) {
    el["vat-forecast-text"].textContent = `Дата превышения: ${formatDateRu(vat.exceeded_date)} · подать заявление до ${formatDateRu(vat.filing_deadline)} (5 раб. дней)`;
  } else if (vat.projected_exceed_date) {
    const tentative = vat.is_projection_tentative ? " (ориентировочно, < 7 дн.)" : "";
    el["vat-forecast-text"].textContent = `Темп ${formatKzt(vat.daily_avg_turnover_kzt)}/день · прогноз порога: ${formatDateRu(vat.projected_exceed_date)} (через ${vat.days_to_threshold} дн.)${tentative}`;
  } else {
    el["vat-forecast-text"].textContent = "При текущем темпе порог в ближайшее время не достигается";
  }

  el["vat-note"].textContent = vat.note || "";
  renderVatSvgChart(vat);
}

function renderVatSvgChart(vat) {
  const points = vat.monthly_cumulative || [];
  if (!points.length) {
    el["vat-svg-container"].innerHTML = `<div class="muted-label">Недостаточно данных о выручке для построения графика.</div>`;
    return;
  }

  const width = 580;
  const height = 220;
  const pad = { top: 22, right: 20, bottom: 34, left: 58 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const threshold = Number(vat.threshold_kzt || 43250000);
  const maxCum = Math.max(...points.map((p) => Number(p.cumulative_turnover_kzt || 0)), threshold);
  const yMax = (maxCum > 0 ? maxCum : threshold) * 1.15;

  const xFor = (idx) => {
    if (points.length === 1) return pad.left + innerW / 2;
    return pad.left + (idx / (points.length - 1)) * innerW;
  };
  const yFor = (val) => pad.top + innerH - (val / yMax) * innerH;

  const thresholdY = yFor(threshold);
  const lineCoords = points.map((p, i) => [xFor(i), yFor(Number(p.cumulative_turnover_kzt || 0))]);
  const linePath = lineCoords.map(([x, y], i) => `${i === 0 ? "M" : "L"}${x.toFixed(1)},${y.toFixed(1)}`).join(" ");
  const areaPath = `${linePath} L${lineCoords[lineCoords.length - 1][0].toFixed(1)},${(pad.top + innerH).toFixed(1)} L${lineCoords[0][0].toFixed(1)},${(pad.top + innerH).toFixed(1)} Z`;

  const gridLines = [0, 0.5, 1].map((ratio) => {
    const val = yMax * ratio;
    const y = yFor(val);
    return `
      <line x1="${pad.left}" y1="${y.toFixed(1)}" x2="${width - pad.right}" y2="${y.toFixed(1)}" stroke="#e2e8f0" stroke-width="1"/>
      <text x="${pad.left - 8}" y="${(y + 4).toFixed(1)}" text-anchor="end" font-size="10.5" fill="#64748b">${(val / 1_000_000).toFixed(1)}M</text>
    `;
  }).join("");

  const dotsAndLabels = points.map((p, i) => {
    const [x, y] = lineCoords[i];
    const cumVal = Number(p.cumulative_turnover_kzt || 0);
    const monLabel = p.month.slice(5) + "." + p.month.slice(2, 4);
    const over = cumVal > threshold;
    return `
      <g>
        <circle cx="${x.toFixed(1)}" cy="${y.toFixed(1)}" r="4.5" fill="${over ? "#dc2626" : "#0f4c81"}" stroke="#ffffff" stroke-width="1.5">
          <title>${escapeHtml(p.month)}: за месяц ${formatKzt(p.monthly_turnover_kzt)}, нарастающим итогом ${formatKzt(cumVal)}</title>
        </circle>
        <text x="${x.toFixed(1)}" y="${height - 10}" text-anchor="middle" font-size="10.5" fill="#475569">${escapeHtml(monLabel)}</text>
      </g>
    `;
  }).join("");

  el["vat-svg-container"].innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="График нарастающего оборота по месяцам к порогу НДС">
      ${gridLines}
      <path d="${areaPath}" fill="rgba(15, 76, 129, 0.12)"></path>
      <path d="${linePath}" fill="none" stroke="#0f4c81" stroke-width="2.5"></path>
      <line x1="${pad.left}" y1="${thresholdY.toFixed(1)}" x2="${width - pad.right}" y2="${thresholdY.toFixed(1)}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>
      <text x="${pad.left + 6}" y="${Math.max(12, thresholdY - 6).toFixed(1)}" text-anchor="start" font-size="10.5" font-weight="700" fill="#dc2626">Порог НДС 43,25 млн ₸</text>
      ${dotsAndLabels}
    </svg>
  `;
}

function renderRisks(risks) {
  const alerts = risks.alerts || [];
  el["risks-count-badge"].textContent = `${alerts.length} ${alerts.length === 1 ? "сигнал" : alerts.length >= 2 && alerts.length <= 4 ? "сигнала" : "сигналов"}`;
  el["risks-count-badge"].className = `badge ${
    alerts.some((a) => a.severity === "critical") ? "badge-critical" : alerts.length ? "badge-warning" : "badge-ok"
  }`;

  if (!alerts.length) {
    el["risk-alerts-list"].innerHTML = `<div class="alert-item"><div><div class="alert-item-title">Критических налоговых рисков не выявлено</div><p class="alert-item-desc">Все проверенные операции не нарушают пороги ст. 286 НК РК и Приказа № 718.</p></div></div>`;
  } else {
    el["risk-alerts-list"].innerHTML = alerts
      .map((alert) => {
        const hasIds = (alert.transaction_ids || []).length > 0;
        return `
          <div class="alert-item ${escapeHtml(alert.severity)}">
            <div>
              <div class="alert-item-title">${escapeHtml(alert.title)}</div>
              <p class="alert-item-desc">${escapeHtml(alert.description)}</p>
            </div>
            <div class="alert-item-side">
              <strong class="tabular-nums">${formatKzt(alert.amount_kzt)}</strong>
              ${hasIds ? `<button type="button" class="btn btn-sm btn-ghost js-filter-alert" data-alert-code="${escapeHtml(alert.code)}">Показать (${alert.transaction_ids.length})</button>` : ""}
            </div>
          </div>
        `;
      })
      .join("");
  }

  const art286 = risks.art_286;
  el["risk-286-snr-amount"].textContent = formatKzt(art286.confirmed_snr_amount_kzt);
  el["risk-286-snr-loss"].textContent = `${formatKzt(art286.confirmed_tax_loss_kzt)} (${art286.applied_tax_rate_percent}%)`;
  el["risk-286-unk-amount"].textContent = formatKzt(art286.unknown_regime_amount_kzt);
  el["risk-286-potential-loss"].textContent = formatKzt(art286.potential_tax_loss_kzt);

  const mixed = risks.mixed_personal;
  const mixedLevelNames = { ok: "Нет нарушений", warning: "Требует внимания", critical: "Высокий риск" };
  el["risk-mixed-personal"].textContent = formatKzt(mixed.personal_expenses_kzt);
  el["risk-mixed-p2p"].textContent = formatKzt(mixed.p2p_on_business_account_kzt);
  el["risk-mixed-level"].textContent = mixedLevelNames[mixed.risk_level] || mixed.risk_level;

  const mobile = risks.mobile_transfers;
  if (mobile.is_triggered) {
    el["mobile-summary-badge"].textContent = "Превышен критерий 3 мес.";
    el["mobile-summary-badge"].className = "badge badge-critical";
  } else if (mobile.is_early_warning) {
    el["mobile-summary-badge"].textContent = "Раннее предупреждение (>=70%)";
    el["mobile-summary-badge"].className = "badge badge-warning";
  } else {
    el["mobile-summary-badge"].textContent = "В пределах нормы";
    el["mobile-summary-badge"].className = "badge badge-ok";
  }

  const mStats = mobile.monthly_stats || [];
  if (!mStats.length) {
    el["mobile-stats-body"].innerHTML = `<div class="muted-label">Входящих P2P-переводов от физлиц не обнаружено.</div>`;
  } else {
    el["mobile-stats-body"].innerHTML = `
      <table class="mini-table tabular-nums">
        <thead>
          <tr>
            <th>Месяц</th>
            <th>Уник. отпр. / 100</th>
            <th>Переводов</th>
            <th>Сумма</th>
            <th>Обезлич.</th>
          </tr>
        </thead>
        <tbody>
          ${mStats
            .map(
              (m) => `
              <tr>
                <td>${escapeHtml(m.month)}</td>
                <td><strong class="${m.meets_senders_threshold ? "text-danger" : ""}">${m.unique_senders}</strong> / 100</td>
                <td>${m.total_transfers_count}</td>
                <td>${formatKzt(m.total_amount_kzt)}</td>
                <td>${m.anonymous_transfers_count}</td>
              </tr>`
            )
            .join("")}
        </tbody>
      </table>
    `;
  }
}

function renderSimulator(regimes) {
  const currentRegime = state.report?.params?.current_regime;
  el["regime-cards"].innerHTML = (regimes || [])
    .map((sim) => {
      const cardCls = `regime-card ${sim.is_recommended ? "recommended" : ""} ${!sim.is_available ? "unavailable" : ""}`;
      const statusBadge = sim.is_recommended
        ? `<span class="badge badge-ok">Оптимальный</span>`
        : !sim.is_available
        ? `<span class="badge badge-critical">Недоступен</span>`
        : `<span class="badge badge-neutral">+${formatKzt(sim.delta_vs_best_kzt)}</span>`;
      const currentBadge = sim.regime_code === currentRegime
        ? `<span class="badge badge-info">Текущий</span>`
        : "";

      const ipRef = sim.ip_self_social_reference_kzt > 0
        ? `<div><dt>Взносы ИП за себя (справ.):</dt><dd>${formatKzt(sim.ip_self_social_reference_kzt)}</dd></div>`
        : "";

      return `
        <article class="${cardCls}">
          <div class="regime-card-head">
            <h3>${escapeHtml(sim.regime_name)}</h3>
            <div style="display:flex; gap:4px; flex-wrap:wrap; justify-content:flex-end;">
              ${currentBadge}
              ${statusBadge}
            </div>
          </div>
          <div class="regime-total tabular-nums">${formatKzt(sim.total_tax_kzt)}</div>
          <div class="regime-note">${escapeHtml(sim.availability_note)}</div>
          <dl class="mini-dl tabular-nums">
            <div><dt>Эффективная ставка:</dt><dd>${Number(sim.effective_rate_percent || 0).toFixed(2)}%</dd></div>
            <div><dt>КПН / ИПН / СНР:</dt><dd>${formatKzt(sim.income_tax_kzt)}</dd></div>
            <div><dt>НДС к уплате:</dt><dd>${formatKzt(sim.vat_payable_kzt)}</dd></div>
            <div><dt>Исключено ст. 286:</dt><dd>${formatKzt(sim.non_deductible_snr_kzt)}</dd></div>
            ${ipRef}
          </dl>
          <ul class="regime-assumptions">
            ${(sim.assumptions || []).map((a) => `<li>${escapeHtml(a)}</li>`).join("")}
          </ul>
        </article>
      `;
    })
    .join("");

  renderSimulatorSvg(regimes || []);
}

function renderSimulatorSvg(regimes) {
  if (!regimes.length) {
    el["regime-svg-container"].innerHTML = "";
    return;
  }
  const width = 380;
  const height = 225;
  const pad = { top: 24, right: 16, bottom: 48, left: 54 };
  const innerW = width - pad.left - pad.right;
  const innerH = height - pad.top - pad.bottom;

  const rawMaxTax = Math.max(...regimes.map((r) => Number(r.total_tax_kzt || 0)), 1);
  const maxTax = rawMaxTax * 1.15;
  const barW = 58;
  const step = innerW / regimes.length;

  const shortNames = { snr: "СНР", our_no_vat: "ОУР б/НДС", our_vat: "ОУР + НДС" };

  const bars = regimes.map((r, i) => {
    const cx = pad.left + step * (i + 0.5);
    const x = cx - barW / 2;
    const total = Number(r.total_tax_kzt || 0);
    const incomeTax = Number(r.income_tax_kzt || 0);
    const vatTax = Number(r.vat_payable_kzt || 0);

    const totalH = (total / maxTax) * innerH;
    const incH = (incomeTax / maxTax) * innerH;
    const vatH = Math.max(0, totalH - incH);

    const yBase = pad.top + innerH;
    const yInc = yBase - incH;
    const yVat = yInc - vatH;

    const baseFill = r.is_recommended ? "#059669" : r.is_available ? "#0f4c81" : "#94a3b8";
    const vatFill = r.is_recommended ? "#34d399" : "#d97706";
    const labelText = formatShortKzt(total);

    return `
      <g>
        <rect x="${x.toFixed(1)}" y="${yInc.toFixed(1)}" width="${barW}" height="${Math.max(1, incH).toFixed(1)}" fill="${baseFill}" rx="3">
          <title>${escapeHtml(r.regime_name)}: налог на доход ${formatKzt(incomeTax)}, НДС ${formatKzt(vatTax)}, всего ${formatKzt(total)}</title>
        </rect>
        ${vatH > 0.5 ? `<rect x="${x.toFixed(1)}" y="${yVat.toFixed(1)}" width="${barW}" height="${vatH.toFixed(1)}" fill="${vatFill}" rx="2"></rect>` : ""}
        <text x="${cx.toFixed(1)}" y="${(yBase - totalH - 6).toFixed(1)}" text-anchor="middle" font-size="11" font-weight="700" fill="#0f172a">${labelText}</text>
        <text x="${cx.toFixed(1)}" y="${height - 24}" text-anchor="middle" font-size="11" font-weight="600" fill="#334155">${escapeHtml(shortNames[r.regime_code] || r.regime_code)}</text>
        <text x="${cx.toFixed(1)}" y="${height - 10}" text-anchor="middle" font-size="10" fill="#64748b">${r.is_recommended ? "★ лучший" : !r.is_available ? "недоступен" : ""}</text>
      </g>
    `;
  }).join("");

  el["regime-svg-container"].innerHTML = `
    <svg viewBox="0 0 ${width} ${height}" role="img" aria-label="Столбчатая диаграмма сравнения налоговой нагрузки режимов">
      <line x1="${pad.left}" y1="${pad.top + innerH}" x2="${width - pad.right}" y2="${pad.top + innerH}" stroke="#cbd5e1" stroke-width="1"/>
      <text x="${pad.left - 8}" y="${pad.top + 8}" text-anchor="end" font-size="10" fill="#64748b">${formatShortKzt(maxTax)}</text>
      <text x="${pad.left - 8}" y="${pad.top + innerH}" text-anchor="end" font-size="10" fill="#64748b">0</text>
      ${bars}
    </svg>
  `;
}

function getFilteredTransactions(transactions) {
  const q = state.search.trim().toLowerCase();
  const alertIds = state.alertFilterIds ? new Set(state.alertFilterIds) : null;

  return (transactions || []).filter((tx) => {
    if (alertIds && !alertIds.has(tx.id)) return false;

    if (state.filter === "risk") {
      if (!["b2b_expense_snr", "b2b_expense_unknown", "personal_expense", "mobile_p2p_income"].includes(tx.category)) {
        return false;
      }
    } else if (state.filter === "snr" && tx.category !== "b2b_expense_snr") {
      return false;
    } else if (state.filter === "unknown" && tx.category !== "b2b_expense_unknown") {
      return false;
    } else if (state.filter === "p2p" && tx.category !== "mobile_p2p_income") {
      return false;
    } else if (state.filter === "personal" && tx.category !== "personal_expense") {
      return false;
    } else if (state.filter === "own" && tx.category !== "own_transfer") {
      return false;
    } else if (state.filter === "manual" && !tx.is_manual_override) {
      return false;
    }

    if (q) {
      const hay = `${tx.counterparty_name} ${tx.counterparty_bin_iin || ""} ${tx.purpose} ${tx.reason}`.toLowerCase();
      if (!hay.includes(q)) return false;
    }
    return true;
  });
}

function renderTransactionsTable(transactions) {
  el["btn-clear-alert-filter"].classList.toggle("hidden", !state.alertFilterIds);

  const filtered = getFilteredTransactions(transactions);
  const totalTx = (transactions || []).length;

  const totalPages = Math.max(1, Math.ceil(filtered.length / PAGE_SIZE));
  if (state.page > totalPages) state.page = totalPages;

  const startIdx = state.showAllRows ? 0 : (state.page - 1) * PAGE_SIZE;
  const slice = state.showAllRows
    ? filtered
    : filtered.slice(startIdx, state.page * PAGE_SIZE);

  if (filtered.length > slice.length) {
    el["tx-visible-count"].textContent = `Показано ${startIdx + 1}–${startIdx + slice.length} из ${filtered.length} (всего ${totalTx})`;
  } else {
    el["tx-visible-count"].textContent = `Показано ${filtered.length} из ${totalTx}`;
  }

  if (!slice.length) {
    el["tx-tbody"].innerHTML = `<tr><td colspan="7" style="text-align:center; padding: 20px; color: #64748b;">Нет операций, подходящих под выбранные фильтры.</td></tr>`;
  } else {
    el["tx-tbody"].innerHTML = slice
      .map((tx) => {
        const isCritical = tx.category === "b2b_expense_snr";
        const isWarning = tx.category === "b2b_expense_unknown" || tx.category === "personal_expense";
        const rowCls = [
          isCritical ? "row-risk-critical" : isWarning ? "row-risk-warning" : "",
          tx.is_manual_override ? "row-manual" : "",
        ]
          .filter(Boolean)
          .join(" ");

        const catOptions = CATEGORY_OPTIONS.map(
          (opt) => `<option value="${opt.value}" ${tx.category === opt.value ? "selected" : ""}>${escapeHtml(opt.label)}</option>`
        ).join("");
        const regOptions = REGIME_OPTIONS.map(
          (opt) => `<option value="${opt.value}" ${tx.counterparty_regime === opt.value ? "selected" : ""}>${escapeHtml(opt.label)}</option>`
        ).join("");

        const amountSign = tx.direction === "income" ? "+" : "−";
        const amountCls = tx.direction === "income" ? "text-ok" : "";

        return `
          <tr class="${rowCls}" data-tx-id="${escapeHtml(tx.id)}">
            <td class="tabular-nums" style="white-space:nowrap">${formatDateRu(tx.date)}</td>
            <td>
              <strong>${escapeHtml(tx.counterparty_name || "Без наименования")}</strong>
              ${tx.counterparty_bin_iin ? `<span class="tx-bin tabular-nums">БИН/ИИН: ${escapeHtml(tx.counterparty_bin_iin)}</span>` : ""}
            </td>
            <td>
              <div>${escapeHtml(tx.purpose || "—")}</div>
              <span class="tx-reason">${escapeHtml(formatTxReason(tx.reason))}</span>
            </td>
            <td class="num-col tabular-nums ${amountCls}"><strong>${amountSign}${formatKzt(tx.amount, true)}</strong></td>
            <td>
              <select class="tx-select js-tx-category" data-tx-id="${escapeHtml(tx.id)}" aria-label="Категория операции ${escapeHtml(tx.id)}">
                ${catOptions}
              </select>
            </td>
            <td>
              <select class="tx-select js-tx-regime" data-tx-id="${escapeHtml(tx.id)}" aria-label="Режим контрагента ${escapeHtml(tx.id)}">
                ${regOptions}
              </select>
            </td>
            <td>
              ${tx.is_manual_override ? `<button type="button" class="btn btn-ghost btn-sm js-tx-reset" data-tx-id="${escapeHtml(tx.id)}" title="Сбросить ручную правку">↺</button>` : ""}
            </td>
          </tr>
        `;
      })
      .join("");
  }

  const showPager = filtered.length > PAGE_SIZE;
  el["tx-pagination"].classList.toggle("hidden", !showPager);
  if (showPager) {
    el["tx-page-info"].textContent = state.showAllRows
      ? `Показаны все ${filtered.length} строк`
      : `Страница ${state.page} из ${totalPages}`;
    el["btn-prev-page"].disabled = state.showAllRows || state.page <= 1;
    el["btn-next-page"].disabled = state.showAllRows || state.page >= totalPages;
    el["btn-toggle-all"].textContent = state.showAllRows ? "Постранично (по 50)" : `Показать все (${filtered.length})`;
  }
}

function renderPrintTransactions(transactions) {
  const all = transactions || [];
  const priorityRiskCategories = new Set(["b2b_expense_snr", "b2b_expense_unknown", "personal_expense"]);
  const p2pCount = all.filter((tx) => tx.category === "mobile_p2p_income").length;
  const includeP2pRows = p2pCount > 0 && p2pCount <= 10;

  const selected = all.filter(
    (tx) =>
      priorityRiskCategories.has(tx.category) ||
      tx.is_manual_override ||
      (includeP2pRows && tx.category === "mobile_p2p_income")
  );

  const summaryParts = [`В реестре: ${selected.length} опер.`];
  if (!includeP2pRows && p2pCount > 0) {
    summaryParts.push(`P2P-переводы (${p2pCount} шт.) сведены помесячно в таблице Приказа № 718`);
  }
  el["print-tx-summary"].textContent = summaryParts.join(" · ");

  if (!selected.length) {
    el["print-tx-body"].innerHTML = `<tr><td colspan="5" style="text-align:center; color:#64748b; padding:10px;">Рискованных (ст. 286, личные траты) и изменённых вручную операций не обнаружено.</td></tr>`;
    return;
  }

  el["print-tx-body"].innerHTML = selected
    .map((tx) => {
      const amountSign = tx.direction === "income" ? "+" : "−";
      const catLabel = CATEGORY_LABEL_MAP[tx.category] || tx.category;
      const regLabel = REGIME_LABEL_MAP[tx.counterparty_regime] || tx.counterparty_regime;
      const manualMark = tx.is_manual_override ? " · уточнено вручную" : "";
      return `
        <tr>
          <td class="tabular-nums" style="white-space:nowrap">${formatDateRu(tx.date)}</td>
          <td>
            <strong>${escapeHtml(tx.counterparty_name || "Без наименования")}</strong>
            ${tx.counterparty_bin_iin ? `<div class="tx-bin tabular-nums">БИН/ИИН: ${escapeHtml(tx.counterparty_bin_iin)}</div>` : ""}
          </td>
          <td>
            <div>${escapeHtml(tx.purpose || "—")}</div>
            <div class="tx-reason">${escapeHtml(formatTxReason(tx.reason))}</div>
          </td>
          <td class="num-col tabular-nums"><strong>${amountSign}${formatKzt(tx.amount, true)}</strong></td>
          <td>${escapeHtml(catLabel)}<div class="tx-bin">${escapeHtml(regLabel)}${manualMark}</div></td>
        </tr>
      `;
    })
    .join("");
}

function renderCalendar(events) {
  if (!events || !events.length) {
    el["calendar-list"].innerHTML = `<div class="muted-label">Событий налогового календаря на ближайший период нет.</div>`;
    return;
  }
  el["calendar-list"].innerHTML = events
    .map((ev) => {
      const daysText =
        ev.days_left < 0
          ? `просрочено на ${Math.abs(ev.days_left)} дн.`
          : ev.days_left === 0
          ? "сегодня"
          : `через ${ev.days_left} дн.`;
      const badgeCls = ev.urgency === "urgent" ? "badge-critical" : ev.urgency === "upcoming" ? "badge-warning" : "badge-neutral";
      return `
        <article class="cal-item ${escapeHtml(ev.urgency)}">
          <div class="cal-top">
            <span class="cal-date tabular-nums">${formatDateRu(ev.due_date)}</span>
            <span class="badge ${badgeCls}">${escapeHtml(ev.form_code)} · ${daysText}</span>
          </div>
          <div class="cal-title">${escapeHtml(ev.title)}</div>
          <div class="cal-desc">${escapeHtml(ev.description)}</div>
        </article>
      `;
    })
    .join("");
}

function bindEvents() {
  // Клик по кнопкам демо
  el["demo-buttons"].addEventListener("click", (event) => {
    const btn = event.target.closest("[data-demo-id]");
    if (btn) runDemo(btn.dataset.demoId);
  });

  // Выбор и перетаскивание файла
  el["btn-pick-file"].addEventListener("click", (e) => {
    e.stopPropagation();
    el["file-input"].click();
  });
  el["drop-zone"].addEventListener("click", () => el["file-input"].click());
  el["drop-zone"].addEventListener("keydown", (e) => {
    if (e.key === "Enter" || e.key === " ") {
      e.preventDefault();
      el["file-input"].click();
    }
  });
  el["file-input"].addEventListener("change", (e) => {
    const file = e.target.files?.[0];
    if (file) uploadStatementFile(file);
  });
  el["drop-zone"].addEventListener("dragover", (e) => {
    e.preventDefault();
    el["drop-zone"].classList.add("dragover");
  });
  el["drop-zone"].addEventListener("dragleave", () => el["drop-zone"].classList.remove("dragover"));
  el["drop-zone"].addEventListener("drop", (e) => {
    e.preventDefault();
    el["drop-zone"].classList.remove("dragover");
    const file = e.dataTransfer?.files?.[0];
    if (file) uploadStatementFile(file);
  });

  // Изменение параметров расчёта
  ["param-entity-type", "param-current-regime", "param-vat-mode", "param-include-unknown"].forEach((id) => {
    el[id].addEventListener("change", () => recalculateSession());
  });
  el["param-snr-rate"].addEventListener("input", () => {
    el["param-snr-rate-label"].textContent = `${(Number(el["param-snr-rate"].value) * 100).toFixed(1)}%`;
    clearTimeout(snrRateDebounceTimer);
    snrRateDebounceTimer = setTimeout(() => {
      recalculateSession();
    }, 250);
  });
  el["param-snr-rate"].addEventListener("change", () => {
    clearTimeout(snrRateDebounceTimer);
    recalculateSession();
  });

  // Печать / сохранение отчёта для бухгалтера в PDF
  el["btn-print-report"].addEventListener("click", () => {
    if (!state.report) return;
    renderPrintHeader(state.report);
    window.print();
  });

  // Сброс всех ручных правок
  el["btn-reset-overrides"].addEventListener("click", () => {
    state.tagOverrides = {};
    state.regimeOverrides = {};
    recalculateSession({ tag_overrides: {}, regime_overrides: {} });
  });

  // Фильтр по алерту из блока рисков
  el["risk-alerts-list"].addEventListener("click", (event) => {
    const btn = event.target.closest(".js-filter-alert");
    if (!btn || !state.report) return;
    const alertObj = (state.report.risks.alerts || []).find((a) => a.code === btn.dataset.alertCode);
    if (!alertObj) return;
    state.alertFilterIds = alertObj.transaction_ids || [];
    state.filter = "all";
    state.page = 1;
    el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p.dataset.filter === "all"));
    renderTransactionsTable(state.report.transactions);
    document.querySelector(".table-card").scrollIntoView({ behavior: "smooth", block: "start" });
  });

  el["btn-clear-alert-filter"].addEventListener("click", () => {
    state.alertFilterIds = null;
    state.page = 1;
    if (state.report) renderTransactionsTable(state.report.transactions);
  });

  // Фильтры и поиск таблицы
  el["tx-search"].addEventListener("input", (e) => {
    state.search = e.target.value;
    state.page = 1;
    if (state.report) renderTransactionsTable(state.report.transactions);
  });
  el["tx-filter-pills"].addEventListener("click", (event) => {
    const pill = event.target.closest(".pill");
    if (!pill) return;
    state.filter = pill.dataset.filter || "all";
    state.alertFilterIds = null;
    state.page = 1;
    el["tx-filter-pills"].querySelectorAll(".pill").forEach((p) => p.classList.toggle("active", p === pill));
    if (state.report) renderTransactionsTable(state.report.transactions);
  });

  // Пагинация
  el["btn-prev-page"].addEventListener("click", () => {
    if (state.page > 1) {
      state.page -= 1;
      renderTransactionsTable(state.report.transactions);
    }
  });
  el["btn-next-page"].addEventListener("click", () => {
    state.page += 1;
    renderTransactionsTable(state.report.transactions);
  });
  el["btn-toggle-all"].addEventListener("click", () => {
    state.showAllRows = !state.showAllRows;
    state.page = 1;
    renderTransactionsTable(state.report.transactions);
  });

  // Ручное изменение категории или режима контрагента прямо в таблице
  el["tx-tbody"].addEventListener("change", (event) => {
    const target = event.target;
    const txId = target.dataset?.txId;
    if (!txId) return;

    if (target.classList.contains("js-tx-category")) {
      state.tagOverrides[txId] = target.value;
      delete state.regimeOverrides[txId];
      recalculateSession();
    } else if (target.classList.contains("js-tx-regime")) {
      state.regimeOverrides[txId] = target.value;
      delete state.tagOverrides[txId];
      recalculateSession();
    }
  });

  el["tx-tbody"].addEventListener("click", (event) => {
    const resetBtn = event.target.closest(".js-tx-reset");
    if (!resetBtn) return;
    const txId = resetBtn.dataset.txId;
    delete state.tagOverrides[txId];
    delete state.regimeOverrides[txId];
    recalculateSession();
  });
}

document.addEventListener("DOMContentLoaded", () => {
  cacheElements();
  bindEvents();
  loadServerAndDemos();
});
