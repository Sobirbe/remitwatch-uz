# Portal upgrade — progress (branch `portal-upgrade`; `main` = stable production, auto-deploys to Fly)

Goal: multi-page modular portal (Overview, Remittances, Corridors, Exchange Rates, Forecasts, Reports, Open Data, Methodology). Phases 1–6; stop after each.

## Status
- Phase 1 audit + baseline: **done**. Phase 2 shared layout + routing: **done**. Phase 3 page modules: **done** (below). Phases 4–6: not started.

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

## Known limitations → Phase 4+
1. All JS (explorer 76 KB, fx, router, open data) and the 197 KB dataset are still inline in one HTML; HTML +10.6 KB gz vs baseline. Phase 4: split `data.json`/modules per route, lazy-load, prefetch.
2. Routes re-render from scratch on every visit (cheap, 20–220 ms on throttled mobile) — no DOM/state cache yet; charts are SVG with no timers (the FX `ResizeObserver` is disconnected on leaving the route).
3. All routes still share one HTML (title/canonical set by JS; sitemap lists all routes). Per-route `<head>` at build is not done.
4. Forecasts page is the existing explorer (series incl. projections); a dedicated forecast summary is not built. Reports page = the monthly archive only (PDF list lives in Open data).
5. `track()` scroll-spy is off in routed mode.
6. `test.py` still runs the legacy file mode only. A routed-mode run of its detailed assertions is Phase 5.

## Next action
Phase 4: lazy loading, shared caching/prefetch, suspend inactive work, split the inline blobs; re-benchmark.
