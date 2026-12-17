# Portal upgrade — progress (branch `portal-upgrade`; `main` = stable production, auto-deploys to Fly)

Goal: multi-page modular portal (Overview, Remittances, Corridors, Exchange Rates, Forecasts, Reports, Open Data, Methodology). Phases 1–6; stop after each.

## Status
- Phase 1 audit + baseline: **done** (this file, `bench/`). Phases 2–6: not started.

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

## Constraints for Phase 2 (decisions to confirm)
1. Keep build.py string-injection pipeline; no framework. Emit one static HTML shell per route (`/`, `/remittances/`, …) so permanent URLs work without nginx rewrites and without JS; shared header/nav/ticker/lang in every shell.
2. Router: History API, intercept same-origin links, keep `?lang` + filter params across routes; map legacy hashes (`#trend`, `#countries`, `#archive`, `#history`) to new routes.
3. Split `data.json`/inline blobs: small core (months, ticker) inline; page datasets fetched lazily with shared cache + in-flight dedupe; prefetch on hover/idle.
4. Break the monolith's global state into a shared module; `draw()` per page rather than whole `#app`.
5. Reports must read the selected period from shared state (current dialog does; keep tests).
6. Rollback: work on `portal-upgrade`; main untouched; deploy via Fly release rollback (`flyctl releases`/`deploy --image <previous>`).

## Next action
Phase 2: shared layout + routing skeleton behind the existing page (no content migration yet). Needs go-ahead and answers to the open points below.
