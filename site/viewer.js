const state = {
  data: null,
  station: "Delhi",
  month: "June",
  useArchiveOcr: false,
};

function $(id) {
  return document.getElementById(id);
}

function escapeHtml(value) {
  return String(value ?? "")
    .replaceAll("&", "&amp;")
    .replaceAll("<", "&lt;")
    .replaceAll(">", "&gt;")
    .replaceAll('"', "&quot;");
}

function displayValue(value) {
  if (value === null || value === undefined || value === "") {
    return "—";
  }
  return String(value);
}

function checkFor(month) {
  return state.data.checks.find((row) => row.month === month);
}

function currentCheck() {
  if (state.month === "June" && state.useArchiveOcr) {
    return state.data.demo.archive_ocr_check;
  }
  return checkFor(state.month);
}

function setQuery() {
  try {
    const url = new URL(window.location.href);
    url.searchParams.set("station", state.station);
    url.searchParams.set("month", state.month);
    if (state.useArchiveOcr && state.month === "June") {
      url.searchParams.set("source", "archive-ocr");
    } else {
      url.searchParams.delete("source");
    }
    window.history.replaceState({}, "", url);
  } catch (_error) {
    /* file:// pages may refuse history updates */
  }
}

function fillPickers() {
  const station = $("station");
  const month = $("month");
  station.innerHTML = state.data.stations
    .map((name) => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`)
    .join("");
  month.innerHTML = state.data.months
    .map((name) => `<option value="${escapeHtml(name)}">${escapeHtml(name)}</option>`)
    .join("");
  station.value = state.station;
  month.value = state.month;
}

function renderChips() {
  const chips = $("month-chips");
  chips.innerHTML = state.data.months
    .map((month) => {
      const check = checkFor(month);
      const pressed = month === state.month ? "true" : "false";
      return `<button type="button" class="chip ${escapeHtml(check.status)}" data-month="${escapeHtml(month)}" aria-pressed="${pressed}">${escapeHtml(month)}</button>`;
    })
    .join("");
}

function renderResult() {
  const check = currentCheck();
  const reading = check.status === "accepted" ? check.reading : null;
  const sourceNote =
    state.month === "June" && state.useArchiveOcr
      ? "Checking the archive text 8.70 against the printed average and departure."
      : "Checking the hand-checked printed observation against the printed average and departure.";
  const archiveToggle =
    state.month === "June"
      ? `<p><button type="button" class="chip" id="ocr-toggle">${
          state.useArchiveOcr ? "Use printed observation 3.70" : "Check archive text 8.70"
        }</button></p>`
      : "";
  const unread =
    check.status === "abstained"
      ? "<p>The observation is printed as <code>...</code>. No reading is invented from the average or departure.</p>"
      : "";

  $("result").innerHTML = `
    <h3>${escapeHtml(state.station)}, ${escapeHtml(state.month)} ${escapeHtml(state.data.year)}</h3>
    <div class="result-card">
      <span class="status ${escapeHtml(check.status)}">${escapeHtml(check.status)}</span>
      <div>
        <div class="label">Reviewed reading</div>
        <div class="value">${escapeHtml(displayValue(reading))}</div>
      </div>
      <p>${escapeHtml(sourceNote)}</p>
      <p>${escapeHtml(check.reason)}</p>
      ${unread}
      <dl class="result-values">
        <div><dt>${state.month === "June" && state.useArchiveOcr ? "Archive text" : "Observation n402"}</dt><dd>${escapeHtml(displayValue(check.observation))}</dd></div>
        <div><dt>Average n112</dt><dd>${escapeHtml(displayValue(check.average))}</dd></div>
        <div><dt>Departure n121</dt><dd>${escapeHtml(displayValue(check.departure))}</dd></div>
        <div><dt>Average + departure</dt><dd>${escapeHtml(displayValue(check.check_sum))}</dd></div>
      </dl>
      ${archiveToggle}
    </div>
  `;
}

function renderSources() {
  const check = currentCheck();
  const ocrMode = state.month === "June" && state.useArchiveOcr;
  const printedJune = state.data.demo.observation;
  const cards = [
    ["n402", ocrMode ? "Archive text" : "Observation", check.observation],
    ["n112", "Average", check.average],
    ["n121", "Departure", check.departure],
  ];
  $("source-grid").innerHTML = cards
    .map(([page, label, value]) => {
      const source = state.data.sources[page];
      const scanNote =
        ocrMode && page === "n402"
          ? `<p>The n402 scan still shows the printed observation ${escapeHtml(printedJune)}. Archive text 8.70 is the mismatched transcription.</p>`
          : "";
      return `
        <article class="source-card">
          <div class="label">${escapeHtml(label)} · ${escapeHtml(page)}</div>
          <div class="value">${escapeHtml(displayValue(value))}</div>
          ${scanNote}
          <p>${escapeHtml(source.table)}</p>
          <p>
            <a href="${escapeHtml(source.viewer)}" target="_blank" rel="noreferrer">Open archive page ${escapeHtml(page)}</a>
            ·
            <a href="${escapeHtml(source.image)}" target="_blank" rel="noreferrer">Full scan</a>
          </p>
          <img src="${escapeHtml(source.crop)}" alt="Delhi row crop from archive page ${escapeHtml(page)}" />
        </article>
      `;
    })
    .join("");
}

function renderYearTable() {
  const body = $("year-table").querySelector("tbody");
  body.innerHTML = state.data.checks
    .map((row) => {
      const selected = row.month === state.month ? "selected" : "";
      const reading = row.status === "accepted" ? row.reading : "—";
      return `
        <tr class="${selected}" data-month="${escapeHtml(row.month)}">
          <td>${escapeHtml(row.month)}</td>
          <td>${escapeHtml(displayValue(row.observation))}</td>
          <td>${escapeHtml(displayValue(row.average))}</td>
          <td>${escapeHtml(displayValue(row.departure))}</td>
          <td>${escapeHtml(row.status)}</td>
          <td>${escapeHtml(displayValue(reading))}</td>
        </tr>
      `;
    })
    .join("");
}

function csvEscape(value) {
  const text = value === null || value === undefined ? "" : String(value);
  if (/[",\n]/.test(text)) {
    return `"${text.replaceAll('"', '""')}"`;
  }
  return text;
}

function reviewedCsv() {
  const fields = [
    "station",
    "year",
    "month",
    "observation",
    "average",
    "departure",
    "status",
    "reading",
    "check_sum",
    "reason",
    "observation_page",
    "average_page",
    "departure_page",
  ];
  const lines = [fields.join(",")];
  for (const row of state.data.reviewed) {
    lines.push(fields.map((field) => csvEscape(row[field])).join(","));
  }
  return lines.join("\n") + "\n";
}

function reviewedJson() {
  return JSON.stringify(
    {
      station: state.data.station,
      year: state.data.year,
      patram_ran_in_this_repo: false,
      note: state.data.note,
      summary: state.data.summary,
      readings: state.data.reviewed,
    },
    null,
    2
  );
}

function downloadBlob(filename, type, text) {
  const blob = new Blob([text], { type });
  const url = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  document.body.appendChild(link);
  link.click();
  link.remove();
  URL.revokeObjectURL(url);
}

function bindExport() {
  $("export-csv").addEventListener("click", (event) => {
    event.preventDefault();
    downloadBlob("delhi-1877-reviewed.csv", "text/csv;charset=utf-8", reviewedCsv());
  });
  $("export-json").addEventListener("click", (event) => {
    event.preventDefault();
    downloadBlob("delhi-1877-reviewed.json", "application/json;charset=utf-8", reviewedJson());
  });
}

function render() {
  $("station").value = state.station;
  $("month").value = state.month;
  renderChips();
  renderResult();
  renderSources();
  renderYearTable();
  setQuery();
}

function bindEvents() {
  $("picker").addEventListener("change", () => {
    state.station = $("station").value;
    state.month = $("month").value;
    state.useArchiveOcr = false;
    render();
  });
  $("month-chips").addEventListener("click", (event) => {
    const button = event.target.closest("[data-month]");
    if (!button) return;
    state.month = button.dataset.month;
    state.useArchiveOcr = false;
    render();
  });
  $("year-table").addEventListener("click", (event) => {
    const row = event.target.closest("tr[data-month]");
    if (!row) return;
    state.month = row.dataset.month;
    state.useArchiveOcr = false;
    render();
  });
  $("result").addEventListener("click", (event) => {
    if (event.target.id !== "ocr-toggle") return;
    state.useArchiveOcr = !state.useArchiveOcr;
    render();
  });
}

function loadData() {
  if (window.MONSOON_DATA) {
    return window.MONSOON_DATA;
  }
  throw new Error("Could not load station evidence.");
}

function main() {
  state.data = loadData();
  const params = new URLSearchParams(window.location.search);
  const station = params.get("station");
  const month = params.get("month");
  if (station && state.data.stations.includes(station)) {
    state.station = station;
  } else {
    state.station = state.data.default_station;
  }
  if (month && state.data.months.includes(month)) {
    state.month = month;
  } else {
    state.month = state.data.default_month;
  }
  state.useArchiveOcr = params.get("source") === "archive-ocr" && state.month === "June";
  fillPickers();
  bindEvents();
  bindExport();
  render();
}

try {
  main();
} catch (error) {
  $("result").innerHTML = `<p>${escapeHtml(error.message)}</p>`;
}
