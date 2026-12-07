/* KenvinZone Market Bias — statistics page (thong-ke.html)
 * Reads data/history.json (written each morning by engine/scripts/export_history_json.py).
 * Engine values are shown verbatim: regimes are never re-classified here.
 */
(() => {
  "use strict";

  const CONFIG = {
    dataUrl: "data/history.json",
    setupUrl: "data/setup-stats.json",
    // Direction test stays hidden until the sample is large enough to mean something.
    // Preview it with ?kiem-dinh=1 in the URL.
    showDirectionTest: false,
    minSignalsForMeaning: 30,
  };

  const ASSET_ORDER = ["GOLD", "NASDAQ"];
  const SERIES_VAR = { GOLD: "--s-gold", NASDAQ: "--s-nq" };
  const REG_ORDER = ["Strong Bullish", "Bullish", "Neutral", "Bearish", "Strong Bearish"];
  const REG = {
    "Strong Bullish": { vi: "Tăng mạnh", v: "--r-sbull" },
    "Bullish": { vi: "Thiên tăng", v: "--r-bull" },
    "Neutral": { vi: "Trung tính", v: "--r-neutral" },
    "Bearish": { vi: "Thiên giảm", v: "--r-bear" },
    "Strong Bearish": { vi: "Giảm mạnh", v: "--r-sbear" },
    "Insufficient Data": { vi: "Thiếu dữ liệu", v: "--r-na" },
  };
  const CAT_VI = {
    liquidity: "Thanh khoản Fed", rates: "Lãi suất & Lạm phát", usd: "Sức mạnh USD", risk: "Tâm lý rủi ro",
    breadth: "Độ rộng thị trường", options: "Quyền chọn / Gamma", positioning: "Vị thế COT",
    flows: "Dòng tiền ETF", gold_specific: "Đặc thù Vàng",
  };

  const state = { tf: "daily", asset: "GOLD", bk: "GOLD", data: null, setup: null, charts: {} };
  const $ = (id) => document.getElementById(id);
  const css = (name) => getComputedStyle(document.documentElement).getPropertyValue(name).trim();
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const reg = (r) => REG[r] || REG["Insufficient Data"];

  // ── Formatting ───────────────────────────────────────────────────────────
  const sign = (v, d = 1) => (v == null ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(d));
  const num = (v, d = 2) => (v == null ? "—" : Number(v).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d }));
  const pct = (v, d = 0) => (v == null ? "—" : (v * 100).toFixed(d) + "%");
  const dmy = (iso) => { if (!iso) return "—"; const [y, m, d] = iso.slice(0, 10).split("-"); return `${d}/${m}/${y}`; };
  const dm = (iso) => { const [, m, d] = iso.slice(0, 10).split("-"); return `${d}/${m}`; };

  // ── Stats helpers ────────────────────────────────────────────────────────
  function summarize(rows) {
    const s = rows.filter((r) => r.score != null);
    if (!s.length) return null;
    const scores = s.map((r) => r.score);
    const mean = scores.reduce((a, b) => a + b, 0) / s.length;
    const sd = s.length > 1 ? Math.sqrt(scores.reduce((a, b) => a + (b - mean) ** 2, 0) / (s.length - 1)) : 0;
    const max = Math.max(...scores), min = Math.min(...scores);
    // ties: report the most recent date (same rule as the Excel export)
    const maxRow = [...s].reverse().find((r) => r.score === max);
    const minRow = [...s].reverse().find((r) => r.score === min);
    let changes = 0;
    for (let i = 1; i < s.length; i++) if (s[i].regime !== s[i - 1].regime) changes++;
    const counts = Object.fromEntries(REG_ORDER.map((k) => [k, s.filter((r) => r.regime === k).length]));
    return { n: s.length, first: s[0], last: s[s.length - 1], mean, sd, max: maxRow, min: minRow, changes, counts };
  }

  // ── Theme ────────────────────────────────────────────────────────────────
  function setTheme(t, save) {
    document.documentElement.setAttribute("data-theme", t);
    if (save) {
      try { localStorage.setItem("kz-theme", t); } catch (_) {}
      try {
        const domainAttr = /\.?kenvinzone\.com$/i.test(location.hostname) ? "; domain=.kenvinzone.com" : "";
        document.cookie = `kz-theme=${t}; path=/${domainAttr}; max-age=31536000; SameSite=Lax`;
      } catch (_) {}
    }
    const btn = $("theme-toggle");
    if (btn) btn.setAttribute("aria-label", t === "dark" ? "Chuyển sang giao diện sáng" : "Chuyển sang giao diện tối");
    if (state.data) renderCharts();
  }

  // ── Floating tooltip for HTML marks ──────────────────────────────────────
  let tipEl;
  function tip(el, html) {
    const show = (e) => {
      tipEl.innerHTML = html; tipEl.classList.add("on");
      const r = el.getBoundingClientRect();
      const x = e && e.clientX ? e.clientX : r.left + r.width / 2;
      const y = e && e.clientY ? e.clientY : r.top;
      tipEl.style.left = Math.min(window.innerWidth - 250, Math.max(8, x + 12)) + "px";
      tipEl.style.top = Math.max(8, y - 54) + "px";
    };
    el.addEventListener("pointermove", show);
    el.addEventListener("focus", () => show());
    el.addEventListener("pointerleave", () => tipEl.classList.remove("on"));
    el.addEventListener("blur", () => tipEl.classList.remove("on"));
  }

  // ── KPI cards ────────────────────────────────────────────────────────────
  function renderKPI(key) {
    const a = state.data.assets[key];
    const s = summarize(a[state.tf]);
    const el = $("kpi-" + key);
    if (!s) { el.innerHTML = `<p class="note">Chưa có dữ liệu ${esc(a.label)}.</p>`; return; }
    const r = reg(s.last.regime);
    el.innerHTML = `
      <div class="st-kpi-top">
        <div class="st-kpi-name"><span class="st-swatch" style="--c:var(${SERIES_VAR[key]})"></span>${esc(a.label)}</div>
        <span class="st-pill" style="--rc:var(${r.v})">${esc(r.vi)}</span>
      </div>
      <div class="st-kpi-score"><span class="v">${sign(s.last.score)}</span><span class="u">điểm mới nhất, ngày ${dmy(s.last.date)}</span></div>
      <dl class="st-facts">
        <div><dt>Số phiên</dt><dd>${s.n}<small>từ ${dmy(s.first.date)}</small></dd></div>
        <div><dt>Trung bình</dt><dd>${sign(s.mean, 2)}<small>độ lệch chuẩn ${num(s.sd)}</small></dd></div>
        <div><dt>Số lần đổi Regime</dt><dd>${s.changes}<small>giữa 2 phiên liền nhau</small></dd></div>
        <div><dt>Cao nhất</dt><dd>${sign(s.max.score, 2)}<small>${dmy(s.max.date)}</small></dd></div>
        <div><dt>Thấp nhất</dt><dd>${sign(s.min.score, 2)}<small>${dmy(s.min.date)}</small></dd></div>
        <div><dt>Phiên Regime mạnh</dt><dd>${s.counts["Strong Bullish"] + s.counts["Strong Bearish"]}<small>trên ${s.n} phiên</small></dd></div>
      </dl>`;
  }

  // ── Charts (Chart.js) ────────────────────────────────────────────────────
  function baseOptions() {
    const text = css("--muted"), grid = css("--s-grid");
    return {
      responsive: true, maintainAspectRatio: false, animation: { duration: 500 },
      interaction: { mode: "index", intersect: false },
      layout: { padding: { right: 8 } },
      plugins: {
        legend: { display: false },
        tooltip: {
          backgroundColor: css("--panel-2"), borderColor: css("--line-2"), borderWidth: 1,
          titleColor: css("--muted"), bodyColor: css("--text"), padding: 10, boxPadding: 4,
          titleFont: { family: "Be Vietnam Pro", size: 12, weight: "500" },
          bodyFont: { family: "JetBrains Mono", size: 12.5, weight: "600" },
          usePointStyle: true,
        },
      },
      scales: {
        x: { grid: { display: false }, border: { color: css("--line-2") },
             ticks: { color: text, font: { family: "JetBrains Mono", size: 11 }, maxRotation: 0, autoSkipPadding: 14 } },
        y: { grid: { color: grid }, border: { display: false },
             ticks: { color: text, font: { family: "JetBrains Mono", size: 11 } } },
      },
    };
  }
  function makeChart(id, config) {
    if (state.charts[id]) state.charts[id].destroy();
    state.charts[id] = new Chart($(id), config);
  }

  // Regime background bands, drawn under the lines.
  const bandsPlugin = {
    id: "regimeBands",
    beforeDatasetsDraw(chart) {
      const th = state.data.regimeThresholds, y = chart.scales.y, a = chart.chartArea, ctx = chart.ctx;
      const bands = [
        [th.strongBullishMin, y.max, "--s-band-sbull"], [th.bullishMin, th.strongBullishMin, "--s-band-bull"],
        [th.bearishMax, th.bullishMin, "--s-band-neutral"], [th.strongBearishMax, th.bearishMax, "--s-band-bear"],
        [y.min, th.strongBearishMax, "--s-band-sbear"],
      ];
      ctx.save();
      for (const [lo, hi, v] of bands) {
        const top = y.getPixelForValue(Math.min(hi, y.max)), bot = y.getPixelForValue(Math.max(lo, y.min));
        if (bot <= top) continue;
        ctx.fillStyle = css(v); ctx.fillRect(a.left, top, a.right - a.left, bot - top);
      }
      ctx.strokeStyle = css("--line-2"); ctx.lineWidth = 1;
      const z = y.getPixelForValue(0); ctx.beginPath(); ctx.moveTo(a.left, z); ctx.lineTo(a.right, z); ctx.stroke();
      ctx.restore();
    },
  };
  // Direct label at the end of each line.
  const endLabelPlugin = {
    id: "endLabels",
    afterDatasetsDraw(chart) {
      const ctx = chart.ctx;
      ctx.save(); ctx.font = "600 12px 'Be Vietnam Pro', sans-serif"; ctx.textBaseline = "middle";
      chart.data.datasets.forEach((ds, i) => {
        if (!ds.endLabel) return;
        const meta = chart.getDatasetMeta(i);
        let k = ds.data.length - 1; while (k >= 0 && ds.data[k] == null) k--;
        if (k < 0 || !meta.data[k]) return;
        const p = meta.data[k];
        ctx.fillStyle = css("--text");
        ctx.fillText(ds.endLabel, Math.min(p.x + 8, chart.chartArea.right - ctx.measureText(ds.endLabel).width), p.y - 12);
      });
      ctx.restore();
    },
  };

  function renderScoreChart() {
    const A = state.data.assets;
    const dates = [...new Set(ASSET_ORDER.flatMap((k) => A[k][state.tf].map((r) => r.date)))].sort();
    const series = ASSET_ORDER.map((k) => {
      const m = Object.fromEntries(A[k][state.tf].map((r) => [r.date, r]));
      const col = css(SERIES_VAR[k]);
      return {
        label: A[k].label, endLabel: A[k].short, data: dates.map((d) => (m[d] ? m[d].score : null)),
        regimes: dates.map((d) => (m[d] ? m[d].regime : null)),
        borderColor: col, backgroundColor: col, borderWidth: 2, pointRadius: dates.length > 40 ? 0 : 3,
        pointHoverRadius: 5, pointBackgroundColor: col, pointBorderColor: css("--panel"), pointBorderWidth: 2,
        spanGaps: true, tension: 0.15,
      };
    });
    const maxAbs = Math.max(20, ...series.flatMap((s) => s.data.filter((v) => v != null).map(Math.abs)));
    const lim = Math.ceil((maxAbs + 4) / 5) * 5;
    const o = baseOptions();
    o.scales.y.min = -lim; o.scales.y.max = lim;
    o.scales.y.ticks.callback = (v) => (v > 0 ? "+" + v : v);
    o.layout.padding.right = 34;
    o.plugins.tooltip.callbacks = {
      title: (it) => dmy(dates[it[0].dataIndex]),
      label: (c) => ` ${sign(c.raw, 2)}  ${c.dataset.endLabel} · ${reg(c.dataset.regimes[c.dataIndex]).vi}`,
    };
    makeChart("chart-score", { type: "line", data: { labels: dates.map(dm), datasets: series }, options: o, plugins: [bandsPlugin, endLabelPlugin] });
    $("legend-score").innerHTML = ASSET_ORDER.map((k) => `<span><i style="--c:var(${SERIES_VAR[k]})"></i>${esc(A[k].label)}</span>`).join("");
  }

  function renderPriceChart() {
    const a = state.data.assets[state.asset];
    $("price-label").textContent = a.price.label;
    $("price-unit").textContent = a.price.unit;
    const since = state.data.since;
    const px = a.prices.filter((p) => p.date >= since);
    const bias = Object.fromEntries(a[state.tf].map((r) => [r.date, r]));
    const col = css(SERIES_VAR[state.asset]);
    const dots = px.map((p) => (bias[p.date] ? p.close : null));
    const dotColors = px.map((p) => (bias[p.date] ? css(reg(bias[p.date].regime).v) : "transparent"));
    const o = baseOptions();
    o.plugins.tooltip.callbacks = {
      title: (it) => dmy(px[it[0].dataIndex].date),
      label: (c) => {
        const b = bias[px[c.dataIndex].date];
        if (c.datasetIndex === 0) return ` ${num(c.raw)}  giá đóng cửa`;
        return b ? ` ${sign(b.score, 2)}  Bias · ${reg(b.regime).vi}` : null;
      },
    };
    o.plugins.tooltip.filter = (c) => c.raw != null;
    o.scales.y.ticks.callback = (v) => Number(v).toLocaleString("en-US");
    makeChart("chart-price", {
      type: "line",
      data: {
        labels: px.map((p) => dm(p.date)),
        datasets: [
          { label: a.price.label, data: px.map((p) => p.close), borderColor: col, borderWidth: 2, pointRadius: 0, tension: 0.1 },
          { label: "Regime", data: dots, showLine: false, pointRadius: 5, pointHoverRadius: 7,
            pointBackgroundColor: dotColors, pointBorderColor: css("--panel"), pointBorderWidth: 2 },
        ],
      },
      options: o,
    });
  }

  function renderGammaChart() {
    const a = state.data.assets[state.asset];
    $("gamma-und").textContent = a.underlying; $("gamma-und2").textContent = a.underlying;
    const g = a.gamma;
    const lines = [
      ["Giá " + a.underlying, "spot", "--text", false],
      ["Put Wall", "putWall", "--r-sbull", false],
      ["Call Wall", "callWall", "--r-sbear", false],
      ["Gamma Flip", "gammaFlip", "--gold", true],
    ];
    $("legend-gamma").innerHTML = lines.map(([l, , v, dash]) => `<span><i class="${dash ? "dash" : ""}" style="--c:var(${v})"></i>${esc(l)}</span>`).join("");
    const o = baseOptions();
    o.plugins.tooltip.callbacks = { title: (it) => dmy(g[it[0].dataIndex].date), label: (c) => ` ${num(c.raw)}  ${c.dataset.label}` };
    makeChart("chart-gamma", {
      type: "line",
      data: {
        labels: g.map((r) => dm(r.date)),
        datasets: lines.map(([label, k, v, dash]) => ({
          label, data: g.map((r) => r[k]), borderColor: css(v), backgroundColor: css(v),
          borderWidth: 2, borderDash: dash ? [5, 4] : [], pointRadius: k === "spot" ? 3 : 0, pointHoverRadius: 5,
          pointBorderColor: css("--panel"), pointBorderWidth: 2, spanGaps: true, tension: 0,
        })),
      },
      options: o,
    });
  }

  function renderCharts() {
    if (typeof Chart === "undefined") return;
    Chart.defaults.font.family = "'Be Vietnam Pro', sans-serif";
    renderScoreChart(); renderPriceChart(); renderGammaChart();
  }

  // ── Regime distribution & strip (HTML marks) ─────────────────────────────
  function renderDistribution() {
    const A = state.data.assets;
    $("dist-hint").textContent = state.tf === "daily" ? "số phiên" : "số tuần";
    const box = $("regime-dist"); box.innerHTML = "";
    for (const k of ASSET_ORDER) {
      const s = summarize(A[k][state.tf]); if (!s) continue;
      const row = document.createElement("div"); row.className = "st-dist-row";
      const lbl = document.createElement("span"); lbl.className = "lbl"; lbl.textContent = A[k].short; row.appendChild(lbl);
      const bar = document.createElement("div"); bar.className = "st-bar";
      for (const r of REG_ORDER) {
        const n = s.counts[r]; if (!n) continue;
        const seg = document.createElement("div"); seg.className = "st-seg"; seg.tabIndex = 0;
        seg.style.flex = String(n); seg.style.setProperty("--rc", `var(${REG[r].v})`);
        if (n / s.n >= 0.08) seg.textContent = n;
        seg.setAttribute("aria-label", `${A[k].short}: ${REG[r].vi} ${n} kỳ`);
        tip(seg, `<b>${n} / ${s.n}</b>${esc(REG[r].vi)} · ${pct(n / s.n)}`);
        bar.appendChild(seg);
      }
      row.appendChild(bar); box.appendChild(row);
    }
    $("regime-keys").innerHTML = REG_ORDER.map((r) => `<span><i style="--rc:var(${REG[r].v})"></i>${esc(REG[r].vi)}</span>`).join("");
  }

  function renderStrip() {
    const A = state.data.assets; const box = $("regime-strip"); box.innerHTML = "";
    let first = null, last = null;
    for (const k of ASSET_ORDER) {
      const rows = A[k][state.tf]; if (!rows.length) continue;
      first = first && first < rows[0].date ? first : rows[0].date;
      last = last && last > rows[rows.length - 1].date ? last : rows[rows.length - 1].date;
      const row = document.createElement("div"); row.className = "st-strip-row";
      const lbl = document.createElement("span"); lbl.className = "lbl"; lbl.textContent = A[k].short; row.appendChild(lbl);
      const cells = document.createElement("div"); cells.className = "st-cells";
      for (const r of rows) {
        const c = document.createElement("span"); c.className = "st-cell"; c.tabIndex = 0;
        c.style.setProperty("--rc", `var(${reg(r.regime).v})`);
        c.setAttribute("aria-label", `${dmy(r.date)}: ${sign(r.score, 2)} ${reg(r.regime).vi}`);
        tip(c, `<b>${sign(r.score, 2)}</b>${dmy(r.date)} · ${esc(reg(r.regime).vi)}`);
        cells.appendChild(c);
      }
      row.appendChild(cells); box.appendChild(row);
    }
    if (first) {
      const ax = document.createElement("div"); ax.className = "st-strip-axis";
      ax.innerHTML = `<span>${dmy(first)}</span><span>${dmy(last)}</span>`; box.appendChild(ax);
    }
  }

  // ── Pillars ──────────────────────────────────────────────────────────────
  function renderPillars() {
    const rows = state.data.assets[state.asset][state.tf];
    const keys = [...new Set(rows.flatMap((r) => Object.keys(r.categories || {})))];
    const last = rows[rows.length - 1] || { categories: {} };
    const avg = Object.fromEntries(keys.map((k) => {
      const v = rows.map((r) => r.categories[k]).filter((x) => x != null);
      return [k, v.length ? v.reduce((a, b) => a + b, 0) / v.length : null];
    }));
    keys.sort((a, b) => Math.abs(avg[b] || 0) - Math.abs(avg[a] || 0));
    const maxAbs = Math.max(1, ...keys.flatMap((k) => [Math.abs(avg[k] || 0), Math.abs(last.categories[k] || 0)]));
    const bar = (v, cls) => {
      if (v == null) return `<div class="st-prow"><div class="st-track"></div><span class="val">—</span></div>`;
      const w = (Math.abs(v) / maxAbs) * 50, col = v >= 0 ? "--r-sbull" : "--r-sbear";
      return `<div class="st-prow"><div class="st-track"><div class="st-fill ${cls}" style="--c:var(${col});left:${v >= 0 ? 50 : 50 - w}%;width:${w}%"></div></div><span class="val">${sign(v, 2)}</span></div>`;
    };
    $("legend-pillars").innerHTML = `<span><i style="--c:var(--text)"></i>Phiên mới nhất (${dmy(last.date)})</span><span><i style="--c:var(--text);opacity:.45"></i>Trung bình cả giai đoạn</span>`;
    $("pillars").innerHTML = keys.map((k) => `<li><span class="name">${esc(CAT_VI[k] || k)}</span><div class="st-pbars">${bar(last.categories[k], "")}${bar(avg[k], "avg")}</div></li>`).join("");
  }

  // ── Session log + CSV ────────────────────────────────────────────────────
  function topPillar(c) {
    const e = Object.entries(c || {}).filter(([, v]) => v != null).sort((a, b) => Math.abs(b[1]) - Math.abs(a[1]))[0];
    return e ? `${CAT_VI[e[0]] || e[0]} ${sign(e[1], 2)}` : "—";
  }
  function renderLog() {
    const a = state.data.assets[state.asset];
    $("log-sub").textContent = `${a.label} · khung ${state.tf === "daily" ? "Ngày" : "Tuần"}`;
    const rows = [...a[state.tf]].reverse();
    $("log-table").innerHTML = `<thead><tr><th>Ngày</th><th class="n">Điểm</th><th>Regime</th><th class="n">Thay đổi</th><th class="n">Độ phủ dữ liệu</th><th>Trụ cột kéo mạnh nhất</th></tr></thead><tbody>` +
      rows.map((r) => `<tr><td>${dmy(r.date)}</td><td class="n">${sign(r.score, 2)}</td><td><span class="rg" style="--rc:var(${reg(r.regime).v})">${esc(reg(r.regime).vi)}</span></td>` +
        `<td class="n ${r.change > 0 ? "pos" : r.change < 0 ? "neg" : ""}">${sign(r.change, 2)}</td><td class="n">${pct(r.coverage, 1)}</td><td>${esc(topPillar(r.categories))}</td></tr>`).join("") + "</tbody>";
  }
  function downloadCSV() {
    const A = state.data.assets;
    const cats = [...new Set(ASSET_ORDER.flatMap((k) => ["daily", "weekly"].flatMap((tf) => A[k][tf].flatMap((r) => Object.keys(r.categories || {})))))];
    const head = ["asset", "timeframe", "date", "score", "regime", "regime_vi", "change", "data_coverage", ...cats.map((c) => "contrib_" + c)];
    const lines = [head.join(",")];
    for (const k of ASSET_ORDER) for (const tf of ["daily", "weekly"]) for (const r of A[k][tf]) {
      lines.push([k, tf, r.date, r.score, r.regime, reg(r.regime).vi, r.change, r.coverage, ...cats.map((c) => r.categories[c])]
        .map((v) => (v == null ? "" : /[",\n]/.test(String(v)) ? `"${String(v).replace(/"/g, '""')}"` : v)).join(","));
    }
    const blob = new Blob(["﻿" + lines.join("\n")], { type: "text/csv;charset=utf-8" });
    const url = URL.createObjectURL(blob), aEl = document.createElement("a");
    aEl.href = url; aEl.download = `kenvinzone-market-bias-${state.data.since}_${(state.data.generatedAt || "").slice(0, 10)}.csv`;
    document.body.appendChild(aEl); aEl.click(); aEl.remove(); setTimeout(() => URL.revokeObjectURL(url), 1000);
  }

  // ── Direction test (hidden by default) ───────────────────────────────────
  function directionStats(key, tf, n) {
    const a = state.data.assets[key], px = a.prices;
    let hit = 0, miss = 0, neutral = 0, pending = 0;
    for (const r of a[tf]) {
      const prev = px.filter((p) => p.date < r.date), next = px.filter((p) => p.date >= r.date);
      if (!prev.length) continue;
      if (r.regime === "Neutral") { neutral++; continue; }
      if (next.length < n) { pending++; continue; }
      const ch = next[n - 1].close / prev[prev.length - 1].close - 1;
      if ((ch > 0) === (r.score > 0)) hit++; else miss++;
    }
    return { hit, miss, neutral, pending };
  }
  function renderDirection() {
    const on = CONFIG.showDirectionTest || new URLSearchParams(location.search).get("kiem-dinh") === "1";
    $("direction-card").hidden = !on;
    if (!on) return;
    let html = `<thead><tr><th>Tài sản</th><th>Khung Bias</th><th>Tầm đo</th><th class="n">Tín hiệu</th><th class="n">Đúng hướng</th><th class="n">Ngược hướng</th><th class="n">Tỷ lệ</th><th class="n">Trung tính</th><th class="n">Chờ dữ liệu giá</th></tr></thead><tbody>`;
    for (const k of ASSET_ORDER) for (const tf of ["daily", "weekly"]) for (const n of [1, 5]) {
      const s = directionStats(k, tf, n), t = s.hit + s.miss;
      html += `<tr><td>${esc(state.data.assets[k].label)}</td><td>${tf === "daily" ? "Ngày" : "Tuần"}</td><td>${n} phiên</td><td class="n">${t}</td><td class="n">${s.hit}</td><td class="n">${s.miss}</td>` +
        `<td class="n">${t ? pct(s.hit / t) : "—"}${t && t < CONFIG.minSignalsForMeaning ? "*" : ""}</td><td class="n">${s.neutral}</td><td class="n">${s.pending}</td></tr>`;
    }
    $("direction-table").innerHTML = html + "</tbody>";
  }

  // ── Setup AURORA × Bias (mô phỏng, data/setup-stats.json) ───────────────
  const ASSET_VI = { GOLD: "Vàng", NASDAQ: "Nasdaq 100" };
  const fmtR = (v) => (v == null ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v).toFixed(2) + "R");
  function heat(v) {
    if (v == null) return `--hc:var(--line);--ha:0`;
    const a = Math.min(1, Math.abs(v) / 0.3) * 0.28;
    return `--hc:var(${v >= 0 ? "--r-sbull" : "--r-sbear"});--ha:${a.toFixed(3)}`;
  }
  function renderSetup() {
    const S = state.setup, minN = CONFIG.minSignalsForMeaning;
    if (!S) { $("setup").hidden = true; return; }
    document.querySelectorAll(".js-minn").forEach((e) => (e.textContent = minN));
    document.querySelectorAll(".js-th").forEach((e) => (e.textContent = S.biasThreshold));
    const cols = [["GOLD", "M1"], ["GOLD", "M5"], ["NASDAQ", "M1"], ["NASDAQ", "M5"]];
    const setups = [...new Set(S.cells.map((c) => c.setup))];
    const cell = (a, tf, g) => S.cells.find((c) => c.asset === a && c.tf === tf && c.setup === g);
    const box = (x) => {
      if (!x || !x.n) return `<div class="v thin">—<small>n=0</small></div>`;
      return `<div class="v${x.n < minN ? " thin" : ""}" style="${heat(x.avgR)}" title="${x.n} lệnh · thắng ${pct(x.win)} · tổng ${sign(x.sumR)}R">${fmtR(x.avgR)}<small>n=${x.n}</small></div>`;
    };
    let html = `<thead><tr><th>Setup</th>${cols.map(([a, tf]) => `<th class="colhead">${ASSET_VI[a]} ${tf}<div class="sub"><span>Cùng chiều</span><span>Ngược chiều</span></div></th>`).join("")}</tr></thead><tbody>`;
    for (const g of setups) {
      const lbl = (S.cells.find((c) => c.setup === g) || {}).setupLabel || g;
      html += `<tr><td>${esc(lbl)}</td>${cols.map(([a, tf]) => { const c = cell(a, tf, g); return `<td class="sc"><div class="pair">${box(c && c.with)}${box(c && c.against)}</div></td>`; }).join("")}</tr>`;
    }
    $("setup-table").innerHTML = html + "</tbody>";
    $("setup-period").textContent = `Giai đoạn mô phỏng ${dmy(S.period.from)} – ${dmy(S.period.to)}. “Cùng chiều”: lệnh BUY khi Bias Ngày ≥ +${S.biasThreshold} hoặc SELL khi ≤ −${S.biasThreshold}; “ngược chiều” là trường hợp còn lại. Lệnh lúc Bias trung tính không nằm trong bảng. Cập nhật ${String(S.generatedAt).replace("T", " ").slice(0, 16)}.`;
    $("method-text").textContent = S.method;
    let f = `<thead><tr><th>Bối cảnh</th><th class="n">Lệnh</th><th class="n">Tổng R</th><th class="n">DD lớn nhất</th></tr></thead><tbody>`;
    for (const r of S.filterBB) {
      f += `<tr><td>${ASSET_VI[r.asset]} ${r.tf} · giữ tất cả</td><td class="n">${r.base.n}</td><td class="n">${sign(r.base.sumR)}R</td><td class="n">${num(r.base.maxDD, 1)}R</td></tr>` +
           `<tr><td><b>${ASSET_VI[r.asset]} ${r.tf} · bỏ lệnh ngược Bias</b></td><td class="n">${r.filtered.n}</td><td class="n ${r.filtered.sumR >= r.base.sumR ? "st-pos" : "st-neg"}">${sign(r.filtered.sumR)}R</td><td class="n ${r.filtered.maxDD <= r.base.maxDD ? "st-pos" : "st-neg"}">${num(r.filtered.maxDD, 1)}R</td></tr>`;
    }
    $("filter-table").innerHTML = f + "</tbody>";
  }

  // ── Giá sau mỗi vùng Bias (tính trực tiếp từ history.json) ───────────────
  function bucketOf(sc, th) {
    if (sc <= th.strongBearishMax) return 0;
    if (sc <= th.bearishMax) return 1;
    if (sc < th.bullishMin) return 2;
    if (sc < th.strongBullishMin) return 3;
    return 4;
  }
  function renderBuckets() {
    const th = state.data.regimeThresholds, a = state.data.assets[state.bk], px = a.prices;
    const names = [`≤ ${sign(th.strongBearishMax, 0)} (Giảm mạnh)`, `${sign(th.strongBearishMax, 0)} → ${sign(th.bearishMax, 0)} (Thiên giảm)`,
      `${sign(th.bearishMax, 0)} → ${sign(th.bullishMin, 0)} (Trung tính)`, `${sign(th.bullishMin, 0)} → ${sign(th.strongBullishMin, 0)} (Thiên tăng)`, `≥ ${sign(th.strongBullishMin, 0)} (Tăng mạnh)`];
    const acc = names.map(() => ({ r1: [], r5: [] }));
    for (const r of a.daily) {
      if (r.score == null) continue;
      const prev = px.filter((p) => p.date < r.date), next = px.filter((p) => p.date >= r.date);
      if (!prev.length || !next.length) continue;
      const ref = prev[prev.length - 1].close, b = acc[bucketOf(r.score, th)];
      b.r1.push(next[0].close / ref - 1);
      if (next.length >= 5) b.r5.push(next[4].close / ref - 1);
    }
    const mean = (v) => (v.length ? v.reduce((x, y) => x + y, 0) / v.length : null);
    const pp = (v) => (v == null ? "—" : (v > 0 ? "+" : v < 0 ? "−" : "") + Math.abs(v * 100).toFixed(2) + "%");
    const cls = (v) => (v == null ? "" : v > 0 ? "st-pos" : "st-neg");
    let html = `<thead><tr><th>Vùng Bias Ngày</th><th class="n">Phiên</th><th class="n">Sau 1 phiên</th><th class="n">Sau 5 phiên</th></tr></thead><tbody>`;
    let tot = 0;
    acc.forEach((b, i) => {
      tot += b.r1.length;
      const m1 = mean(b.r1), m5 = mean(b.r5);
      html += `<tr><td>${names[i]}</td><td class="n">${b.r1.length}</td><td class="n ${cls(m1)}">${pp(m1)}</td><td class="n ${cls(m5)}">${pp(m5)}${b.r5.length && b.r5.length !== b.r1.length ? ` <small>(n=${b.r5.length})</small>` : ""}</td></tr>`;
    });
    $("bucket-table").innerHTML = html + "</tbody>";
    $("bucket-tag").textContent = tot < CONFIG.minSignalsForMeaning ? "Mẫu còn nhỏ" : `${tot} phiên`;
  }

  // ── Status ───────────────────────────────────────────────────────────────
  function renderStatus() {
    const lastDates = ASSET_ORDER.map((k) => (state.data.assets[k].daily.slice(-1)[0] || {}).date).filter(Boolean).sort();
    const last = lastDates[lastDates.length - 1];
    const age = last ? (Date.now() - new Date(last + "T23:59:59+07:00").getTime()) / 36e5 : Infinity;
    const el = $("status"); el.classList.toggle("stale", age > 36);
    $("status-text").textContent = age > 36 ? `Dữ liệu cũ, ngày ${dmy(last)}` : `Dữ liệu đến ${dmy(last)}`;
    $("generated").textContent = (state.data.generatedAt || "").replace("T", " ").slice(0, 16);
    $("since").textContent = dmy(state.data.since);
    const th = state.data.regimeThresholds;
    $("band-neutral").textContent = `${sign(th.bearishMax, 0)} → ${sign(th.bullishMin, 0)}`;
  }

  // ── Render & wiring ──────────────────────────────────────────────────────
  function renderAll() {
    ASSET_ORDER.forEach(renderKPI);
    renderDistribution(); renderStrip(); renderPillars(); renderLog(); renderDirection(); renderSetup(); renderBuckets(); renderStatus();
    renderCharts();
  }
  function selectTab(groupAttr, value) {
    document.querySelectorAll(`[data-${groupAttr}]`).forEach((b) => b.setAttribute("aria-selected", String(b.dataset[groupAttr] === value)));
  }
  function wire() {
    tipEl = document.createElement("div"); tipEl.className = "st-tip"; tipEl.setAttribute("role", "tooltip"); document.body.appendChild(tipEl);
    document.querySelectorAll("[data-tf]").forEach((b) => b.addEventListener("click", () => {
      state.tf = b.dataset.tf; selectTab("tf", state.tf); syncHash(); renderAll();
    }));
    document.querySelectorAll("[data-asset]").forEach((b) => b.addEventListener("click", () => {
      state.asset = b.dataset.asset; selectTab("asset", state.asset); syncHash();
      renderPillars(); renderLog(); if (typeof Chart !== "undefined") { renderPriceChart(); renderGammaChart(); }
    }));
    $("dl-csv").addEventListener("click", downloadCSV);
    document.querySelectorAll("[data-bk]").forEach((b) => b.addEventListener("click", () => {
      state.bk = b.dataset.bk; selectTab("bk", state.bk); if (state.data) renderBuckets();
    }));
    const btn = $("theme-toggle");
    btn.addEventListener("click", () => setTheme(document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark", true));
  }
  function readHash() {
    const [a, tf] = location.hash.replace("#", "").toLowerCase().split("-");
    if (a === "gold" || a === "vang") state.asset = "GOLD";
    if (a === "nasdaq" || a === "nq") state.asset = "NASDAQ";
    if (tf === "daily" || tf === "weekly") state.tf = tf;
    selectTab("tf", state.tf); selectTab("asset", state.asset);
  }
  function syncHash() {
    history.replaceState(null, "", `${location.pathname}${location.search}#${state.asset === "GOLD" ? "gold" : "nasdaq"}-${state.tf}`);
  }

  async function boot() {
    wire(); readHash();
    try {
      const res = await fetch(CONFIG.dataUrl, { cache: "no-cache" });
      if (!res.ok) throw new Error("HTTP " + res.status);
      const data = await res.json();
      if (!data || String(data.schemaVersion).split(".")[0] !== "1") throw new Error("schema " + data?.schemaVersion);
      state.data = data;
      try {
        const rs = await fetch(CONFIG.setupUrl, { cache: "no-cache" });
        if (rs.ok) state.setup = await rs.json();
      } catch (e) { console.warn("[stats] setup-stats missing", e); }
      renderAll();
    } catch (err) {
      console.error("[stats] load failed", err);
      $("status").classList.add("error");
      $("status-text").textContent = "Không tải được dữ liệu lịch sử";
    }
  }
  document.readyState === "loading" ? document.addEventListener("DOMContentLoaded", boot) : boot();
})();
