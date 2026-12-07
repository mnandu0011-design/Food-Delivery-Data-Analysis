/* Food Delivery Data Analysis - front-end logic (vanilla JS, no external libraries) */
(function () {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const esc = (v) => String(v ?? "").replace(/[&<>"']/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const fmt = (n, d = 0) => Number(n).toLocaleString("en-US", { minimumFractionDigits: d, maximumFractionDigits: d });
  const raf2 = (fn) => requestAnimationFrame(() => requestAnimationFrame(fn));
  const safe = (fn) => { try { return fn(); } catch (e) { return null; } };

  /* ---------------------------------------------------------------- API */
  async function api(url, opts = {}) {
    const ctl = new AbortController();
    const timer = setTimeout(() => ctl.abort(), 20000);
    try {
      const res = await fetch(url, { headers: { Accept: "application/json" }, signal: opts.signal || ctl.signal });
      let data = null;
      try { data = await res.json(); } catch (e) { /* non-JSON body */ }
      if (!res.ok) throw new Error((data && data.error) || "Request failed (" + res.status + ")");
      return data;
    } catch (e) {
      if (e.name === "AbortError" && !opts.signal) throw new Error("The server took too long to respond");
      throw e;
    } finally { clearTimeout(timer); }
  }
  const IMG = (n) => "/static/images/" + n;
  function showError(el, e, retry) {
    if (!el) return;
    el.innerHTML = '<div class="err" role="alert"><img src="' + IMG("food-box.svg") + '" alt="" width="80" height="80"><b>Could not load data</b><p>' + esc(e.message) + "</p>" + (retry ? '<button class="btn btn-sm" type="button" data-retry>Try again</button>' : "") + "</div>";
    const b = $("[data-retry]", el); if (b && retry) b.addEventListener("click", retry);
  }
  function showEmpty(el, title, msg, img) {
    el.innerHTML = '<div class="empty"><img src="' + IMG(img || "noodles.svg") + '" alt="" width="80" height="80"><b>' + esc(title) + "</b><p>" + esc(msg) + "</p></div>";
  }
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  /* ---------------------------------------------------------------- UI chrome */
  const body = document.body;
  requestAnimationFrame(() => body.classList.add("ready"));
  window.addEventListener("pageshow", () => { body.classList.remove("leaving"); const p = $("#pageProgress"); if (p) { p.style.opacity = 0; p.style.width = 0; } });
  if (safe(() => localStorage.getItem("fd-mini")) === "1" && window.innerWidth > 1000) body.classList.add("mini");
  const menuBtn = $("#menuBtn");
  const closeNav = () => { body.classList.remove("nav-open"); menuBtn.setAttribute("aria-expanded", "false"); };
  menuBtn.addEventListener("click", () => { const o = body.classList.toggle("nav-open"); menuBtn.setAttribute("aria-expanded", String(o)); });
  $("#scrim").addEventListener("click", closeNav);
  $("#collapseBtn").addEventListener("click", () => { const m = body.classList.toggle("mini"); safe(() => localStorage.setItem("fd-mini", m ? "1" : "0")); });
  window.addEventListener("resize", debounce(() => { if (window.innerWidth > 1000) closeNav(); }, 150));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") { closeNav(); closeLightbox(); } });

  // smooth page transitions + top progress bar (not for downloads or API links)
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || e.button !== 0 || a.target || a.hasAttribute("download") || a.origin !== location.origin) return;
    if (a.pathname.startsWith("/api/") || a.pathname.startsWith("/download/")) return;
    if (a.pathname === location.pathname && a.search === location.search) return;
    if (a.getAttribute("href").startsWith("#")) return;
    const bar = $("#pageProgress"); if (bar) { bar.style.opacity = 1; bar.style.width = "72%"; }
    if (reduce) return;
    e.preventDefault(); body.classList.add("leaving");
    setTimeout(() => { location.href = a.href; }, 170);
  });

  // button ripple
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn"); if (!b || reduce || b.disabled) return;
    const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height);
    const i = document.createElement("span"); i.className = "rip";
    i.style.cssText = "width:" + s + "px;height:" + s + "px;left:" + (e.clientX - r.left - s / 2) + "px;top:" + (e.clientY - r.top - s / 2) + "px";
    b.appendChild(i); setTimeout(() => i.remove(), 620);
  });

  // tooltip for charts
  const tip = $("#tip");
  function moveTip(x, y) { const w = tip.offsetWidth, h = tip.offsetHeight; tip.style.left = Math.max(8, Math.min(x + 14, innerWidth - w - 8)) + "px"; tip.style.top = Math.max(8, Math.min(y + 14, innerHeight - h - 8)) + "px"; }
  document.addEventListener("pointermove", (e) => { const t = e.target.closest && e.target.closest("[data-tip]"); if (!t) { tip.classList.remove("on"); return; } tip.textContent = t.dataset.tip; tip.classList.add("on"); moveTip(e.clientX, e.clientY); });
  document.addEventListener("pointerleave", () => tip.classList.remove("on"), true);
  window.addEventListener("scroll", () => tip.classList.remove("on"), { passive: true });

  // lightbox
  const lb = $("#lightbox");
  function openLightbox(src, title) { const im = new Image(); im.alt = title; im.src = src; $("#lbBox").replaceChildren(im); $("#lbCap").textContent = title; lb.classList.add("on"); $("#lbClose").focus(); }
  function closeLightbox() { lb.classList.remove("on"); $("#lbBox").replaceChildren(); }
  $("#lbClose").addEventListener("click", closeLightbox);
  lb.addEventListener("click", (e) => { if (e.target === lb) closeLightbox(); });

  // database status pill
  api("/api/health").then((h) => { const p = $("#dbPill"); p.firstElementChild.textContent = "Database connected · " + fmt(h.rows) + " rows"; p.classList.add("ok"); })
    .catch(() => { const p = $("#dbPill"); p.firstElementChild.textContent = "Database unavailable"; p.classList.add("bad"); });

  // reveal on scroll
  const io = "IntersectionObserver" in window ? new IntersectionObserver((es) => es.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("in"); io.unobserve(en.target); } }), { threshold: 0.06 }) : null;
  function reveal(root = document) { $$(".card, .stat, .dark-band, .dish-row figure", root).forEach((el) => { if (el.classList.contains("reveal")) return; el.classList.add("reveal"); io ? io.observe(el) : el.classList.add("in"); }); }

  /* ---------------------------------------------------------------- helpers */
  function countUp(el, target, dec, prefix, suffix) {
    prefix = prefix || ""; suffix = suffix || "";
    const done = () => { el.textContent = prefix + fmt(target, dec) + suffix; };
    if (reduce) return done();
    const t0 = performance.now(), dur = 1100;
    (function tick(t) { const p = Math.min((t - t0) / dur, 1), e = 1 - Math.pow(1 - p, 3); el.textContent = prefix + fmt(target * e, dec) + suffix; if (p < 1) requestAnimationFrame(tick); else done(); })(t0);
  }
  function fillStats(data) { $$("[data-stat]").forEach((el) => { const v = data[el.dataset.stat]; if (v == null) return; countUp(el, +v, +(el.dataset.dec || 0), el.dataset.prefix, el.dataset.suffix); }); }

  const PALETTE = ["var(--forest)", "var(--emerald)", "color-mix(in srgb,var(--emerald) 55%,var(--cream))", "color-mix(in srgb,var(--emerald) 55%,var(--forest))",
    "color-mix(in srgb,var(--emerald) 30%,var(--cream))", "color-mix(in srgb,var(--emerald) 75%,var(--cream))", "color-mix(in srgb,var(--forest) 70%,var(--emerald))", "var(--mint-d)"];

  /* horizontal bars with legend-free labels */
  function bars(el, rows, o) {
    if (!el) return;
    if (!rows.length) return showEmpty(el, "No data", "Nothing matches the current filters.");
    const max = o.max || Math.max(...rows.map((r) => +r[o.value]), 1);
    el.innerHTML = rows.map((r) => '<div class="bar-row" data-tip="' + esc(r[o.label] + ": " + (o.fmt ? o.fmt(r) : fmt(r[o.value]))) + '"><span class="lbl">' + esc(r[o.label]) + '</span><div class="track"><div class="fill' + (o.alt ? " alt" : "") + '" data-w="' + Math.min(100, (+r[o.value] / max) * 100).toFixed(1) + '"></div></div><span class="val">' + esc(o.fmt ? o.fmt(r) : fmt(r[o.value])) + "</span></div>").join("");
    raf2(() => $$(".fill", el).forEach((f, i) => { f.style.transitionDelay = reduce ? "0s" : i * 55 + "ms"; f.style.width = f.dataset.w + "%"; }));
  }

  /* animated donut + interactive legend */
  function donut(el, rows, o) {
    if (!el) return;
    const total = rows.reduce((a, r) => a + (+r[o.value]), 0);
    if (!total) return showEmpty(el, "No data", "Nothing matches the current filters.");
    const R = 38, C = 2 * Math.PI * R; let cum = 0;
    const segs = rows.map((r, i) => { const len = (+r[o.value] / total) * C; const s = { len, off: cum, color: o.colors ? o.colors[i] : PALETTE[i % PALETTE.length], r, pct: (+r[o.value] / total) * 100 }; cum += len; return s; });
    el.innerHTML = '<div class="donut-wrap"><div class="donut"><svg viewBox="0 0 100 100" role="img" aria-label="' + esc(o.aria || "Donut chart") + '"><circle cx="50" cy="50" r="' + R + '" fill="none" stroke="var(--mint)" stroke-width="22"/>' +
      segs.map((s, i) => '<circle class="seg" data-i="' + i + '" cx="50" cy="50" r="' + R + '" style="stroke:' + s.color + '" stroke-dasharray="0 ' + C + '" stroke-dashoffset="' + (-s.off) + '" data-len="' + Math.max(s.len - 0.6, 0) + '" data-tip="' + esc(s.r[o.label] + ": " + fmt(s.r[o.value]) + " (" + s.pct.toFixed(1) + "%)") + '"/>').join("") +
      '</svg><div class="center"><b>' + esc(o.centerBig || fmt(total)) + "</b><span>" + esc(o.centerSmall || "total") + '</span></div></div><div class="dl">' +
      segs.map((s, i) => '<div data-i="' + i + '"><i style="background:' + s.color + '"></i><span class="n">' + esc(s.r[o.label]) + '</span><span class="v">' + fmt(s.r[o.value]) + " <small>" + s.pct.toFixed(1) + "%</small></span></div>").join("") + "</div></div>";
    const hot = (i, on) => { $$('[data-i="' + i + '"]', el).forEach((n) => n.classList.toggle("hot", on)); };
    $$("[data-i]", el).forEach((n) => { n.addEventListener("mouseenter", () => hot(n.dataset.i, true)); n.addEventListener("mouseleave", () => hot(n.dataset.i, false)); });
    raf2(() => $$("circle.seg", el).forEach((c, i) => { c.style.transitionDelay = reduce ? "0s" : i * 70 + "ms"; c.setAttribute("stroke-dasharray", c.dataset.len + " " + C); }));
  }

  /* column chart with axes, gridlines, titles and tooltips */
  function niceMax(v) { const p = Math.pow(10, Math.floor(Math.log10(v || 1))); const f = v / p; return (f <= 1 ? 1 : f <= 2 ? 2 : f <= 5 ? 5 : 10) * p; }
  function columns(el, rows, o) {
    if (!el) return;
    if (!rows.length) return showEmpty(el, "No data", "Nothing matches the current filters.");
    const W = 640, H = 300, L = 54, B = 50, T = 14, Rr = 10, iw = W - L - Rr, ih = H - T - B;
    const top = niceMax(Math.max(...rows.map((r) => +r[o.y]))), step = iw / rows.length, bw = Math.max(Math.min(step * 0.7, 56), 4);
    const ticks = 5; let g = "";
    for (let i = 0; i <= ticks; i++) { const v = (top / ticks) * i, y = T + ih - (v / top) * ih; g += '<line class="gridline" x1="' + L + '" x2="' + (W - Rr) + '" y1="' + y + '" y2="' + y + '"/><text x="' + (L - 8) + '" y="' + (y + 4) + '" text-anchor="end">' + fmt(v) + "</text>"; }
    const every = Math.ceil(rows.length / 16);
    const cols = rows.map((r, i) => {
      const h = (+r[o.y] / top) * ih, x = L + i * step + (step - bw) / 2, y = T + ih - h;
      const t = o.tip ? o.tip(r) : r[o.x] + ": " + fmt(r[o.y]);
      return '<rect class="col' + (r.alt ? " alt" : "") + '" x="' + x.toFixed(1) + '" y="' + y.toFixed(1) + '" width="' + bw.toFixed(1) + '" height="' + Math.max(h, 0).toFixed(1) + '" rx="4" data-tip="' + esc(t) + '" style="transition-delay:' + (reduce ? 0 : i * 28) + 'ms"/>' +
        (i % every === 0 ? '<text x="' + (x + bw / 2).toFixed(1) + '" y="' + (T + ih + 17) + '" text-anchor="middle">' + esc(r[o.x]) + "</text>" : "");
    }).join("");
    let avg = "";
    if (o.avg != null) { const ax = L + ((o.avg - o.xmin) / (o.xmax - o.xmin + 1)) * iw + step / 2 - step / 2; avg = '<line class="avgline" x1="' + ax + '" x2="' + ax + '" y1="' + T + '" y2="' + (T + ih) + '"/><text x="' + (ax + 6) + '" y="' + (T + 11) + '" style="fill:var(--forest)">Average ' + o.avg + " min</text>"; }
    el.innerHTML = '<svg viewBox="0 0 ' + W + " " + H + '" role="img" aria-label="' + esc(o.aria || "Column chart") + '">' + g + '<line class="axis" x1="' + L + '" x2="' + (W - Rr) + '" y1="' + (T + ih) + '" y2="' + (T + ih) + '"/>' + cols + avg +
      '<text class="axtitle" x="' + (L + iw / 2) + '" y="' + (H - 6) + '" text-anchor="middle">' + esc(o.xTitle || "") + '</text><text class="axtitle" transform="rotate(-90)" x="' + (-(T + ih / 2)) + '" y="13" text-anchor="middle">' + esc(o.yTitle || "") + "</text></svg>" +
      (o.legend ? '<div class="legend">' + o.legend.map((l) => '<span><i style="background:' + l[1] + '"></i>' + esc(l[0]) + "</span>").join("") + "</div>" : "");
    el.classList.remove("go"); raf2(() => el.classList.add("go"));
  }

  /* tables - optional header sorting (server callback or client side) */
  function table(el, cols, rows, o = {}) {
    if (!el) return;
    if (!rows.length) { showEmpty(el, o.emptyTitle || "No records match", o.emptyMsg || "Try removing a filter or searching for something else.", "food-box.svg"); return; }
    el.innerHTML = "<table><thead><tr>" + cols.map((c) => {
      const sorted = o.sort && o.sort.key === (c.sortKey || c.key);
      const aria = sorted ? ' aria-sort="' + (o.sort.dir === "asc" ? "ascending" : "descending") + '"' : "";
      const inner = c.sortKey || (o.sort && c.key && !c.nosort) ? '<button type="button" data-sort="' + esc(c.sortKey || c.key) + '">' + esc(c.label) + '<span class="arr" aria-hidden="true">▲</span></button>' : esc(c.label);
      return '<th scope="col" class="' + (c.num ? "num" : "") + '"' + aria + ">" + inner + "</th>";
    }).join("") + "</tr></thead><tbody>" +
      rows.map((r) => "<tr>" + cols.map((c) => { const v = c.render ? c.render(r) : r[c.key]; const empty = v == null || v === ""; return '<td class="' + (c.num ? "num" : "") + (empty ? " na" : "") + '">' + (empty ? (c.empty || "Not given") : c.html ? v : esc(v)) + "</td>"; }).join("") + "</tr>").join("") + "</tbody></table>";
    if (o.onSort) $$("[data-sort]", el).forEach((b) => b.addEventListener("click", () => o.onSort(b.dataset.sort)));
  }
  function clientSortTable(el, cols, rows, def) {
    let st = def || { key: cols[0].key, dir: "desc" };
    const draw = () => {
      const s = [...rows].sort((a, b) => { const x = a[st.key], y = b[st.key]; if (x == null) return 1; if (y == null) return -1; const c = typeof x === "number" ? x - y : String(x).localeCompare(String(y)); return st.dir === "asc" ? c : -c; });
      table(el, cols, s, { sort: st, onSort: (k) => { st = { key: k, dir: st.key === k && st.dir === "desc" ? "asc" : "desc" }; draw(); } });
    };
    draw();
  }

  const KPI_ICON = ["i-bag", "i-users", "i-dollar", "i-clock", "i-pot", "i-star"];
  const cards = (pairs, icons) => pairs.map(([l, v, sub], i) => '<div class="card kpi' + (String(v).length > 12 ? " text" : "") + '"><div class="k-ico"><svg class="ico"><use href="#' + ((icons || KPI_ICON)[i % 6]) + '"/></svg></div><div class="k-body"><span class="k-l">' + esc(l) + "</span><b>" + esc(v) + "</b>" + (sub ? "<small>" + esc(sub) + "</small>" : "") + "</div></div>").join("");
  const miniStats = (pairs) => pairs.map(([v, l]) => "<div><b>" + esc(v) + "</b><span>" + esc(l) + "</span></div>").join("");
  const link = (href, text) => '<a href="' + href + '">' + esc(text) + "</a>";
  const ratingCell = (r) => (r.rating == null ? null : '<span class="stars">★</span> ' + r.rating);
  const orderCols = [
    { key: "order_id", label: "Order ID", num: 1 }, { key: "customer_id", label: "Customer", num: 1 }, { key: "restaurant_name", label: "Restaurant" },
    { key: "cuisine_type", label: "Cuisine", render: (r) => '<span class="tag">' + esc(r.cuisine_type) + "</span>", html: 1 },
    { key: "cost_of_the_order", label: "Cost", num: 1, render: (r) => "$" + fmt(r.cost_of_the_order, 2) },
    { key: "day_of_the_week", label: "Day", render: (r) => '<span class="tag' + (r.day_of_the_week === "Weekend" ? " em" : "") + '">' + esc(r.day_of_the_week) + "</span>", html: 1 },
    { key: "rating", label: "Rating", render: ratingCell, html: 1 }, { key: "food_preparation_time", label: "Prep min", num: 1 }, { key: "delivery_time", label: "Delivery min", num: 1 },
  ];
  const fillSelect = (sel, items, keep) => { const cur = keep ? sel.value : ""; while (sel.options.length > 1) sel.remove(1); items.forEach((x) => sel.add(new Option(x, x))); sel.value = cur; };
  const qs = (obj) => new URLSearchParams(Object.fromEntries(Object.entries(obj).filter(([, v]) => v !== "" && v != null))).toString();

  /* ---------------------------------------------------------------- pages */
  const pages = {
    async home() {
      const [s, c] = await Promise.all([api("/api/stats"), api("/api/cuisines")]);
      fillStats(s);
      c.forEach((x) => { const el = document.getElementById("cnt-" + x.name); if (el) el.textContent = fmt(x.orders) + " orders"; });
    },

    async dashboard() {
      const btn = $("#refreshBtn");
      async function load(isRefresh) {
        if (isRefresh) { btn.classList.add("spin"); btn.disabled = true; }
        try {
          const [s, d, rep, rec] = await Promise.all([api("/api/stats"), api("/api/dashboard"), api("/api/cleaning-report"), api("/api/recent-orders?limit=10")]);
          fillStats(s);
          $("#ratingNote").textContent = fmt(s.ratings_missing) + " orders not rated · average " + s.avg_rating + " / 5";
          bars($("#topRestaurants"), d.top_restaurants, { label: "name", value: "orders" });
          const topSum = d.top_cuisines.reduce((a, r) => a + r.orders, 0), other = s.total_orders - topSum;
          donut($("#topCuisines"), other > 0 ? d.top_cuisines.concat([{ name: "Other cuisines", orders: other }]) : d.top_cuisines, { label: "name", value: "orders", centerBig: fmt(s.cuisines), centerSmall: "cuisines", aria: "Orders by cuisine" });
          const speedColors = ["var(--emerald)", "var(--emerald-l)", "var(--forest)"];
          donut($("#speedBars"), d.speed, { label: "label", value: "orders", colors: speedColors, centerBig: d.delivery.avg + "", centerSmall: "avg minutes", aria: "Orders by delivery speed" });
          $("#speedNote").textContent = "Fastest " + d.delivery.min + " min · slowest " + d.delivery.max + " min · average " + d.delivery.avg + " min.";
          const fast = d.speed.find((x) => x.label === "Fast"), pct = fast ? (fast.orders / s.total_orders) * 100 : 0;
          $("#fastNote").textContent = pct.toFixed(1) + "% of orders arrive in 24 minutes or less.";
          raf2(() => { $("#fastProgress").style.width = pct + "%"; });
          const rr = d.ratings.filter((x) => x.label !== "Not given").reverse().concat(d.ratings.filter((x) => x.label === "Not given")).map((x) => ({ label: x.label === "Not given" ? "Not given" : x.label + " ★", orders: x.orders, alt: x.label === "Not given" }));
          columns($("#ratingCols"), rr, { x: "label", y: "orders", xTitle: "Rating", yTitle: "Orders", aria: "Orders by rating", tip: (r) => r.label + ": " + fmt(r.orders) + " orders", legend: [["Rated orders", "var(--emerald)"], ["Not given (missing)", "var(--emerald-l)"]] });
          const wk = d.weekly, get = (day) => wk.find((x) => x.day === day) || {};
          const metric = (title, key, f) => '<div><h3>' + title + '</h3><div class="bars">' + ["Weekday", "Weekend"].map((day) => { const v = get(day)[key], mx = Math.max(get("Weekday")[key], get("Weekend")[key]); return '<div class="bar-row" data-tip="' + day + ": " + f(v) + '"><span class="lbl">' + day + '</span><div class="track"><div class="fill ' + (day === "Weekday" ? "wd" : "we") + '" data-w="' + ((v / mx) * 100).toFixed(1) + '"></div></div><span class="val">' + f(v) + "</span></div>"; }).join("") + "</div></div>";
          $("#weekly").innerHTML = metric("Orders", "orders", (v) => fmt(v)) + metric("Avg order cost", "avg_cost", (v) => "$" + fmt(v, 2)) + metric("Avg delivery", "avg_delivery", (v) => fmt(v, 1) + " min") + metric("Avg preparation", "avg_prep", (v) => fmt(v, 1) + " min");
          raf2(() => $$("#weekly .fill").forEach((f) => (f.style.width = f.dataset.w + "%")));
          const c = d.customers;
          $("#custInsights").innerHTML = miniStats([[fmt(c.repeat_customers), "repeat customers"], [fmt(c.one_time), "one-time customers"], [c.avg_orders, "orders per customer"], [c.max_orders, "most orders by one customer"]]);
          $("#cleanSummary").innerHTML = miniStats([[fmt(rep.shape_before.rows) + " → " + fmt(rep.shape_after.rows), "rows before and after"], [fmt(rep.rating_missing), "ratings treated as missing"], [rep.duplicates.removed, "duplicates removed"], [rep.restaurant_name_fixes.length + rep.whitespace_fixes.length, "name problems fixed"]]);
          table($("#recentOrders"), orderCols, rec);
          $("#updated").textContent = "Updated " + new Date().toLocaleTimeString();
        } finally { btn.classList.remove("spin"); btn.disabled = false; }
      }
      btn.addEventListener("click", () => load(true).catch((e) => { $("#updated").textContent = "Refresh failed: " + e.message; }));
      await load(false);
    },

    async cleaning() {
      const r = await api("/api/cleaning-report");
      $("#beforeAfter").innerHTML = cards([["Rows before", fmt(r.shape_before.rows)], ["Rows after", fmt(r.shape_after.rows)], ["Columns before", r.shape_before.columns], ["Columns after", r.shape_after.columns, "includes 5 derived columns"]], ["i-table", "i-table", "i-db", "i-db"]);
      table($("#missingTable"), [{ key: "column", label: "Column" }, { key: "before", label: "Missing before", num: 1, render: (x) => fmt(x.before) }, { key: "after", label: "Missing after", num: 1, render: (x) => fmt(x.after) }, { key: "percent_before", label: "% of rows", num: 1, render: (x) => x.percent_before + "%" }], r.missing_values);
      const d = r.duplicates;
      $("#dupBox").innerHTML = miniStats([[d.full_row_duplicates, "full-row duplicates"], [d.duplicate_order_ids, "repeated order IDs"], [d.duplicates_ignoring_order_id, "duplicates ignoring order ID"], [d.removed, "records removed"]]);
      $("#ratingZero").innerHTML = '<p class="muted">Ratings stored as 0 after cleaning: <b>' + r.rating_not_given_as_zero + "</b>. Missing ratings: <b>" + fmt(r.rating_missing) + "</b>. Real ratings: <b>" + fmt(r.rating_available) + "</b>.</p>";
      $("#outMethod").textContent = r.outlier_method + ". Total outliers found: " + r.outliers_total + ".";
      table($("#outlierTable"), [{ key: "column", label: "Column" }, { key: "min", label: "Min", num: 1 }, { key: "q1", label: "Q1", num: 1 }, { key: "median", label: "Median", num: 1 }, { key: "q3", label: "Q3", num: 1 }, { key: "max", label: "Max", num: 1 }, { key: "lower_bound", label: "Lower fence", num: 1 }, { key: "upper_bound", label: "Upper fence", num: 1 }, { key: "outliers", label: "Outliers", num: 1 }, { key: "action", label: "Action" }], r.outliers);
      const fixes = r.restaurant_name_fixes.map((x) => ({ type: "Name repaired", ...x })).concat(r.whitespace_fixes.map((x) => ({ type: "Spaces trimmed", ...x })));
      $("#fixSub").textContent = r.unique_restaurants_before + " distinct restaurant names in the raw file became " + r.unique_restaurants_after + " after cleaning. Cuisine and day values needed " + r.text_standardisation.cuisine_type_changed + " and " + r.text_standardisation.day_of_the_week_changed + " changes.";
      table($("#fixTable"), [{ key: "type", label: "Problem" }, { key: "before", label: "Original value", render: (x) => JSON.stringify(x.before).slice(1, -1) }, { key: "after", label: "Cleaned value" }, { key: "rows", label: "Rows", num: 1 }], fixes);
      table($("#typeTable"), [{ key: "c", label: "Column" }, { key: "b", label: "Before" }, { key: "a", label: "After" }], Object.keys(r.dtypes_after).map((c) => ({ c, b: r.dtypes_before[c] || "(new column)", a: r.dtypes_after[c] })));
      table($("#encTable"), [{ key: "column", label: "Column" }, { key: "rule", label: "Rule" }], r.encoding.concat(r.derived_columns));
      table($("#codeTable"), [{ key: "cuisine", label: "Cuisine" }, { key: "code", label: "Code", num: 1 }], Object.entries(r.cuisine_code_map).map(([cuisine, code]) => ({ cuisine, code })));
      $("#decisions").innerHTML = r.decisions.map((x) => "<li>" + esc(x) + "</li>").join("");
    },

    async visualizations() {
      $$(".chart-card .frame").forEach((f) => {
        const img = $("img", f), ok = () => { f.classList.remove("loading"); img.classList.add("ok"); }, bad = () => { f.classList.remove("loading"); f.classList.add("fail"); };
        if (img.complete) (img.naturalWidth > 0 ? ok : bad)(); else { img.addEventListener("load", ok); img.addEventListener("error", bad); }
        const open = () => { if (!f.classList.contains("fail")) openLightbox(f.dataset.full, f.dataset.title); };
        f.addEventListener("click", open); f.addEventListener("keydown", (e) => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); open(); } });
      });
    },

    async restaurants() {
      const sel = { c: $("#rCuisine"), m: $("#rMin"), l: $("#rLimit"), s: $("#rSearch") };
      const f = await api("/api/filters"); fillSelect(sel.c, f.cuisines);
      let seq = 0;
      async function load() {
        const my = ++seq;
        try {
          const r = await api("/api/restaurants?" + qs({ cuisine: sel.c.value, min_ratings: sel.m.value, limit: sel.l.value, q: sel.s.value.trim() }));
          if (my !== seq) return;
          $("#restSub").textContent = fmt(r.total_restaurants) + " restaurants match" + (r.cuisine ? " in " + r.cuisine : "") + (sel.s.value.trim() ? ' "' + sel.s.value.trim() + '"' : "") + ".";
          bars($("#restBars"), r.top_by_orders.slice(0, 10), { label: "name", value: "orders" });
          $("#bestSub").textContent = "Only restaurants with at least " + r.min_ratings + " ratings. Orders with no rating are ignored.";
          if (r.best_rated.length) bars($("#bestRated"), r.best_rated, { label: "name", value: "avg_rating", max: 5, fmt: (x) => "★ " + x.avg_rating + " (" + x.ratings + ")", alt: 1 }); else showEmpty($("#bestRated"), "No restaurant qualifies", "Try a lower minimum number of ratings or a different cuisine.", "kitchen.svg");
          table($("#restTable"), [{ key: "name", label: "Restaurant", render: (x) => link("/dataset?" + qs({ restaurant: x.name }), x.name), html: 1 }, { key: "cuisine", label: "Cuisine" }, { key: "orders", label: "Orders", num: 1 }, { key: "avg_cost", label: "Avg cost", num: 1, render: (x) => "$" + fmt(x.avg_cost, 2) }, { key: "avg_delivery", label: "Avg delivery (min)", num: 1 }, { key: "avg_rating", label: "Avg rating", num: 1 }, { key: "ratings", label: "Ratings given", num: 1 }], r.top_by_orders, { emptyTitle: "No restaurants found", emptyMsg: "Check the spelling or clear the filters." });
        } catch (e) { if (my === seq) { ["#restBars", "#bestRated", "#restTable"].forEach((s) => showError($(s), e, load)); } }
      }
      [sel.c, sel.m, sel.l].forEach((x) => x.addEventListener("change", load));
      sel.s.addEventListener("input", debounce(load, 300));
      $("#rClear").addEventListener("click", () => { sel.c.value = ""; sel.m.value = "10"; sel.l.value = "25"; sel.s.value = ""; load(); });
      await load();
    },

    async cuisines() {
      const c = await api("/api/cuisines");
      $("#cuiSub").textContent = c.length + " cuisines across " + fmt(c.reduce((a, b) => a + b.orders, 0)) + " orders.";
      const best = [...c].filter((x) => x.ratings >= 30 && x.avg_rating).sort((a, b) => b.avg_rating - a.avg_rating)[0];
      const fast = [...c].filter((x) => x.orders >= 30).sort((a, b) => a.avg_delivery - b.avg_delivery)[0];
      const dear = [...c].sort((a, b) => b.avg_cost - a.avg_cost)[0];
      $("#cuiCards").innerHTML = cards([["Most popular", c[0].name, c[0].share + "% of orders"], ["Highest rated", best ? best.name : "n/a", best ? "★ " + best.avg_rating + " · 30+ ratings" : ""], ["Fastest delivery", fast ? fast.name : "n/a", fast ? fast.avg_delivery + " min · 30+ orders" : ""], ["Highest avg cost", dear.name, "$" + fmt(dear.avg_cost, 2) + " per order"]], ["i-fork", "i-star", "i-clock", "i-dollar"]);
      const top = c.slice(0, 7), rest = c.slice(7).reduce((a, b) => a + b.orders, 0);
      donut($("#cuiDonut"), rest ? top.concat([{ name: "Other cuisines", orders: rest }]) : top, { label: "name", value: "orders", centerBig: String(c.length), centerSmall: "cuisines", aria: "Share of orders by cuisine" });
      bars($("#cuiBars"), c, { label: "name", value: "orders", fmt: (x) => fmt(x.orders) + " · " + x.share + "%" });
      clientSortTable($("#cuiTable"), [{ key: "name", label: "Cuisine", render: (x) => link("/dataset?" + qs({ cuisine: x.name }), x.name), html: 1 }, { key: "orders", label: "Orders", num: 1 }, { key: "restaurants", label: "Restaurants", num: 1 }, { key: "avg_cost", label: "Avg cost", num: 1, render: (x) => "$" + fmt(x.avg_cost, 2) }, { key: "avg_prep", label: "Prep min", num: 1 }, { key: "avg_delivery", label: "Delivery min", num: 1 }, { key: "avg_rating", label: "Avg rating", num: 1 }], c, { key: "orders", dir: "desc" });
    },

    async delivery() {
      const el = { c: $("#dCuisine"), d: $("#dDay"), s: $("#dSpeed"), mn: $("#dMin"), mx: $("#dMax") };
      const f = await api("/api/filters"); fillSelect(el.c, f.cuisines);
      let seq = 0;
      const params = () => ({ cuisine: el.c.value, day: el.d.value, speed: el.s.value, min_delivery: el.mn.value, max_delivery: el.mx.value });
      async function load() {
        const my = ++seq, p = params();
        const labels = { cuisine: "Cuisine", day: "Day", speed: "Speed", min_delivery: "Min", max_delivery: "Max" };
        $("#dChips").innerHTML = Object.entries(p).filter(([, v]) => v !== "").map(([k, v]) => '<span class="chip">' + labels[k] + ": " + esc(v) + (k.endsWith("delivery") ? " min" : "") + "</span>").join("");
        try {
          const d = await api("/api/delivery?" + qs(p));
          if (my !== seq) return;
          $("#dCount").textContent = fmt(d.matching_orders) + " orders match the current filters.";
          if (d.empty) { ["#delCards", "#histo", "#speedBars", "#dayTable", "#slowCui"].forEach((s) => showEmpty($(s), "No orders match", "No delivery in the dataset fits these filters. Use Clear filters to start again.")); return; }
          $("#delCards").innerHTML = cards([["Average delivery", d.summary.avg + " min"], ["Fastest", d.summary.min + " min"], ["Slowest", d.summary.max + " min"], ["Avg prep + delivery", d.summary.avg_total + " min"]], ["i-clock", "i-bike", "i-bike", "i-pot"]);
          columns($("#histo"), d.histogram, { x: "minutes", y: "orders", xTitle: "Delivery time (minutes)", yTitle: "Number of orders", aria: "Delivery time distribution", tip: (r) => r.minutes + " min: " + fmt(r.orders) + " orders" });
          donut($("#speedBars"), d.speed, { label: "label", value: "orders", colors: d.speed.map((s) => ({ Fast: "var(--emerald)", Standard: "var(--emerald-l)", Slow: "var(--forest)" }[s.label])), centerBig: d.summary.avg + "", centerSmall: "avg minutes", aria: "Delivery speed groups" });
          table($("#dayTable"), [{ key: "day", label: "Day type" }, { key: "orders", label: "Orders", num: 1 }, { key: "avg_prep", label: "Prep min", num: 1 }, { key: "avg_delivery", label: "Delivery min", num: 1 }, { key: "avg_total", label: "Total min", num: 1 }], d.by_day);
          if (d.slowest_cuisines.length) bars($("#slowCui"), d.slowest_cuisines, { label: "name", value: "avg_delivery", fmt: (x) => x.avg_delivery + " min" }); else showEmpty($("#slowCui"), "Not enough orders", "A cuisine needs at least 10 matching orders to be ranked.", "noodles.svg");
        } catch (e) { if (my === seq) { $("#dCount").textContent = ""; showError($("#delBody"), e, load); } }
      }
      const wasError = () => $("#delBody .err");
      const run = () => { if (wasError()) location.reload(); else load(); };
      [el.c, el.d, el.s].forEach((x) => x.addEventListener("change", run));
      [el.mn, el.mx].forEach((x) => x.addEventListener("input", debounce(run, 350)));
      $("#dClear").addEventListener("click", () => { Object.values(el).forEach((x) => (x.value = "")); run(); });
      await load();
    },

    async customers() {
      const c = await api("/api/customers"), s = c.summary;
      $("#custCards").innerHTML = cards([["Unique customers", fmt(s.customers)], ["Repeat customers", fmt(s.repeat_customers), fmt((s.repeat_customers / s.customers) * 100, 1) + "% of customers"], ["Avg orders per customer", s.avg_orders], ["Max orders by one customer", s.max_orders, "highest spend $" + fmt(s.max_spend, 2)]], ["i-users", "i-users", "i-bag", "i-star"]);
      columns($("#freqBars"), c.frequency.map((f) => ({ label: String(f.orders_per_customer), v: f.customers })), { x: "label", y: "v", xTitle: "Orders placed by a customer", yTitle: "Number of customers", aria: "Orders per customer", tip: (r) => fmt(r.v) + " customers placed " + r.label + (r.label === "1" ? " order" : " orders") });
      donut($("#repeatDonut"), [{ label: "One-time customers", n: s.one_time }, { label: "Repeat customers", n: s.repeat_customers }], { label: "label", value: "n", colors: ["var(--emerald-l)", "var(--forest)"], centerBig: fmt(s.customers), centerSmall: "customers", aria: "One-time versus repeat customers" });
      table($("#custTable"), [{ key: "customer_id", label: "Customer ID", num: 1, render: (x) => link("/dataset?" + qs({ q: x.customer_id }), x.customer_id), html: 1 }, { key: "orders", label: "Orders", num: 1 }, { key: "total_spent", label: "Total spent", num: 1, render: (x) => "$" + fmt(x.total_spent, 2) }, { key: "avg_cost", label: "Avg order", num: 1, render: (x) => "$" + fmt(x.avg_cost, 2) }], c.top_customers);
    },

    async sql() {
      const qsr = await api("/api/sql"), host = $("#sqlList");
      $("#sqlSub").insertAdjacentHTML("beforeend", " <b>" + qsr.length + " queries</b> are shown.");
      host.innerHTML = qsr.map((q, i) => {
        const one = q.rows.length === 1;
        const big = one && q.columns.length >= 1 ? '<div class="big"><b>' + esc(typeof q.rows[0][q.columns[0]] === "number" ? fmt(q.rows[0][q.columns[0]], Number.isInteger(q.rows[0][q.columns[0]]) ? 0 : 2) : q.rows[0][q.columns[0]]) + "</b><span>" + esc(q.columns[0].replace(/_/g, " ")) + "</span></div>" : "";
        return '<article class="card sql-card"><span class="badge">Query ' + (i + 1) + "</span><h2>" + esc(q.title) + '</h2><p class="why">' + esc(q.explain) + '</p><div class="code-box"><button class="copy-btn" type="button" data-copy="' + i + '">Copy SQL</button><pre><code>' + esc(q.sql) + '</code></pre></div><div class="sql-meta"><span class="tag">' + q.rows.length + (q.rows.length === 1 ? " row" : " rows") + '</span><span class="tag">' + q.columns.length + " columns</span></div><div class=\"res" + (one && big ? "" : " one") + '">' + big + '<div class="table-wrap" id="sq' + i + '"></div></div></article>';
      }).join("");
      qsr.forEach((q, i) => table($("#sq" + i), q.columns.map((c) => ({ key: c, label: c.replace(/_/g, " "), num: typeof (q.rows[0] || {})[c] === "number", empty: "NULL" })), q.rows));
      host.addEventListener("click", (e) => {
        const b = e.target.closest("[data-copy]"); if (!b) return;
        const text = qsr[+b.dataset.copy].sql, done = () => { b.textContent = "Copied"; setTimeout(() => (b.textContent = "Copy SQL"), 1400); };
        if (navigator.clipboard && window.isSecureContext) navigator.clipboard.writeText(text).then(done, () => { b.textContent = "Copy failed"; }); else { const ta = document.createElement("textarea"); ta.value = text; document.body.appendChild(ta); ta.select(); const ok = safe(() => document.execCommand("copy")); ta.remove(); if (ok) done(); else b.textContent = "Copy failed"; }
      });
      reveal(host);
    },

    async dataset() {
      const F = { q: $("#fq"), cuisine: $("#fc"), restaurant: $("#fr"), day: $("#fd"), speed: $("#fs"), rating: $("#fk"), min_delivery: $("#fmin"), max_delivery: $("#fmax") };
      const size = $("#fsize"), box = $("#dsTable"), info = $("#pageInfo"), pageNo = $("#pageNo");
      const st = { page: 1, sort: "order_id", dir: "asc", pages: 1 };
      const u = new URLSearchParams(location.search);
      let seq = 0;
      const [f] = await Promise.all([api("/api/filters")]);
      fillSelect(F.cuisine, f.cuisines);
      $("#restList").innerHTML = f.restaurants.map((r) => '<option value="' + esc(r) + '"></option>').join("");
      Object.entries(F).forEach(([k, el]) => { if (u.get(k)) el.value = u.get(k); });
      if (u.get("sort")) st.sort = u.get("sort"); if (u.get("dir")) st.dir = u.get("dir");
      if (+u.get("page") > 0) st.page = +u.get("page"); if (u.get("size") && [...size.options].some((o) => o.value === u.get("size"))) size.value = u.get("size");
      const filt = () => Object.fromEntries(Object.entries(F).map(([k, el]) => [k, el.value.trim()]));
      const labels = { q: "Search", cuisine: "Cuisine", restaurant: "Restaurant", day: "Day", speed: "Speed", rating: "Rating", min_delivery: "Min delivery", max_delivery: "Max delivery" };
      function syncUrl(p) { safe(() => history.replaceState(null, "", location.pathname + (qs({ ...p, sort: st.sort === "order_id" && st.dir === "asc" ? "" : st.sort, dir: st.sort === "order_id" && st.dir === "asc" ? "" : st.dir, page: st.page > 1 ? st.page : "", size: size.value !== "15" ? size.value : "" }) ? "?" + qs({ ...p, sort: st.sort === "order_id" && st.dir === "asc" ? "" : st.sort, dir: st.sort === "order_id" && st.dir === "asc" ? "" : st.dir, page: st.page > 1 ? st.page : "", size: size.value !== "15" ? size.value : "" }) : ""))); }
      async function load() {
        const my = ++seq, p = filt();
        $("#fchips").innerHTML = Object.entries(p).filter(([, v]) => v !== "").map(([k, v]) => '<span class="chip">' + labels[k] + ": " + esc(v === "none" ? "Not given" : v) + "</span>").join("");
        $("#exportBtn").href = "/api/dataset/export?" + qs({ ...p, sort: st.sort, dir: st.dir });
        syncUrl(p);
        box.innerHTML = '<div class="loader" role="status" aria-label="Loading"></div>';
        try {
          const r = await api("/api/dataset?" + qs({ ...p, page: st.page, size: size.value, sort: st.sort, dir: st.dir }));
          if (my !== seq) return;
          st.pages = r.pages;
          if (r.page > r.pages) { st.page = r.pages; return load(); }
          const cols = orderCols.map((c) => ({ ...c, sortKey: c.key }));
          table(box, cols, r.rows, { sort: { key: st.sort, dir: st.dir }, onSort: (k) => { st.dir = st.sort === k && st.dir === "asc" ? "desc" : "asc"; st.sort = k; st.page = 1; load(); }, emptyTitle: "No records match your filters", emptyMsg: "Try a different search or press Clear filters." });
          info.textContent = r.total ? "Showing " + fmt((r.page - 1) * r.size + 1) + "–" + fmt(Math.min(r.page * r.size, r.total)) + " of " + fmt(r.total) + " records · page " + r.page + " of " + r.pages : "0 records";
          pageNo.value = r.page; pageNo.max = r.pages;
          $("#first").disabled = $("#prev").disabled = r.page <= 1; $("#next").disabled = $("#last").disabled = r.page >= r.pages;
        } catch (e) { if (my === seq) { showError(box, e, load); info.textContent = ""; } }
      }
      const reset = () => { st.page = 1; load(); };
      [F.cuisine, F.day, F.speed, F.rating, size].forEach((el) => el.addEventListener("change", reset));
      [F.q, F.restaurant, F.min_delivery, F.max_delivery].forEach((el) => el.addEventListener("input", debounce(reset, 320)));
      $("#first").addEventListener("click", () => { st.page = 1; load(); });
      $("#prev").addEventListener("click", () => { st.page = Math.max(1, st.page - 1); load(); });
      $("#next").addEventListener("click", () => { st.page = Math.min(st.pages, st.page + 1); load(); });
      $("#last").addEventListener("click", () => { st.page = st.pages; load(); });
      pageNo.addEventListener("change", () => { const v = parseInt(pageNo.value, 10); st.page = Number.isFinite(v) ? Math.min(Math.max(v, 1), st.pages) : 1; load(); });
      $("#fclear").addEventListener("click", () => { Object.values(F).forEach((el) => (el.value = "")); st.sort = "order_id"; st.dir = "asc"; reset(); });
      await load();
    },

    async about() {
      const h = await api("/api/health"), c = await api("/api/charts");
      $("#aboutHealth").innerHTML = miniStats([[h.status.toUpperCase(), "API status"], [fmt(h.rows), "rows in SQLite"], [c.charts.filter((x) => x.exists).length + " / " + c.charts.length, "charts present"], [h.database, "database"]]);
    },
  };

  /* ---------------------------------------------------------------- start */
  const key = document.body.dataset.page;
  reveal();
  const run = pages[key];
  if (run) run().then(() => reveal()).catch((e) => {
    console.error(e);
    const head = $(".page-head") || $("#main");
    head.insertAdjacentHTML("afterend", '<div class="card notice" id="pageErr"></div>');
    showError($("#pageErr"), e, () => location.reload());
  });
})();
