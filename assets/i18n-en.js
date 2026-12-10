/* KenvinZone Market Bias Terminal — Bilingual i18n (VI / EN)
 * Vietnamese stays in HTML; English translations live in window.KZ_BIAS_EN.
 * Shares localStorage/cookie key `kz-lang` with the rest of kenvinzone.com.
 */
(function () {
  "use strict";

  window.KZ_BIAS_EN = {
    // Document metadata
    meta_index_title: "Market Bias Terminal · KenvinZone",
    meta_index_desc: "Quantitative Market Bias score (-100 to +100) for Gold, S&P 500, and Nasdaq 100 — updated daily from FRED, CFTC, and SPDR data.",
    meta_stats_title: "Market Bias Journal · Gold & Nasdaq 100 · KenvinZone",
    meta_stats_desc: "Historical Market Bias scores for Gold and Nasdaq 100 since Oct 26, 2026, simulated AURORA setup performance with/against Bias, regimes, macro pillars, and Gamma levels.",

    // Shared header / ecosystem dock / footer
    nav_home: "🏠 Home",
    nav_4h: "📊 4H strategy",
    nav_stats: "📈 Statistics",
    status_loading: "Loading data…",
    aria_theme: "Toggle light/dark theme",
    aria_eco: "KenvinZone Ecosystem",
    aria_eco_mobile: "KenvinZone Ecosystem (Mobile)",
    aria_assets: "Select asset",
    aria_lang_page: "Page language",
    aria_tf: "Timeframe",

    // index.html — Zone 1: Market Bias Gauge
    z1_title_prefix: "01 · Market Bias ",
    tf_weekly: "Weekly",
    tf_daily: "Daily",
    gauge_desc: "Market Bias score gauge from -100 to +100",
    scale_note: "normalized on a −100 → +100 scale",
    playbook_title: "Today's playbook",
    fact_change: "Change",
    fact_coverage: "Data coverage",
    fact_asof: "Data date",

    // index.html — Zone 01b: Weekly vs Daily
    dv_title: "01b · Weekly vs Daily",

    // index.html — Zone 01c: Drivers
    dr_title: "01c · Pillar contributions",
    dr_hint: "contribution to total",
    dr_pos: "Key tailwinds",
    dr_neg: "Key headwinds",

    // index.html — Zone 4: AURORA bridge
    z4_title: "04 · Indicator execution bridge",
    aria_matrix: "Bias – Gamma – AURORA matrix",
    z4_rule: "<strong>3-step framework:</strong> Bias tells you <em>which side has the edge</em>. Gamma tells you <em>where price boundaries sit</em>. Indicators (AURORA, BABYBUMP, ULTIMATE) tell you <em>which candle to enter</em>. Fixed 1R risk per trade.",
    aria_suite: "Combining Bias with each indicator",
    suite_aurora: "Take only 1st / 2nd BREAK, SUNNY (and SMC in Pro) aligned with Bias. Neutral Bias: cut position size.",
    suite_bb: "Scalp and pyramid Setup 1–4 in the Bias direction inside Put Wall – Call Wall. Storm Cloud ⛈ still means stay flat.",
    suite_ult: "Strong Bias: ride the trend with Break / SMC and trail the runner. Neutral Bias: switch to BabyBump Scalper mode, take 60% at 1R.",
    suite_note: "Workflow guideline only. Indicators do not auto-read Bias scores yet; combined performance is being validated on historical data.",

    // index.html — Zone 2: Gamma
    z2_title_prefix: "02 · Gamma levels ",

    // index.html — Zone 3: Slide player
    z3_title: '03 · How to read Market Bias <span class="h-sub">· Interactive slides</span>',
    aria_deck_lang: "Slide language",
    deck_desc: "6-step framework to standardize quantitative reading: combining Bias scores, Gamma boundaries, and live execution with AURORA.",
    deck_tip_badge: "TIP",
    deck_tip_text: "Click the slide player on the right to walk through candlestick dynamics with <strong>Write You</strong> soundtrack.",
    deck_watch: "Watch explainer · 6 slides",
    deck_sub: "click to interact · with Write You soundtrack",

    // index.html — Zone 5: Membership
    z5_title: "05 · Free &amp; VIP Membership",
    z5_desc: "Market Bias Terminal delivers transparent quantitative data for the KenvinZone trading community.",
    cta_telegram: "Join on Telegram",
    cta_waitlist: "Explore AURORA roadmap",
    tier_free_title: "Free",
    tier_free_1: "Weekly / Daily Bias scores for Gold, S&amp;P 500, and Nasdaq",
    tier_free_2: "Clear regime classification &amp; actionable playbook",
    tier_free_3: "Key Put Wall / Call Wall / Gamma Flip levels",
    tier_free_4: "Interactive VI / EN explainer slides",
    tier_vip_title: 'VIP · AURORA <span class="soon">Coming soon</span>',
    tier_vip_1: "Full breakdown of 50+ underlying macro indicators",
    tier_vip_2: "Gamma levels refreshed ahead of London / NY opens",
    tier_vip_3: "Telegram alerts when a regime flips",
    tier_vip_4: "14-day full-suite AURORA indicator access",

    // Footer & noscript
    footer_disclaimer: "Quantitative data for educational purposes only — not investment advice.",
    footer_fine_index: 'Scores and regimes are computed by the Market Bias Platform Python engine from FRED, CFTC, SPDR, and CBOE — no AI scoring overrides. Framework v<span id="fw">—</span> · Updated <span id="generated">—</span>',
    footer_fine_stats: 'Scores and regimes are computed by the Market Bias Platform Python engine from FRED, CFTC, SPDR, and CBOE — no AI scoring overrides. Updated <span id="generated">—</span>.',
    footer_back_bias: "Back to Daily Bias",
    noscript_msg: "JavaScript is required to display live data.",

    // thong-ke.html — Intro & Controls
    st_title: "Market Bias Journal",
    st_lede: 'Every published Gold and Nasdaq 100 Bias score since <span id="since">26/10/2026</span>, logged session by session. Computed automatically each morning and never retroactively edited.',
    st_tf_label: "Timeframe",

    // thong-ke.html — Charts & Cards
    c1_title: "Bias score over time",
    c1_aria: "Line chart of Gold and Nasdaq 100 Bias scores",
    c1_note: 'Shaded zones show engine regime thresholds: Neutral <span id="band-neutral">−7 → +7</span>, Bullish/Bearish up to ±15, Strong beyond ±15. Full scale is −100 → +100.',
    c2_title: "Regime distribution",
    c2_hint: "sessions",
    c3_title: "Session-by-session regime",
    c3_hint: "hover to inspect date",
    c9_title: 'AURORA × Bias setups <span class="h-sub">average return per trade</span>',
    tag_sim_not_live: "Simulated · not live trades",
    c9_note: 'Comparison of taking the same signal <b>with</b> Bias versus <b>against</b> Bias. R is initial trade risk (+0.10R = +10% of initial risk on average). Dimmed cells have fewer than <span class="js-minn">30</span> trades — too small to conclude.',
    c10_title: "Filtering BabyBump against Bias",
    tag_sim: "Simulated",
    c10_note: 'Compares keeping all BabyBump signals versus skipping trades against Daily Bias when |Bias| ≥ <span class="js-th">7</span>. DD is maximum drawdown in R.',
    c11_title: "Forward returns by Bias zone",
    tag_small_sample: "Small sample",
    aria_bucket_asset: "Asset for Bias zone table",
    asset_gold: "Gold",
    c11_note: "Average price change from prior close to 1 and 5 sessions ahead by Daily Bias zone. Bias is a context filter for setups, not a price forecast; 5-session windows overlap and are not independent.",
    st_detail_title: "Asset breakdown",
    aria_detail_asset: "Select asset",
    c4_title: "Pillar contributions",
    c4_hint: "points added to total",
    c5_title_prefix: "Price ",
    c5_aria: "Price chart with dots colored by session regime",
    c5_note: "Each dot marks a published Bias session, colored by that session's regime.",
    c6_title_prefix: "Options Gamma levels ",
    c6_aria: "Put Wall, Call Wall, Gamma Flip and ETF price chart",
    c6_note: 'Prices in ETF units (<span id="gamma-und2">—</span>), nearest expiry each session.',
    c7_title: "Directional check",
    c7_note: "Did price move in the Bias direction afterward? Reference price is the last close before publication. Neutral sessions are excluded.",
    c7_note2: "Below 30 signals the win rate is not statistically significant. Track for reference only.",
    c12_title: "Methodology &amp; limitations",
    c12_li1: "<b>Bias score, Regime, pillars, Gamma:</b> live daily engine outputs kept verbatim as published, never revised retroactively.",
    c12_li2_prefix: "<b>AURORA × Bias setups:</b> ",
    c12_li3: "<b>Not live account results:</b> simulations exclude news slippage, spread widening, weekend gaps, and broker size limits. Real execution typically underperforms simulation.",
    c12_li4: "<b>Sample size:</b> every figure shows its trade or session count. Below 30 is tracking-only. Past performance does not guarantee future results — not investment advice.",
    c12_li5: "<b>Updates:</b> Bias scores refresh automatically each morning; simulation tables refresh periodically as new bar data arrives (period noted below table).",
    c8_title_prefix: "Session log ",
    btn_csv: "Download CSV",
    btn_json: "Download JSON",
    aria_kpi_gold: "Gold summary",
    aria_kpi_nq: "Nasdaq 100 summary",
  };

  function detectLang() {
    var q = null;
    try { q = new URLSearchParams(location.search).get("lang"); } catch (_) {}
    if (q === "en" || q === "vi") return q;
    var c = (document.cookie.match(/(?:^|; )kz-lang=(en|vi)/) || [])[1];
    if (c === "en" || c === "vi") return c;
    var s = null;
    try { s = localStorage.getItem("kz-lang"); } catch (_) {}
    if (s === "en" || s === "vi") return s;
    return "vi";
  }

  var currentLang = detectLang();
  document.documentElement.lang = currentLang;

  var viHtml = new Map();
  var viAria = new Map();
  var viTitle = new Map();
  var viAlt = new Map();
  var viPh = new Map();
  var viMeta = null;

  function captureOriginals() {
    if (viMeta) return;
    var md = document.querySelector('meta[name="description"]');
    viMeta = { title: document.title, desc: md ? md.content : "" };
    document.querySelectorAll("[data-i18n]").forEach(function (el) {
      viHtml.set(el, el.innerHTML);
    });
    document.querySelectorAll("[data-i18n-aria]").forEach(function (el) {
      viAria.set(el, el.getAttribute("aria-label") || "");
    });
    document.querySelectorAll("[data-i18n-title]").forEach(function (el) {
      viTitle.set(el, el.getAttribute("title") || "");
    });
    document.querySelectorAll("[data-i18n-alt]").forEach(function (el) {
      viAlt.set(el, el.getAttribute("alt") || "");
    });
    document.querySelectorAll("[data-i18n-ph]").forEach(function (el) {
      viPh.set(el, el.getAttribute("placeholder") || "");
    });
  }

  function applyDom(lang) {
    captureOriginals();
    var en = lang === "en";
    var D = window.KZ_BIAS_EN || {};
    document.documentElement.lang = lang;

    var isStats = document.body && document.body.classList.contains("stats-page");
    var md = document.querySelector('meta[name="description"]');
    if (en) {
      document.title = isStats ? D.meta_stats_title : D.meta_index_title;
      if (md) md.content = isStats ? D.meta_stats_desc : D.meta_index_desc;
    } else if (viMeta) {
      document.title = viMeta.title;
      if (md) md.content = viMeta.desc;
    }

    viHtml.forEach(function (orig, el) {
      var k = el.getAttribute("data-i18n");
      if (en && D[k] != null) el.innerHTML = D[k];
      else if (!en) el.innerHTML = orig;
    });
    viAria.forEach(function (orig, el) {
      var k = el.getAttribute("data-i18n-aria");
      el.setAttribute("aria-label", en && D[k] != null ? D[k] : orig);
    });
    viTitle.forEach(function (orig, el) {
      var k = el.getAttribute("data-i18n-title");
      el.setAttribute("title", en && D[k] != null ? D[k] : orig);
    });
    viAlt.forEach(function (orig, el) {
      var k = el.getAttribute("data-i18n-alt");
      el.setAttribute("alt", en && D[k] != null ? D[k] : orig);
    });
    viPh.forEach(function (orig, el) {
      var k = el.getAttribute("data-i18n-ph");
      el.setAttribute("placeholder", en && D[k] != null ? D[k] : orig);
    });

    document.querySelectorAll("[data-kz-lang], .zone-deck .seg [data-lang]").forEach(function (btn) {
      var bLang = btn.getAttribute("data-kz-lang") || btn.getAttribute("data-lang");
      btn.setAttribute("aria-selected", String(bLang === lang));
    });
  }

  function setLang(lang, save) {
    if (lang !== "en" && lang !== "vi") lang = "vi";
    currentLang = lang;
    applyDom(lang);
    if (save) {
      try { localStorage.setItem("kz-lang", lang); } catch (_) {}
      try {
        var domainAttr = /\.?kenvinzone\.com$/i.test(location.hostname) ? "; domain=.kenvinzone.com" : "";
        document.cookie = "kz-lang=" + lang + "; path=/" + domainAttr + "; max-age=31536000; SameSite=Lax";
      } catch (_) {}
      try {
        var u = new URL(location.href);
        if (lang === "en") u.searchParams.set("lang", "en");
        else u.searchParams.delete("lang");
        history.replaceState(null, "", u.pathname + u.search + u.hash);
      } catch (_) {}
    }
    document.dispatchEvent(new CustomEvent("kz:lang", { detail: lang }));
  }

  function wirePageSwitcher() {
    document.querySelectorAll("[data-kz-lang]").forEach(function (btn) {
      btn.addEventListener("click", function () {
        setLang(btn.getAttribute("data-kz-lang"), true);
      });
    });
    applyDom(currentLang);
  }

  window.kzBiasI18n = {
    getLang: function () { return currentLang; },
    setLang: setLang,
    t: function (vi, en) { return currentLang === "en" ? en : vi; },
  };
  window.kzT = window.kzBiasI18n.t;

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", wirePageSwitcher);
  } else {
    wirePageSwitcher();
  }
})();
