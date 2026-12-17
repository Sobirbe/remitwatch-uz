# Portal upgrade — progress (branch `portal-upgrade`; `main` = stable production, auto-deploys to Fly)

Goal: multi-page modular portal (Overview, Remittances, Corridors, Exchange Rates, Forecasts, Reports, Open Data, Methodology). Phases 1–6; stop after each.

## Status
- Phase 1 audit + baseline: **done**. Phase 2 shared layout + routing: **done** (below). Phases 3–6: not started.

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

## Phase 2 — what exists now
- `routes.json` = single source (8 routes, `sections` per route, legacy `anchors`). `build.py` injects it plus `router.js` (`__ROUTER__`), adds routes to `sitemap.xml`; `nginx.conf` serves the shell for the 6 shell routes (`/remittances/ /corridors/ /forecasts/ /reports/ /open-data/ /methodology/`); `/` and `/exchange-rates/` unchanged.
- One document, persistent header/ticker/lang/nav. `router.js`: History API, link interception, back/forward with scroll restore, `aria-current`, focus + `role=status` announcement, per-route title/canonical, legacy `#hash` → owning route, `lang` + `period` (new `?period=YYYY-MM`) carried on every link and URL, per-route filter query remembered in sessionStorage and restored when returning via the nav. `<base>` is written in `<head>` (routed mode only) so relative asset/download URLs work on nested routes.
- **Bridge, not final:** sections of the old page are shown/hidden per route (`#app>[hidden]`). Overview = hero/lead/context; Remittances = analysis, trend, channels; Corridors = countries; Forecasts = `#history` (explorer + FX archive block); Reports = `#warnings` (brief archive); Open data and Methodology both = `#sources` (Methodology opens `#dataGuide`).
- `file:` URLs keep the legacy single-page mode (all sections, hash tabs) so `test.py` is unchanged.
- Tests: `scripts/test_router.py` (new, in CI after `test.py`): nginx/routes drift, every `#app` child owned, no document reload across all routes, back/forward, deep links, legacy hashes, lang/period/filter persistence, legacy file mode, no console/HTTP errors — **passes**. `scripts/serve.py` = local server mirroring nginx (+gzip).

### Phase 2 benchmark (same local gzip server, baseline commit 4351623 vs branch; median of 3; lab only)
| | base desktop | new desktop | base mobile | new mobile |
|---|---|---|---|---|
| LCP | 272 ms | 232 ms | 1904 ms | 1920 ms (noise-level) |
| CLS | 0.001 | 0.001 | 0.047 | 0.047 |
| TBT-like | 128 | 93 | 442 | 424 |
| HTML gzip | 160.6 KB | 163.7 KB (+3.1 KB) | same | same |
| Nav click→painted | hash jump 180–410 ms | route 23–33 ms | 380–710 ms | route 32–59 ms |
Raw JSON: `bench/results/phase2-local-*.json`. Absolute numbers differ from the live runs above (local server, no TLS/latency); compare only like with like. Initial load not slower; nav well under 300 ms (already-loaded code/data; nothing lazy yet).

## Known limitations → Phase 3+
1. `/exchange-rates/` is still the standalone page (full document load, own header). Its FX archive block also appears under Forecasts (bridge). Phase 3: migrate into the shell.
2. Month selector exists only in the Overview hero; other routes inherit the chosen period but cannot change it. Phase 3: shared period/filter bar.
3. All routes serve the same HTML; title/canonical are set by JS (crawlers without JS see the Overview head). Phase 3/4: per-route head at build time.
4. Methodology/Open data duplicate `#sources`; real content split in Phase 3.
5. `track()` scroll-spy is off in routed mode; reading progress bar and back-to-top remain.
6. No lazy loading/caching/prefetch yet (Phase 4). Hidden sections are `display:none` (no layout/animation cost) but their DOM is still built.
7. `test.py` still exercises legacy file mode only; adapt to routes in Phase 5. Locally it fails at the same L452 PDF assertion as the Phase 1 baseline (everything before it passes) — unverified beyond that here; CI will run it plus `test_router.py` on the branch.

## Next action
Phase 3: migrate sections into real page modules (own markup/state per route, shared period bar, FX page into shell), keep `routes.json` as the contract.
