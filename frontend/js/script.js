/* =============================================================================
   Food Delivery Data Analysis - front-end logic
   - builds the shared navigation, animations (counters, reveal, progress bars)
   - fetches REAL data from the Flask API and draws Chart.js charts
   ============================================================================= */
"use strict";

const API = (window.API_BASE || "") + "/api";
const REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const C = { dark: "#3E2723", brown: "#5D4037", mocha: "#795548", caramel: "#C68E50", beige: "#E8DCC8", text: "#30221D", cream: "#FFF8E7" };
const PALETTE = ["#3E2723", "#5D4037", "#795548", "#C68E50", "#A1887F", "#D7B98E", "#8D6E63", "#6D4C41", "#BCAAA4", "#B08968"];
const NAV = [
  ["/", "Home", "🏠", "home"], ["/dashboard", "Dashboard", "📊", "dashboard"], ["/delivery", "Delivery Analysis", "🛵", "delivery"],
  ["/restaurants", "Restaurant Ratings", "⭐", "restaurants"], ["/customers", "Customer Orders", "👥", "customers"],
  ["/cuisines", "Popular Cuisines", "🍛", "cuisines"], ["/explorer", "Data Explorer", "🔎", "explorer"], ["/about", "About Project", "📘", "about"],
];

/* ---------- helpers ---------- */
const $ = (s, r = document) => r.querySelector(s);
const $$ = (s, r = document) => [...r.querySelectorAll(s)];
const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
const num = (v, d = 0) => (v == null ? "N/A" : Number(v).toLocaleString("en-IN", { minimumFractionDigits: d, maximumFractionDigits: d }));

async function getJSON(path) {
  let res;
  try { res = await fetch(API + path, { headers: { Accept: "application/json" } }); }
  catch (e) { throw new Error("Cannot reach the server. Is the Flask app running?"); }
  let body = null;
  try { body = await res.json(); } catch (e) { /* not json */ }
  if (!res.ok) throw new Error((body && body.error) || `Request failed (${res.status})`);
  return body;
}

function stateHTML(kind, msg) {
  if (kind === "loading") return `<div class="state"><div class="spinner"></div><span>${esc(msg || "Loading data…")}</span></div>`;
  if (kind === "error") return `<div class="state error" role="alert"><strong>Something went wrong</strong><span>${esc(msg)}</span></div>`;
  return `<div class="state"><span style="font-size:2rem">🍽️</span><span>${esc(msg || "No data to show.")}</span></div>`;
}
const showState = (el, kind, msg) => { if (el) el.innerHTML = stateHTML(kind, msg); };

/* ---------- shared layout ---------- */
function buildShell() {
  const page = document.body.dataset.page;
  const title = document.body.dataset.title || "Food Delivery Analysis";
  if (page === "home") document.body.classList.add("has-no-sidebar");
  document.body.insertAdjacentHTML("afterbegin", '<div class="bg-decor" aria-hidden="true"><span></span><span></span><span></span></div>');
  const links = NAV.map(([href, label, icon, key]) =>
    `<a class="nav-item ${key === page ? "active" : ""}" href="${href}"><span aria-hidden="true">${icon}</span>${label}</a>`).join("");
  $("#sidebar").innerHTML = `<a class="brand" href="/"><img class="brand-logo" src="/img/logo.svg" alt="" width="40" height="40"><span class="brand-text">Food Delivery<br>Analysis</span></a>${links}
    <div class="side-foot">FDE Mini Project<br>Chocolate &amp; Vanilla theme</div>`;
  const dd = NAV.slice(1, 7).map(([h, l, i]) => `<a href="${h}">${i} ${l}</a>`).join("");
  $("#topbar").innerHTML = `
    <button class="menu-btn" id="menuBtn" aria-label="Open navigation menu" aria-expanded="false">☰</button>
    <a class="brand" href="/"><img class="brand-logo" src="/img/logo.svg" alt="" width="40" height="40"><span>Food Delivery Analysis</span></a>
    <span class="title">${esc(title)}</span>
    <nav class="top-links" aria-label="Main">
      <a class="hide-sm ${page === "home" ? "active" : ""}" href="/">Home</a>
      <a class="hide-sm ${page === "dashboard" ? "active" : ""}" href="/dashboard">Dashboard</a>
      <div class="dropdown" id="dd"><button class="dropdown-toggle" aria-haspopup="true" aria-expanded="false">Analysis ▾</button>
        <div class="dropdown-menu" role="menu">${dd}</div></div>
      <a class="${page === "about" ? "active" : ""}" href="/about">About</a>
    </nav>`;
  $("#footer").innerHTML = '<a class="footer-brand" href="/"><img class="brand-logo" src="/img/logo.svg" alt="" width="28" height="28"><span>Food Delivery Analysis</span></a><br>Food Delivery Data Analysis · FDE Mini Project · Dataset details on the About page';
  document.body.insertAdjacentHTML("beforeend", '<div class="scrim" id="scrim"></div>');

  const side = $("#sidebar"), scrim = $("#scrim"), btn = $("#menuBtn");
  const toggle = (open) => { side.classList.toggle("open", open); scrim.classList.toggle("show", open); btn.setAttribute("aria-expanded", open); };
  btn.addEventListener("click", () => toggle(!side.classList.contains("open")));
  scrim.addEventListener("click", () => toggle(false));
  const dropdown = $("#dd"), dtoggle = $(".dropdown-toggle", dropdown);
  dtoggle.addEventListener("click", (e) => { e.stopPropagation(); const o = dropdown.classList.toggle("open"); dtoggle.setAttribute("aria-expanded", o); });
  document.addEventListener("click", () => { dropdown.classList.remove("open"); dtoggle.setAttribute("aria-expanded", false); });
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { dropdown.classList.remove("open"); toggle(false); closeModal(); } });

  // smooth fade between pages
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href^='/']");
    if (!a || e.metaKey || e.ctrlKey || e.shiftKey || a.target === "_blank" || REDUCE) return;
    e.preventDefault();
    document.body.classList.add("leaving");
    setTimeout(() => (window.location.href = a.getAttribute("href")), 220);
  });
  window.addEventListener("pageshow", () => document.body.classList.remove("leaving"));
}

/* ---------- animations ---------- */
let revealObserver;
function observeReveals() {
  if (!revealObserver) {
    revealObserver = new IntersectionObserver((entries) => entries.forEach((en) => {
      if (!en.isIntersecting) return;
      en.target.classList.add("in");
      setTimeout(() => en.target.classList.add("settled"), 1100 + (parseFloat(en.target.style.getPropertyValue("--d")) || 0) * 1000);
      $$(".progress-fill[data-width]", en.target).forEach(fillBar);
      if (en.target.matches(".progress-fill[data-width]")) fillBar(en.target);
      revealObserver.unobserve(en.target);
    }), { threshold: 0.12 });
  }
  $$(".reveal:not(.in), .progress-fill[data-width]").forEach((el) => {
    if (REDUCE) { el.classList.add("in", "settled"); if (el.dataset.width) fillBar(el); } else revealObserver.observe(el);
  });
}
function fillBar(el) { requestAnimationFrame(() => { el.style.width = el.dataset.width + "%"; }); }

function animateCounter(el, value, decimals = 0) {
  if (value == null) { el.textContent = "N/A"; return; }
  const prefix = el.dataset.prefix || "", suffix = el.dataset.suffix || "";
  const fmt = (v) => prefix + num(v, decimals) + suffix;
  if (REDUCE) { el.textContent = fmt(value); return; }
  const start = performance.now(), dur = 1500;
  const tick = (t) => {
    const p = Math.min((t - start) / dur, 1), eased = 1 - Math.pow(1 - p, 3);
    el.textContent = fmt(value * eased);
    if (p < 1) requestAnimationFrame(tick); else el.textContent = fmt(value);
  };
  requestAnimationFrame(tick);
}
/* <span class="counter" data-key="total_orders" data-decimals="0"> filled from an object of real values */
function fillCounters(data, root = document) {
  $$(".counter[data-key]", root).forEach((el) => animateCounter(el, data[el.dataset.key], +(el.dataset.decimals || 0)));
}

function progressRow(label, value, percent, suffix = "") {
  return `<div class="progress-row"><div class="meta"><span>${esc(label)}</span><span>${esc(value)}${suffix}</span></div>
    <div class="progress" role="progressbar" aria-valuenow="${percent}" aria-valuemin="0" aria-valuemax="100"><div class="progress-fill" data-width="${Math.min(100, percent)}"></div></div></div>`;
}
function insightsList(el, items) {
  if (!items || !items.length) return showState(el, "empty", "No insights available yet.");
  el.innerHTML = items.map((t) => `<li>${esc(t)}</li>`).join("");
}

/* ---------- tables ---------- */
function renderTable(el, cols, rows, emptyMsg = "No records found.") {
  if (!rows.length) { el.innerHTML = stateHTML("empty", emptyMsg); return; }
  const head = cols.map((c) => `<th>${esc(c.label)}</th>`).join("");
  const body = rows.map((r) => `<tr>${cols.map((c) => `<td>${c.fmt ? c.fmt(r[c.key], r) : esc(r[c.key])}</td>`).join("")}</tr>`).join("");
  el.innerHTML = `<div class="table-wrap"><table><thead><tr>${head}</tr></thead><tbody>${body}</tbody></table></div>`;
}
const fmtRating = (v) => (v == null ? '<span class="na">N/A</span>' : Number(v).toFixed(1));

/* ---------- Chart.js ---------- */
const charts = {};
function prepareChartBoxes() {
  $$(".chart-box").forEach((b) => { if (!$(".state", b)) b.insertAdjacentHTML("afterbegin", stateHTML("loading", "Loading chart…")); });
}
function chartFailed(id, msg) {
  const box = $("#" + id)?.parentElement; if (!box) return;
  box.classList.remove("ready"); const s = $(".state", box); if (s) s.outerHTML = stateHTML("error", msg); else box.insertAdjacentHTML("afterbegin", stateHTML("error", msg));
}
function drawChart(id, type, o) {
  const canvas = $("#" + id); if (!canvas) return;
  if (typeof Chart === "undefined") return chartFailed(id, "Chart.js could not be loaded (check your internet connection).");
  if (!o.labels || !o.labels.length) return chartFailed(id, "No data available for this chart.");
  if (charts[id]) charts[id].destroy();
  const round = type === "doughnut";
  const horizontal = !!o.horizontal;
  const scales = round ? {} : {
    x: { title: { display: !!o.xLabel, text: o.xLabel, color: C.brown, font: { weight: "600" } }, grid: { color: horizontal ? C.beige : "transparent" }, ticks: { color: C.text }, ...(horizontal ? (o.valueAxis || {}) : {}) },
    y: { title: { display: !!o.yLabel, text: o.yLabel, color: C.brown, font: { weight: "600" } }, grid: { color: C.beige }, ticks: { color: C.text }, beginAtZero: true, ...(horizontal ? { grid: { color: "transparent" } } : (o.valueAxis || {})) },
  };
  if (o.y2Label) scales.y1 = { position: "right", title: { display: true, text: o.y2Label, color: C.brown, font: { weight: "600" } }, grid: { drawOnChartArea: false }, ticks: { color: C.text }, beginAtZero: true };
  charts[id] = new Chart(canvas, {
    type,
    data: { labels: o.labels, datasets: o.datasets },
    options: {
      responsive: true, maintainAspectRatio: false, indexAxis: horizontal ? "y" : "x",
      animation: REDUCE ? false : { duration: 1400, easing: "easeOutQuart" },
      cutout: round ? "58%" : undefined,
      plugins: {
        title: { display: true, text: o.title, color: C.dark, font: { size: 15, family: "Georgia, serif", weight: "700" }, padding: { bottom: 12 } },
        legend: { display: o.legend !== false, position: round ? "bottom" : "top", labels: { color: C.text, usePointStyle: true } },
        tooltip: { backgroundColor: C.dark, titleColor: C.cream, bodyColor: C.cream, borderColor: C.caramel, borderWidth: 1, padding: 10, cornerRadius: 10,
          callbacks: o.tooltip ? { label: o.tooltip } : {} },
      },
      scales,
    },
  });
  const box = canvas.parentElement; box.classList.add("ready");
}
const barDS = (label, data, color, extra = {}) => ({ label, data, backgroundColor: color, borderRadius: 8, borderSkipped: false, ...extra });

/* ---------- modal ---------- */
function closeModal() { $(".modal-backdrop.open")?.classList.remove("open"); }
function openModal(title, html) {
  let m = $("#modal");
  if (!m) {
    document.body.insertAdjacentHTML("beforeend", `<div class="modal-backdrop" id="modal" role="dialog" aria-modal="true" aria-labelledby="modalTitle">
      <div class="modal"><div class="modal-head"><h3 id="modalTitle"></h3><button class="modal-close" aria-label="Close dialog">×</button></div><div class="modal-body" id="modalBody"></div></div></div>`);
    m = $("#modal");
    m.addEventListener("click", (e) => { if (e.target === m || e.target.closest(".modal-close")) closeModal(); });
  }
  $("#modalTitle").textContent = title; $("#modalBody").innerHTML = html;
  requestAnimationFrame(() => m.classList.add("open")); $(".modal-close", m).focus();
}

/* =============================================================================
   PAGES
   ============================================================================= */
const pages = {};

/* ---------- Home ---------- */
pages.home = async () => {
  try {
    const d = await getJSON("/dashboard");
    fillCounters(d.kpis, $("#hero-stats"));
    const note = $("#dataset-note"); if (note) note.textContent = d.dataset_note;
  } catch (e) { showState($("#hero-stats-error"), "error", e.message); }
};

/* ---------- Dashboard ---------- */
pages.dashboard = async () => {
  try {
    const d = await getJSON("/dashboard");
    $("#dataset-note").textContent = d.dataset_note + ` Data period: ${d.kpis.first_date} to ${d.kpis.last_date}.`;
    fillCounters(d.kpis);
    const months = d.monthly.map((m) => m.month);
    drawChart("chartMonthly", "line", { labels: months, title: "Monthly Order Trend", xLabel: "Month", yLabel: "Orders",
      datasets: [{ label: "Orders", data: d.monthly.map((m) => m.orders), borderColor: C.brown, backgroundColor: "rgba(198,142,80,.28)", fill: true, tension: .35, pointRadius: 5, pointBackgroundColor: C.caramel }] });
    drawChart("chartCuisine", "doughnut", { labels: d.cuisines.map((c) => c.cuisine), title: "Top 6 Cuisines by Orders",
      datasets: [{ data: d.cuisines.map((c) => c.orders), backgroundColor: PALETTE, borderColor: "#fff", borderWidth: 3 }] });
    drawChart("chartCity", "bar", { labels: d.cities.map((c) => c.city), title: "Orders by City", xLabel: "City", yLabel: "Orders",
      datasets: [barDS("Orders", d.cities.map((c) => c.orders), PALETTE)] });
    drawChart("chartRevenue", "bar", { labels: months, title: "Monthly Revenue", xLabel: "Month", yLabel: "Revenue (sum of order amount)",
      datasets: [barDS("Revenue", d.monthly.map((m) => m.revenue), C.caramel)], tooltip: (c) => ` Revenue: ${num(c.parsed.y, 2)}` });
    const k = d.kpis, rated = k.total_orders - k.missing_ratings;
    $("#coverage").innerHTML = progressRow("Orders with a rating", `${num(rated)} of ${num(k.total_orders)}`, +(100 * rated / k.total_orders).toFixed(1)) +
      `<p class="sub">${num(k.missing_ratings)} orders have no rating. They are kept in the data but left out of rating averages (never guessed).</p>`;
    $("#aov").textContent = num(k.avg_order_value, 2);
    observeReveals();
  } catch (e) { $$(".chart-box canvas").forEach((c) => chartFailed(c.id, e.message)); $("#page-error").innerHTML = stateHTML("error", e.message); }
};

/* ---------- Delivery ---------- */
pages.delivery = async () => {
  try {
    const d = await getJSON("/delivery");
    if (d.empty) { $("#page-error").innerHTML = stateHTML("empty", "No delivery data in the database."); return; }
    const s = d.stats;
    fillCounters({ avg: s.average, min: s.minimum, max: s.maximum, median: s.median, p90: s.p90 });
    drawChart("chartHist", "bar", { labels: d.distribution.map((x) => x.label), title: "Delivery Time Distribution", xLabel: "Delivery time (minutes)", yLabel: "Number of orders",
      datasets: [barDS("Orders", d.distribution.map((x) => x.orders), C.brown, { categoryPercentage: 1, barPercentage: .94 })], tooltip: (c) => ` ${c.parsed.y} orders` });
    drawChart("chartDelCity", "bar", { labels: d.by_city.map((x) => x.city), title: "Average Delivery Time by City", xLabel: "City", yLabel: "Minutes",
      datasets: [barDS("Avg minutes", d.by_city.map((x) => x.avg_minutes), C.caramel)], valueAxis: { beginAtZero: true } });
    drawChart("chartDelCuisine", "bar", { labels: d.by_cuisine.map((x) => x.cuisine), title: "Average Delivery Time by Cuisine", xLabel: "Minutes", yLabel: "Cuisine", horizontal: true,
      datasets: [barDS("Avg minutes", d.by_cuisine.map((x) => x.avg_minutes), C.mocha)] });
    $("#categories").innerHTML = d.categories.map((c) => progressRow(`${c.category} ${{ Fast: "(≤ 30 min)", Standard: "(31–45 min)", Slow: "(> 45 min)" }[c.category] || ""}`, `${num(c.orders)} orders · ${c.percent}`, c.percent, "%")).join("");
    insightsList($("#insights"), d.insights);
    observeReveals();
  } catch (e) { $$(".chart-box canvas").forEach((c) => chartFailed(c.id, e.message)); $("#page-error").innerHTML = stateHTML("error", e.message); }
};

/* ---------- Restaurants ---------- */
pages.restaurants = async () => {
  try {
    const d = await getJSON("/restaurants");
    fillCounters({ avg: d.summary.avg_rating, rated: d.summary.rated_orders, missing: d.summary.missing_ratings, min: d.summary.min_rating, max: d.summary.max_rating }, document);
    $("#rating-note").textContent = d.note;
    drawChart("chartRatingDist", "doughnut", { labels: d.distribution.map((x) => x.band), title: "Restaurant Rating Distribution",
      datasets: [{ data: d.distribution.map((x) => x.orders), backgroundColor: [C.beige, C.mocha, C.caramel, C.dark], borderColor: "#fff", borderWidth: 3 }] });
    drawChart("chartRatingCuisine", "bar", { labels: d.by_cuisine.map((x) => x.cuisine), title: "Average Rating by Cuisine", xLabel: "Cuisine", yLabel: "Average rating (axis starts at 3)",
      datasets: [barDS("Avg rating", d.by_cuisine.map((x) => x.avg_rating), PALETTE)], valueAxis: { min: 3, max: 5 }, tooltip: (c) => ` ${c.parsed.y} / 5` });
    const cols = [{ key: "restaurant", label: "Restaurant", fmt: (v) => `<strong>${esc(v)}</strong>` }, { key: "cuisine", label: "Cuisine" },
      { key: "avg_rating", label: "Avg rating", fmt: (v) => `<strong>${v}</strong> ★` }, { key: "ratings_count", label: "Ratings" }, { key: "avg_delivery", label: "Avg delivery (min)" }];
    renderTable($("#topTable"), cols, d.top); renderTable($("#bottomTable"), cols, d.bottom);
    const metrics = { avg_rating: ["Average rating", { min: 3, max: 5 }], orders: ["Orders", {}], avg_delivery: ["Avg delivery (min)", {}], revenue: ["Revenue", {}] };
    const draw = () => {
      const m = $("#metric").value, list = [...d.comparison].sort((a, b) => (m === "avg_delivery" ? a[m] - b[m] : b[m] - a[m]));
      drawChart("chartCompare", "bar", { labels: list.map((x) => x.restaurant), title: `Restaurant Comparison – ${metrics[m][0]}`, xLabel: metrics[m][0], yLabel: "Restaurant", horizontal: true,
        datasets: [barDS(metrics[m][0], list.map((x) => x[m]), C.mocha)], valueAxis: metrics[m][1] });
    };
    $("#metric").addEventListener("change", draw); draw();
    renderTable($("#compareTable"), [...cols.slice(0, 2), { key: "orders", label: "Orders" }, cols[2], cols[4], { key: "revenue", label: "Revenue", fmt: (v) => num(v, 2) }], d.comparison);
    observeReveals();
  } catch (e) { $$(".chart-box canvas").forEach((c) => chartFailed(c.id, e.message)); $("#page-error").innerHTML = stateHTML("error", e.message); }
};

/* ---------- Customers ---------- */
pages.customers = async () => {
  try {
    const d = await getJSON("/customers"), s = d.summary;
    fillCounters({ ...s }, document);
    $("#cust-note").textContent = d.note;
    insightsList($("#insights"), d.insights);
    renderTable($("#topCustomers"), [{ key: "customer_id", label: "Customer ID", fmt: (v) => `<strong>#${v}</strong>` }, { key: "orders", label: "Orders" },
      { key: "total_spent", label: "Total spent", fmt: (v) => num(v, 2) }, { key: "avg_order_value", label: "Avg order", fmt: (v) => num(v, 2) }, { key: "cities", label: "City" }], d.top_customers);
    drawChart("chartFreq", "bar", { labels: d.frequency.map((x) => x.orders_placed), title: "Ordering Pattern: Customers by Number of Orders", xLabel: "Orders placed by a customer", yLabel: "Customers",
      datasets: [barDS("Customers", d.frequency.map((x) => x.customers), C.brown)] });
    drawChart("chartTrend", "line", { labels: d.monthly.map((x) => x.month), title: "Order Trend Over Time", xLabel: "Month", yLabel: "Orders",
      datasets: [{ label: "Orders", data: d.monthly.map((x) => x.orders), borderColor: C.caramel, backgroundColor: "rgba(93,64,55,.18)", fill: true, tension: .35, pointRadius: 5, pointBackgroundColor: C.brown }] });
    drawChart("chartCustCity", "bar", { labels: d.cities.map((x) => x.city), title: "City-wise Orders and Customers", xLabel: "City", yLabel: "Count",
      datasets: [barDS("Orders", d.cities.map((x) => x.orders), C.brown), barDS("Unique customers", d.cities.map((x) => x.customers), C.caramel)] });
    drawChart("chartWeekday", "bar", { labels: d.weekday.map((x) => x.weekday), title: "Orders by Day of Week", xLabel: "Day", yLabel: "Orders",
      datasets: [barDS("Orders", d.weekday.map((x) => x.orders), C.mocha)] });
    observeReveals();
  } catch (e) { $$(".chart-box canvas").forEach((c) => chartFailed(c.id, e.message)); $("#page-error").innerHTML = stateHTML("error", e.message); }
};

/* ---------- Cuisines ---------- */
pages.cuisines = async () => {
  try {
    const d = await getJSON("/cuisines"), rows = d.cuisines;
    if (!rows.length) { $("#page-error").innerHTML = stateHTML("empty", "No cuisine data."); return; }
    insightsList($("#insights"), d.insights);
    const labels = rows.map((r) => r.cuisine);
    drawChart("chartCuOrders", "bar", { labels, title: "Most Popular Cuisines (Orders)", xLabel: "Orders", yLabel: "Cuisine", horizontal: true, datasets: [barDS("Orders", rows.map((r) => r.orders), PALETTE)] });
    const byRev = [...rows].sort((a, b) => b.revenue - a.revenue);
    drawChart("chartCuRevenue", "bar", { labels: byRev.map((r) => r.cuisine), title: "Cuisine-wise Revenue", xLabel: "Cuisine", yLabel: "Revenue (sum of order amount)",
      datasets: [barDS("Revenue", byRev.map((r) => r.revenue), C.caramel)], tooltip: (c) => ` Revenue: ${num(c.parsed.y, 2)}` });
    drawChart("chartCuCompare", "bar", { labels, title: "Popularity Comparison: Orders vs Revenue", xLabel: "Cuisine", yLabel: "Orders", y2Label: "Revenue",
      datasets: [barDS("Orders", rows.map((r) => r.orders), C.brown, { yAxisID: "y" }), { type: "line", label: "Revenue", data: rows.map((r) => r.revenue), borderColor: C.caramel, backgroundColor: C.caramel, yAxisID: "y1", tension: .3, pointRadius: 5 }] });
    $("#shareBars").innerHTML = rows.map((r) => progressRow(r.cuisine, `${num(r.orders)} orders · ${r.share_percent}`, r.share_percent * 100 / rows[0].share_percent, "%")).join("");
    renderTable($("#cuisineTable"), [{ key: "cuisine", label: "Cuisine", fmt: (v) => `<strong>${esc(v)}</strong>` }, { key: "orders", label: "Orders" }, { key: "share_percent", label: "Share", fmt: (v) => v + "%" },
      { key: "revenue", label: "Revenue", fmt: (v) => num(v, 2) }, { key: "avg_order_value", label: "Avg order value", fmt: (v) => num(v, 2) }, { key: "avg_rating", label: "Avg rating", fmt: fmtRating },
      { key: "avg_delivery", label: "Avg delivery (min)" }, { key: "restaurants", label: "Restaurants" }], rows);
    observeReveals();
  } catch (e) { $$(".chart-box canvas").forEach((c) => chartFailed(c.id, e.message)); $("#page-error").innerHTML = stateHTML("error", e.message); }
};

/* ---------- Data Explorer ---------- */
pages.explorer = async () => {
  const st = { page: 1, page_size: 15, sort: "order_id", direction: "asc", search: "", cuisine: "", city: "", restaurant: "" };
  const cols = [["order_id", "Order ID"], ["order_date", "Date"], ["customer_id", "Customer"], ["restaurant_name", "Restaurant"], ["cuisine_type", "Cuisine"], ["city", "City"],
    ["restaurant_rating", "Rating"], ["delivery_time_minutes", "Delivery (min)"], ["order_amount", "Amount"], ["delivery_category", "Speed", false]];
  let token = 0, lastRows = [];
  $("#thead").innerHTML = `<tr>${cols.map(([k, l, s]) => `<th ${s === false ? "" : `class="sortable" data-sort="${k}" tabindex="0"`}>${l}${s === false ? "" : ' <span class="arrow">▲</span>'}</th>`).join("")}</tr>`;
  try {
    const f = await getJSON("/filters");
    const fill = (id, label, list) => { $(id).innerHTML = `<option value="">All ${label}</option>` + list.map((v) => `<option>${esc(v)}</option>`).join(""); };
    fill("#fCuisine", "cuisines", f.cuisines); fill("#fCity", "cities", f.cities); fill("#fRestaurant", "restaurants", f.restaurants);
  } catch (e) { $("#explorer-msg").innerHTML = stateHTML("error", e.message); }

  async function load() {
    const my = ++token, wrap = $("#tableWrap"); wrap.classList.add("loading"); $("#explorer-msg").innerHTML = "";
    try {
      const qs = new URLSearchParams(Object.entries(st).filter(([, v]) => v !== ""));
      const d = await getJSON("/data?" + qs);
      if (my !== token) return;
      lastRows = d.rows;
      $("#tbody").innerHTML = d.rows.map((r, i) => `<tr data-i="${i}" style="cursor:pointer" tabindex="0"><td>${r.order_id}</td><td>${r.order_date}</td><td>${r.customer_id}</td><td>${esc(r.restaurant_name)}</td>
        <td>${esc(r.cuisine_type)}</td><td>${esc(r.city)}</td><td>${fmtRating(r.restaurant_rating)}</td><td>${r.delivery_time_minutes}</td><td>${num(r.order_amount, 2)}</td>
        <td><span class="badge ${r.delivery_category}">${r.delivery_category}</span></td></tr>`).join("");
      if (!d.rows.length) $("#explorer-msg").innerHTML = stateHTML("empty", "No records match your search or filters.");
      const from = d.total ? (d.page - 1) * d.page_size + 1 : 0, to = Math.min(d.total, d.page * d.page_size);
      $("#pageInfo").textContent = `Showing ${num(from)}–${num(to)} of ${num(d.total)} records`;
      $("#pageNum").textContent = `Page ${d.page} of ${d.pages}`;
      $("#firstBtn").disabled = $("#prevBtn").disabled = d.page <= 1; $("#nextBtn").disabled = $("#lastBtn").disabled = d.page >= d.pages;
      $("#lastBtn").dataset.page = d.pages;
      $$("#thead th").forEach((th) => { th.classList.toggle("sorted", th.dataset.sort === st.sort); th.classList.toggle("desc", th.dataset.sort === st.sort && st.direction === "desc"); });
    } catch (e) { if (my === token) { $("#tbody").innerHTML = ""; $("#explorer-msg").innerHTML = stateHTML("error", e.message); } }
    finally { if (my === token) wrap.classList.remove("loading"); }
  }
  const reset1 = () => { st.page = 1; load(); };
  let timer; $("#search").addEventListener("input", (e) => { clearTimeout(timer); timer = setTimeout(() => { st.search = e.target.value.trim(); reset1(); }, 300); });
  [["#fCuisine", "cuisine"], ["#fCity", "city"], ["#fRestaurant", "restaurant"]].forEach(([id, k]) => $(id).addEventListener("change", (e) => { st[k] = e.target.value; reset1(); }));
  $("#pageSize").addEventListener("change", (e) => { st.page_size = +e.target.value; reset1(); });
  $("#thead").addEventListener("click", (e) => { const th = e.target.closest("th.sortable"); if (!th) return;
    st.direction = st.sort === th.dataset.sort && st.direction === "asc" ? "desc" : "asc"; st.sort = th.dataset.sort; reset1(); });
  $("#thead").addEventListener("keydown", (e) => { if (e.key === "Enter") e.target.click(); });
  $("#firstBtn").addEventListener("click", () => { st.page = 1; load(); });
  $("#prevBtn").addEventListener("click", () => { st.page--; load(); });
  $("#nextBtn").addEventListener("click", () => { st.page++; load(); });
  $("#lastBtn").addEventListener("click", (e) => { st.page = +e.currentTarget.dataset.page; load(); });
  $("#resetBtn").addEventListener("click", () => { Object.assign(st, { page: 1, sort: "order_id", direction: "asc", search: "", cuisine: "", city: "", restaurant: "" });
    $("#search").value = ""; ["#fCuisine", "#fCity", "#fRestaurant"].forEach((i) => ($(i).value = "")); load(); });
  const open = (tr) => { const r = lastRows[+tr.dataset.i]; if (!r) return;
    const item = (l, v) => `<div><small>${l}</small>${v}</div>`;
    openModal(`Order #${r.order_id}`, item("Date", r.order_date) + item("Customer ID", r.customer_id) + item("Restaurant", esc(r.restaurant_name)) + item("Cuisine", esc(r.cuisine_type)) + item("City", esc(r.city)) +
      item("Rating", fmtRating(r.restaurant_rating)) + item("Delivery time", r.delivery_time_minutes + " min") + item("Order amount", num(r.order_amount, 2)) +
      item("Speed category", `<span class="badge ${r.delivery_category}">${r.delivery_category}</span>`) + item("customer_orders (as supplied)", r.customer_orders)); };
  $("#tbody").addEventListener("click", (e) => { const tr = e.target.closest("tr"); if (tr) open(tr); });
  $("#tbody").addEventListener("keydown", (e) => { if (e.key === "Enter") { const tr = e.target.closest("tr"); if (tr) open(tr); } });
  load();
};

/* ---------- About ---------- */
pages.about = async () => {
  getJSON("/dataset-info").then((i) => {
    const el = $("#datasetSource"); el.textContent = "";
    const b = document.createElement("strong"); b.textContent = "Source: "; el.append(b, `${i.source_name}. ${i.note}`);
    if (i.source_url) { const a = document.createElement("a"); a.href = i.source_url; a.textContent = i.source_url; a.rel = "noopener"; a.target = "_blank"; el.append(" URL: ", a); }
    if (i.attribution) el.append(` Attribution: ${i.attribution}`);
  }).catch(() => { $("#datasetSource").textContent = "Source: unavailable"; });
  getJSON("/cleaning-report").then((r) => {
    const pill = (v, l) => `<div class="pill"><b>${v}</b><span>${l}</span></div>`;
    $("#cleaning").innerHTML = `<div class="stat-pills">${pill(num(r.original_records), "Original records")}${pill(num(r.missing_values_total), "Missing values")}${pill(num(r.duplicates_removed), "Duplicates removed")}
      ${pill(num(Object.values(r.outliers).reduce((a, o) => a + o.count, 0)), "Outliers flagged")}${pill(num(r.records_cleaned), "Value-level cleaning actions")}${pill(num(r.final_records), "Final records")}</div>
      <div style="margin-top:16px"></div>`;
    renderTable($("#cleaningTable"), [{ key: "col", label: "Outlier check (IQR)" }, { key: "lo", label: "Lower bound" }, { key: "hi", label: "Upper bound" }, { key: "n", label: "Flagged" }, { key: "p", label: "Percent" }],
      Object.entries(r.outliers).map(([col, o]) => ({ col, lo: o.lower_bound, hi: o.upper_bound, n: o.count, p: o.percent + "%" })));
    $("#methods").innerHTML = `<li><strong>Missing ratings:</strong> ${esc(r.missing_rating_method)}</li><li><strong>Outliers:</strong> ${esc(r.outlier_method)}</li>
      <li><strong>Duplicates:</strong> checked on order_id and on the business key (customer, date, restaurant, amount, delivery time).</li>
      <li><strong>Encoding:</strong> label encoding for cuisine_type, city and restaurant_name (cuisine_code, city_code, restaurant_code).</li>`;
  }).catch((e) => showState($("#cleaning"), "error", e.message));

  getJSON("/sql-queries").then((d) => {
    $("#sqlList").innerHTML = d.queries.map((q, i) => `<div class="acc ${i === 0 ? "open" : ""}"><button class="acc-head" aria-expanded="${i === 0}"><span>${esc(q.id)} · ${esc(q.title)}</span><span class="chev">▾</span></button>
      <div class="acc-body"><div class="acc-inner"><p class="sub">${esc(q.purpose)}</p><pre class="sql">${esc(q.sql)}</pre><strong>Actual output (${q.rows.length} row${q.rows.length === 1 ? "" : "s"}):</strong><div class="out" data-q="${i}" style="margin-top:8px"></div></div></div></div>`).join("");
    d.queries.forEach((q, i) => renderTable($(`.out[data-q="${i}"]`), q.columns.map((c) => ({ key: c, label: c })), q.rows));
    $$(".acc-head").forEach((b) => b.addEventListener("click", () => { const a = b.parentElement; const o = a.classList.toggle("open"); b.setAttribute("aria-expanded", o); }));
  }).catch((e) => showState($("#sqlList"), "error", e.message));

  getJSON("/charts").then((d) => {
    $("#gallery").innerHTML = d.charts.length ? d.charts.map((c) => `<figure><img loading="lazy" src="${c.url}" alt="${esc(c.title)} (Matplotlib/Seaborn chart)"><figcaption>${esc(c.title)}</figcaption></figure>`).join("")
      : stateHTML("empty", "Run python run_pipeline.py to generate the Matplotlib charts.");
  }).catch((e) => showState($("#gallery"), "error", e.message));
  observeReveals();
};

/* ---------- start ---------- */
/* Chart.js is loaded from jsDelivr in each page <head>; if that CDN is blocked, try cdnjs once. */
function ensureChart() {
  if (typeof Chart !== "undefined" || !document.querySelector(".chart-box")) return Promise.resolve();
  return new Promise((resolve) => {
    const s = document.createElement("script");
    s.src = "https://cdnjs.cloudflare.com/ajax/libs/Chart.js/4.4.1/chart.umd.min.js";
    s.onload = s.onerror = () => resolve();
    document.head.appendChild(s);
  });
}
document.addEventListener("DOMContentLoaded", async () => {
  buildShell();
  prepareChartBoxes();
  observeReveals();
  const key = document.body.dataset.page;
  await ensureChart();
  if (pages[key]) pages[key]();
});
window.addEventListener("load", () => { setTimeout(() => $("#page-loader")?.classList.add("hide"), REDUCE ? 0 : 450); });
