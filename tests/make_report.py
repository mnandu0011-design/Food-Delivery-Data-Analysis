"""Builds TESTING_REPORT.md from tests/results/*.json (real run output)."""
import json, os, datetime, platform, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
api = json.load(open(os.path.join(HERE, "results", "api_results.json")))
br = json.load(open(os.path.join(HERE, "results", "browser_results.json")))
allr = api + br
esc = lambda s: str(s).replace("|", "\\|").replace("\n", " ")[:170]

# Defects discovered while running the project -> fix that was applied
DEFECTS = [
 ("Original cleaning report", "3 rows of `Bubby's ` (trailing space) were silently trimmed but never listed, so the report did not match what the code did.", "Cleaning rewritten: whitespace fixes are logged and shown separately. Test 'Report whitespace fix' now proves report = reality."),
 ("Original cleaning report", "Outlier sentence ('values are inside realistic ranges') and encoding text were typed by hand, not computed.", "Report is built only from measured values (`cleaning_report.py`); outlier counts are re-computed independently in tests."),
 ("Original charts", "Rating chart legend showed one swatch for three differently coloured bars; correlation heat-map had a washed-out scale; no legends on weekday/prep charts.", "All 7 charts redrawn: meaningful legends, % labels, masked heat-map with -1..+1 theme scale, no overlaps."),
 ("Chart rewrite (mine)", "`bar_label` crashed (`'list' object has no attribute 'patches'`) in the first version of the new chart script.", "Passed the bar container instead of a list. Charts re-generated and viewed."),
 ("Chart rewrite (mine)", "Box-plot legend overlapped the 'Italian' box.", "Legend moved below the axis."),
 ("Browser probe", "Every page contained one image with an empty `src` (lightbox placeholder) - flagged as a broken image on all 44 page/viewport combinations.", "Lightbox image is now created only when a chart is opened."),
 ("Visual review", "'Weekday and weekend' select text was cut off at tablet width; dataset search placeholder truncated.", "Labels shortened ('Any day', 'Name or ID')."),
 ("Visual review", "Dataset table was 71 px wider than its card at 1440 px (last column clipped).", "Cell padding reduced, header labels shortened, derived 'Total' column removed from the display table."),
 ("Visual review", "'Not given' column appeared first in the dashboard rating chart; some donut slices looked grey (off-theme).", "Order is 3,4,5 then Not given; donut palette blended only from forest/emerald/cream."),
 ("Original project (gaps, from code review + running it)", "Missing features required by the brief: no table sorting, no restaurant or delivery-time filters, no CSV export, no report/cleaned-data downloads, no dashboard refresh, no retry on API errors, no chart legends or tooltips, no `/api/dashboard` endpoint. The DB connection was writable. Input validation was limited (e.g. no sort/filter validation). On the Home page the same four SVGs were used twice in two sections. The 404 handler rendered the About page.", "All added or fixed (see README): sort, filters, exports, downloads, refresh, retry buttons, legends/tooltips, `/api/dashboard`, read-only DB (`mode=ro`), strict 400/404/405/503 handling, each SVG used once per page, dedicated error page."),
 ("My own test code", "First test runs showed 10 failures that were bugs in the tests: helper functions defined after use, harness mis-reading tuple results such as `(0, 0)`.", "Harness now uses an explicit `res()` marker; a deliberate wrong expectation was run to prove tests can fail."),
 ("My own test code", "Tooltip test hovered the empty hole of a donut ring; later a stale test expected the old bar order; deliberate 404 page counted as a console error.", "Test hovers a real ring point, expects the new order, and excludes intentionally injected failures. Behaviour was also confirmed manually."),
 ("Test environment", "`fuser` is not installed, so early 'restarts' did not stop the old server and some screenshots showed cached templates.", "Old process killed by PID. The browser suite always starts its own fresh server on a random port, so its results are not affected."),
]
NOT_TESTED = [
 ("`pip install -r requirements.txt`", "The test machine has no internet access (pip could not resolve any host). Packages were already installed: Flask 3.1.3, pandas 3.0.6, numpy 2.5.4, matplotlib 3.11.2, seaborn 0.13.2."),
 ("Gunicorn start command (`gunicorn app:app ...`)", "gunicorn is not installed and cannot be downloaded here. The same `app:app` object was imported and exercised with Flask's test client and the Flask server; the exact gunicorn command itself was NOT run."),
 ("Real deployment on Render.com", "No Render account / network. `render.yaml` was parsed as valid YAML, `build.sh` passed `bash -n`, and the build steps (without pip) plus the auto-rebuild fallback were run from a copy with all generated files deleted - but a real Render build was NOT performed."),
 ("Compatibility with pandas 2.x", "Only pandas 3.0.6 is available. `requirements.txt` allows pandas >=2.2,<4, which is expected to work but was NOT tested."),
 ("Google Fonts (Fraunces, Plus Jakarta Sans)", "No internet in the test browser, so the fallback serif/sans-serif fonts were what the screenshots and tests used. The CSS declares the fallbacks; the web fonts themselves were NOT loaded."),
 ("Browsers other than Chromium; physical phones/tablets", "Only headless Chromium (Playwright) was used. Mobile/tablet results come from emulated viewports (390x844, 320x640, 820x1100), not real devices. Safari/Firefox were NOT tested."),
 ("Screen-reader behaviour", "Landmarks, alt text, aria-sort, aria-expanded and keyboard focus were checked in code/DOM; actual screen readers (NVDA, VoiceOver) were NOT used."),
]
groups = {}
for r in allr: groups.setdefault(r["group"], []).append(r)
fixmap = {"Bubby": DEFECTS[0][2], "Used images": "SVGs assigned so none repeats on one page.", "Rating column chart": DEFECTS[8][2], "Chart tooltips": "Verified behaviour; test corrected (see defects).", "console errors": DEFECTS[5][2]}
npass = sum(r["status"] == "PASS" for r in allr)
L = ["# Testing Report", "", f"*Generated {datetime.date.today()} by `tests/make_report.py` from the real output of `tests/test_api.py` and `tests/test_browser.py`.*", "",
     "## Summary", "", f"* **{len(allr)} automated checks executed - {npass} PASS, {len(allr) - npass} FAIL.**",
     f"* API / data / SQL / database checks: {len(api)} · Browser checks (Chromium, 5 viewports): {len(br)}",
     f"* Environment: Python {platform.python_version()}, Chromium via Playwright 1.63, Linux sandbox without internet.",
     "* Anything that could not be run is listed under **NOT TESTED** below. Nothing there is claimed as passed.", "",
     "How to reproduce: `python tests/test_api.py`, `python tests/test_browser.py`, then `python tests/make_report.py`.", "",
     "## Defects found while testing and the fixes applied", "", "| # | Where | Problem found | Fix applied |", "|---|---|---|---|"]
L += [f"| {i} | {w} | {esc(p)} | {esc(f)} |" for i, (w, p, f) in enumerate(DEFECTS, 1)]
L += ["", "## NOT TESTED", "", "| Item | Why it could not be tested / what was done instead |", "|---|---|"] + [f"| {a} | {esc(b)} |" for a, b in NOT_TESTED]
L += ["", "## Requirement-to-test map", "",
 "| Brief item | Evidence |", "|---|---|",
 "| 14.1 Install dependencies | **NOT TESTED** (no network). Installed versions recorded above |",
 "| 14.2 Data cleaning script | Cold-start run from a copy with all generated files removed: `Cleaned 1898 -> 1898 rows`; group *Data* and *Cleaning report* |",
 "| 14.3-14.4 DB init + records | Group *Database* (rows, NULLs, constraints, equality with CSV, read-only) |",
 "| 14.5 Seven visualizations | Group *Charts/Files* (7 valid PNGs served) + browser *Visualizations page* (7 loaded, lightbox) |",
 "| 14.6-14.8 Flask, every endpoint, every SQL query | Groups *API*, *Accuracy*, *Dataset API*, *SQL* |",
 "| 14.9-14.11 Pages, navigation, JavaScript | Groups *Navigation*, *Dashboard*, *Dataset page*, *Restaurants/Cuisines/Delivery/Customers/SQL/Cleaning/About page* |",
 "| 14.12-14.13 Console errors, broken images | Group *Console* and per-viewport checks in *Responsive* |",
 "| 14.14 Mobile responsiveness | Group *Responsive* (desktop, laptop, tablet, mobile, 320 px) + *Sidebar & mobile nav* |",
 "| 14.15 Render configuration | `render.yaml` parse, `build.sh` syntax, cold build simulation; **real Render deploy and gunicorn NOT TESTED** |", ""]
L += ["## Detailed results", ""]
for g, rs in groups.items():
    p = sum(x["status"] == "PASS" for x in rs)
    L += [f"### {g} ({p}/{len(rs)} pass)", "", "| Test | Expected | Actual | Status | Fix applied |", "|---|---|---|---|---|"]
    for x in rs:
        fx = next((v for k, v in fixmap.items() if k in x["test"]), "-")
        L.append(f"| {esc(x['test'])} | {esc(x['expected'])} | {esc(x['actual'])} | {'PASS' if x['status']=='PASS' else '**FAIL**'} | {esc(fx)} |")
    L.append("")
open(os.path.join(ROOT, "TESTING_REPORT.md"), "w", encoding="utf-8").write("\n".join(L))
print("report written:", len(allr), "checks,", npass, "pass")
