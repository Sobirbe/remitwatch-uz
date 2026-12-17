# Portal upgrade — progress (branch `portal-upgrade`; `main` = stable production, auto-deploys to Fly)

Goal: multi-page modular portal (Overview, Remittances, Corridors, Exchange Rates, Forecasts, Reports, Open Data, Methodology). Phases 1–6; stop after each.

## Status
- Phase 1 audit + baseline: **done**. Phase 2 shared layout + routing: **done**. Phase 3 page modules: **done**. Phase 4 lazy loading/caching: **done**. Phase 5 regression + integrity: **done** (below). Phase 6: not started.

## Architecture (verified, HEAD 4351623)
- Static site. `build.py` (168 lines) string-replaces `__TOKEN__`s in `template.html` (1608 lines, ~188 KB, 82 KB CSS) and writes ONE `site/index.html` (614 KB decoded, 179 KB gzip). Injected inline: `data.json` (197 KB), flows CSV (18 KB), world.svg (80 KB), regions svg (11 KB), explorer.js (76 KB), analysis.js (21 KB), overview.js, motion.js, lab.js, ticker.
- Runtime: one inline script, global state (`d`, `m`, selected month `i`, `lang`). `draw()` rebuilds `#app` via `innerHTML` on every change (month, language). Header/`#tabs` are hash anchors (`#analysis,#trend,#countries,#archive,#history`) + scroll-spy; sections: overview, hero, analysis, trend, countries, channels, warnings, history, sources.
- Separate static pages already exist: `exchange-rates/index.html` (fx-history.html), `audit/index.html` (audit.html). Macro ticker is inline in `index.html` only.
- State in URL already: `lang, cmp, series, from, to, metric, sort, order, projection, horizon, country(ies), report, format` (explorer.js ~L514, template ~L891/1389). `lang` also in localStorage `rw.lang`. Report dialog is built from the whole-page DOM/state (template ~L1377–1407).
- Charts are SVG (11 on page, 0 canvas, no chart library, no runtime deps). Animations: CSS only (`region-beat` keyframes, template L326), `prefers-reduced-motion` honoured, rAF used only for scroll-spy/resize.
- Serving: nginx (`nginx.conf`), `no-cache` for html/json/csv, 7-day cache for fonts/svg/png. Deploy: GH Actions `site.yml` (checks → build → `test.py` → `flyctl deploy` on main). Data refresh via `update-data.yml`/`remit-etl.yml`. Backend (`backend/`, FastAPI/Timescale) separate, untouched.
- Build is time-dependent (`data/forecast.json` `made`, audit `code_commit`/version) → rebuilding changes tracked files. Always `git checkout`/clean `site/ data/` after local builds unless intentionally updating.
- No CLAUDE.md/AGENTS.md in repo. Existing `DEVELOPMENT_LOG.md` is the data-pipeline log; this file tracks the portal upgrade only.

## Baseline (lab, live https://remitwatch-uz.fly.dev/, 2026-12-17, Chrome headless, median of 3; `bench/baseline.py`, raw JSON in `bench/results/`)
| | Desktop 1366×768 | Mobile 390×844, 4× CPU, 150 ms/1.6 Mbps |
|---|---|---|
| TTFB | 189 ms | 224 ms |
| FCP | 424 ms | 544 ms |
| **LCP** | **424 ms** (408–628) | **2044 ms** (2040–2124) — element `p.lede` |
| **CLS** | **0.005** (max 0.028) | **0.047** |
| TBT-like (long tasks) | 108 ms | 378 ms |
| Load | 794 ms | 2243 ms |
| Warm reload load | 204 ms | 674 ms |
| HTML transfer / decoded | 179 KB / 615 KB | same |
| Other resources | 5 req, 101 KB (fonts, icons) | same |
| DOM nodes / page height | 2142 / 5674 px | 2142 / 8491 px |
| In-page tab nav (click→target) | 1–413 ms (analysis 322, trend 413, countries 282, history 190) | 4–723 ms |

Targets: LCP ≤ 2.5 s (mobile headroom only ~0.45 s — **the constraint**), CLS ≤ 0.1, cached nav ≤ 300 ms (current trend/analysis jumps already exceed this on mobile).
Caveats: lab numbers, one location, shared sandbox CPU; not field/CrUX data. Compare future runs with the same script/profile only.

## Regression baseline (this sandbox)
- Python unit suites (cbu_watch, cbu_quarterly, fx_history_sync, coverage, audit, ticker, cbu_outflow_countries, country_forecast) + `update_data.py check`: **all pass**. `build.py`: OK, 4.2 s.
- `test.py` (Playwright, 741 lines): **fails here at L452** (PDF text must contain audit version) after a clean rebuild; against the committed `site/` it fails earlier (L128/L205, flaky). Cause not isolated; likely environmental — only system Chrome available (Playwright's bundled Chromium download is blocked) and pypdf 6.17. CI (which uses Playwright Chromium) is green on main (run 50037834344). Treat full `test.py` as **unverified locally**; verify in CI on the branch (Phase 5).
- Committed `site/audit/manifest.json` version (2d815b69cd45) ≠ `site/data.json` audit version (12c2fcd6b122): committed `site/` is a build artifact that CI regenerates; not a Phase 1 fix.

## Phase 2 — shell + router (summary)
`routes.json` is the single source (8 routes, `sections` = `#app` children rendered per route, legacy `anchors`). `router.js`: History API, link interception, back/forward + scroll restore, focus/`role=status` announcement, per-route title/canonical, legacy `#hash` → owning route, `lang` + `period` (`?period=YYYY-MM`) carried everywhere, per-route filter query remembered (sessionStorage) and restored via the nav, `<base>` written in `<head>` so relative URLs work on nested routes, shared `getJSON()` (in-flight de-dupe + session cache). `file:` URLs keep the legacy all-sections mode for `test.py`. nginx serves the shell for the 7 shell routes; `/exchange-rates/index.html` → 301 `/exchange-rates/`. `scripts/serve.py` mirrors nginx (+gzip).

## Phase 3 — page modules (done)
- `draw()` now renders **only the current route** (`frag`/`view` maps in `template.html`); wiring is guarded per section. `panels()` returns `{alerts,reports,countries,channels}`. Overview = hero + inflow alerts; Remittances = analysis, trend, channels; Corridors = countries; Forecasts = interactive statistics/projections explorer; Reports = monthly brief archive; Open data; Methodology; Exchange rates.
- Shared **period bar** (`.periodBar`, same `#period/#prev/#nextMonth` controls as the hero) on Remittances, Corridors, Reports; the month lives in `?period=` and is carried across pages.
- **Exchange rates** is a shell route: `fx.js` (ported from the retired standalone page; ids prefixed `fx-`), archive fetched lazily from `exchange-rates/archive.json` (1.2 MB, was inlined in a separate 1.27 MB page). Currency, frequency and date range persist in the URL (`cur`, `fxint`, `fxfrom`, `fxto`). The FX teaser strip on the old single page was removed (replaced by the route).
- **Open data** (`opendata.js` + `scripts/open_data.py`): `open-data.json` lists 159 public files (core, countries, FX, audit, reports) with size and SHA-256, computed from the files; the page fetches it lazily. **Methodology** = data guide + sources (`#sources` anchor kept) in its own page.
- Tests: `scripts/test_router.py` (extended: per-route rendering/ownership, no reload, back/forward, deep links, legacy hashes, lang/period/filter persistence, FX lazy load + persistence, open-data links, brief names the selected month from both the Remittances button and the Reports archive, legacy file mode), `scripts/test_fx_page.py` (FX tests moved out of `test.py`, all pass), `scripts/test_open_data.py`. CI: `site.yml` now checks out `${{ github.ref }}` (it used to force `main`, so branch runs tested main) and runs the new tests; `open_data.py` is re-run after `test.py` because `test.py` rewrites `site/reports/*.pdf`.
- Local `test.py`: reaches the same PDF-text assertion as the Phase 1 baseline (now L443; everything before passes). On `main` CI (Playwright Chromium) `test.py` passes completely — so that failure is environmental here.

### Benchmark (same local gzip server; median of 3; lab only; raw: `bench/results/phase3-local-*.json`)
| | base desktop | P3 desktop | base mobile (4× CPU, slow 4G) | P3 mobile |
|---|---|---|---|---|
| LCP | 272 ms | **168 ms** | 1904 ms | **1816 ms** |
| CLS | 0.001 | 0.001 | 0.047 | 0.047 |
| TBT-like | 128 | **53** | 442 | **253** |
| HTML gzip | 160.6 KB | 171.2 KB (+10.6) | same | same |
| DOM nodes (Overview) | 2142 | **407** | 2142 | 407 |
| Route click→painted | hash jump 180–410 | 21–53 ms | 380–710 | 26–223 ms |
Page length (screens, desktop / mobile): was 7.4 / 10.1 for one page; now max 2.9 / 4.2 (Remittances), most routes 1–2.

## Phase 4 — lazy loading, caching, prefetch, suspend (done)
- **Split out of the HTML** into content-hashed files `site/js/<name>.<hash>.js` (built by `build.py`, map injected as `RW_MODS`): `explorer` (forecasts page, 62 KB; shared helpers stay inline as `explorer-core.js` because the monthly brief uses them), `fx`, `opendata`, `world` (map SVG, only Corridors). Routes declare them in `routes.json` (`needs`). `nginx.conf`: `/js/` immutable 1-year cache; gzip on.
- **Router**: `enter()` keeps the current page, moves the navigation, loads the missing modules once (in-flight de-dupe), then renders; a navigation away before arrival never renders the old route; failures show a retry message (URL/nav state kept). Deep links wait for the modules before the first render. `file:` mode (test.py) pre-loads all modules synchronously.
- **Prefetch**: hover/focus/touch on any internal link warms that route (module via `<link rel=prefetch>` — fetched, not executed, because the explorer reads the URL when it runs — and FX archive / open-data manifest via `getJSON`, so the later request is a cache hit). After `load`, idle time prefetches all module files (skipped on save-data/2G). Data files are never prefetched speculatively.
- **Suspend**: ticker tape and header dots pause when the tab is hidden or the element is off-screen (`.rw-paused`, `[data-off]`); the FX ResizeObserver is disposed on leaving its route (Phase 3). Charts are static SVG (no timers/rAF loops).
- **Not done, deliberately**: caching rendered DOM per route. Re-render costs 24–176 ms on throttled mobile / 21–72 ms desktop, within the ≤300 ms target, and a DOM cache would risk stale state and duplicate listeners for no measurable gain.
- Tests: `scripts/test_lazy.py` (no module on Overview; prefetch hints only; one script per module; zero module requests on revisit; revisit ≤300 ms; map renders; FX archive requested once after hover; deep links; failed module → retry; stale navigation; animations pause when hidden; resize error-free). Router, FX, open-data and 8 unit suites pass locally. Local `test.py` stops at the same PDF assertion as baseline (environmental; legacy mode itself works up to it).

### Benchmark (same local gzip server, `?lang=EN`, median of 3; lab only; raw `bench/results/phase4-local-*.json`)
| | base desktop | P3 | **P4** | base mobile | P3 | **P4** |
|---|---|---|---|---|---|---|
| LCP ms | 272 | 168 | **168** | 1904 | 1816 | **1436** |
| FCP ms | – | 168 | 168 | – | 332 | 320 |
| CLS | 0.001 | 0.001 | 0.001 | 0.047 | 0.047 | 0.047 |
| TBT-like ms | 128 | 53 | **47** | 442 | 253 | **196** |
| HTML gzip KB | 160.6 | 171.2 | **116.4** | same | | |
| load ms | – | 165 | 156 | – | 2017 | 1622 |
Cold first-visit navigation (module fetch included), mobile 4× CPU: 30–176 ms; desktop 28–72 ms. Total bytes after the idle prefetch are about equal to Phase 3 (the 159 KB of module files arrive after load, at idle priority); the critical-path HTML is 32 % smaller than Phase 3 and 27 % smaller than baseline.

## Phase 5 — routed-mode regression and data integrity (done)
`scripts/test_regression_routed.py` (CI: after test_lazy) re-runs `test.py`'s browser flows against the portal routes (reusing its `verify_waterfall`/`choose_series` helpers) and adds integrity checks:
- **Data integrity**: inline `d` in the page == `site/data.json`; all 159 files in `open-data.json` re-downloaded over HTTP, size + SHA-256 equal the manifest (version == `data.json` audit version).
- **Reports follow the selected period**: all 93 months open on `/reports/?report=YYYY-MM`; monthly-inflow KPI equals `data.json` (rounded), year-on-year KPI within 0.06 pp of the value recomputed from `data.json`, month label correct, no NaN/undefined, PDF link only on the newest release and the file exists.
- Latest month × 4 languages × formats (executive 2 / analytical 5 / forecast 4 sheets): routed print-to-PDF page counts match, shipped PDFs (written by `test.py`) have the same counts, analytical waterfall reconciles with `data.json`.
- Custom-report deep links (`/forecasts/?…&report=custom`), historical reports with shock notes, shareable explorer link round trip at 360 and 1280 px (lands on `/forecasts/`), invalid-parameter fallbacks, projections (5/10-year horizon, bounds, export JSON/CSV).
- Every route × 4 languages × 360/1280 px: exactly one `h1`, no horizontal overflow, no NaN/undefined/`[object`, no console or HTTP errors.
- **Defect found and fixed**: Remittances, Corridors, Forecasts and Reports had no `h1` (a11y/SEO). A route title `h1` now sits in each (inside the period bar or the forecasts section; routed mode only, legacy file mode unchanged).
- Local-only caveat: system Chrome embeds fonts without a text map, so PDF text is not extractable here (`pdf_text_unreadable: 12`; the same reason `test.py` stops at its PDF-text assertion locally). The audit-version-in-PDF assertion is enforced only when text is readable, i.e. in CI.
- Not covered: `test.py`'s legacy-mode DOM assertions are unchanged (same code paths as routed, but not duplicated); no field/RUM data; no visual-regression screenshots.

## Phase 6 — deployment and rollback (deployed 2026-12-17/18)
- **Result**: deployed via PR #7 (merge a5407d4); the production smoke test found `/open-data/` served the static release page, fixed by an exact-match nginx rule (PR #18, 7d28399); `scripts/smoke.py` now passes on https://remitwatch-uz.fly.dev. Follow-ups merged: PR #20 (Overview open-data block removed, early-warning explainer, months row), PR #21 (Corridors map left, list and table fit map height).
- **State before deploy (historical)**: production (`main`, Fly app `remitwatch-uz`) still serves the single-page site: `/remittances/` and `/open-data.json` return 404. Fingerprint before deploy: `bench/results/prod-before-phase6.txt` (HTML sha256 `ecd6ed3f394d8525`, 612,160 bytes, audit version `69aa6740175d`, 93 months).
- **main moved**: 152 commits landed on `main` while this branch was built (new forecast model, early-warning panel, report timestamps, AGENTS.md). `origin/main` is merged into `portal-upgrade`; the only conflict was `template.html` (early-warning block placed in the Overview alerts fragment, route `#earlyWarning` added to Overview and the anchors). Regression tests adjusted to main's new behaviour (3-year default horizon, export `dataset_version`/`generated_utc`, UTC generation time in reports).
- **Deploy path**: push/merge to `main` → GitHub Actions builds, runs all tests, `flyctl deploy` (only if `vars.FLY_ENABLED == 'true'`). New last step runs `scripts/smoke.py` against the live URL (routes serve the shell, 4 hashed modules cacheable, `/exchange-rates/index.html` 301, open-data manifest hashes of all files, FX archive, sitemap, newest report PDF). A failing smoke test fails the run; it does not roll back by itself.
- **Rollback (any of)**: (1) revert the merge on `main` (`git revert -m 1 <merge sha>`, push) — CI redeploys the previous site, typically ~3 min; (2) `flyctl releases -a remitwatch-uz` then `flyctl deploy -a remitwatch-uz --image <previous image>` (needs flyctl and the Fly token; not available in this sandbox); (3) set the repo variable `FLY_ENABLED` to `false` to stop further deploys while investigating. Old URLs (`/#hash`, `/?report=…`, `/exchange-rates/`) keep working in the new site; no data files change format.
- **Not verified**: Fly release history and secrets are not visible from here, so rollback option 2 is untested; the nginx `gzip on` has not run behind Fly's edge; `?lang=` links keep working but there is no per-route `<head>`.

## Known limitations → Phase 5+
1. `data.json` (197 KB) is still inline: every route needs the series, so splitting would add a request to the critical path. Revisit only with evidence.
2. All routes share one HTML (title/canonical set by JS; sitemap lists all routes). Per-route `<head>` at build is not done.
3. Forecasts page = existing explorer; a dedicated forecast summary is not built. Reports = monthly archive only.
4. `test.py` still runs the legacy file mode only (kept as is; routed regression lives in `test_regression_routed.py`).
5. Lab numbers only (no field data); production compression is applied by the platform edge as well as nginx (unverified for the new `gzip on`).

## Next action
Portal is live. Open: per-route `<head>`, field (real-user) performance data, verify Fly rollback option 2. Merging to `main` still needs explicit approval each time.
