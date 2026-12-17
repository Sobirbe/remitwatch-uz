# RemitWatch UZ development log

Resume-point for any developer or AI assistant. Newest entry first. Status terms: Verified complete / Implemented but awaiting operational verification / Partially complete / Blocked by external dependency / Not started.

## 2026-12-17 — Dataset-level licensing metadata and clarification request
- Every dataset in `catalog.json` now has `rights` (own work CC BY 4.0; per source material: provider, licence, basis, clarification flag) and an attribution line; only World Bank material claims an open licence (test enforced). Rights are also shown on the catalogue page, in the workbook README and, in four languages, in the main-page panel.
- Report-derived CBU statistics are tracked separately. The written request is drafted in `docs/LICENSING_CLARIFICATION.md` and its state lives in `data/licensing_clarification.json` (`drafted_not_sent`); the build rejects `sent` without a date or `answered` without a date and summary. Nothing has been sent to CBU.
- Automatic updates, interactive visualisations and downloadable datasets are unchanged, and recorded as a governance principle.

## 2026-12-17 — Phase 9: institutional documentation (written, awaiting review)
- `docs/OVERVIEW.md`, `METHODOLOGY.md`, `GOVERNANCE_AND_QA.md`, `ARCHITECTURE.md`; README links them. Every figure quoted comes from this log or the repository; no endorsement or DOI is claimed. Sustainability section names single-maintainer dependence as the main risk.

## 2026-12-17 — Phase 8: open data and research infrastructure (implemented, awaiting CI)
- `scripts/open_data.py` runs inside `build.py` and writes `site/open-data/`: `catalog.json` (6 datasets, per-file sha256/rows/columns, version = audit manifest hash, identifier `rw-uz:<slug>@<version12>`), `data-dictionary.json` (every column of every CSV; the build fails on an undocumented column), an Excel workbook mirroring the CSVs plus macro indicators (fixed timestamps so identical data gives an identical file), JSON endpoints for early-warning, macro and forecast, an HTML catalogue page, and `CITATION.cff` / `.zenodo.json`.
- nginx serves `/open-data/` with CORS enabled; panel "Open data and citation" in four languages. Revision history stays at `audit/revisions.json`. Tests: `scripts/test_open_data.py` (checksums, dictionary coverage, no DOI claimed, workbook equals CSV). CI and refresh jobs now install openpyxl.
- No DOI is claimed (`doi: null`). Not endorsed by any institution (stated in catalog and page).
- Licence decided by the maintainer: own work CC BY 4.0; CBU terms as supplied by the maintainer, recorded in `LICENSING.md` and the catalogue. Zenodo deposit and DOI entry still need the maintainer account.
- Not done: methodology document (goes with Phase 9), stand-alone reproducibility guide beyond README.

## 2026-12-17 — Phase 6: macroeconomic indicators (implemented, awaiting CI)
- `scripts/macro_indicators.py` (+ test): World Bank WDI snapshot `data/wb_macro.json` (GDP, population, goods exports, reserves, remittances in/out, CPI; WDI updated 2026-12-16, data to 2025) -> `data/macro_indicators.json`; collapsible "Macroeconomic context" table in four languages; weekly/daily `sync` step added to the data-refresh job (keeps last good snapshot on failure).
- Computed: remittances/GDP (13.0% in 2025), per capita (USD 592), net balance, share of goods exports (91%), share of reserves (33%), real soum value (2018 = 100; 2025 = 213), rolling 12 months (20,186m to Sep 2026, +15.2%).
- Definition rule: ratios use the World Bank balance-of-payments series (2024: 17.2bn), not the CBU transfer series (14.9bn); never combined. Series start in 2018 because the 2017 rate unification breaks USD ratios.
- Omitted with reasons: HHI (no current country detail), exchange-rate sensitivity (two shocks), volatility, household FX supply, resilience composite.
- Limits: goods exports include non-monetary gold; reserves include gold at market value; real value uses the economy-wide CPI.

## 2026-12-17 — Phase 5: scheduled-refresh verification (partially complete)
- Scheduled runs: 12-16 00:27 and 15:26 UTC failed in `releases` (monitor.py, pre-retry code); 12-17 11:00 UTC `releases`, `fx`, `audit` green, but `monthly` red at "Mark incomplete source check" (exit 30).
- Cause of the red `monthly`: the Russian news RSS feed is valid but has had zero items since 2026-12-14; the watcher counted that as a retrieval failure, so every daily run reported `source_unavailable` for 2026-10. Reproduced locally. Fix: `feed_is_valid_empty()` accepts a complete channel with no items; truncated or error bodies still fail. Test added. Local status is now `review_needed` (exit 20, not red): a January press-conference PDF mentions 2026-10 without a figure.
- Bot commits seen 12-17 11:01 (data refresh) and 11:11 (audit): one each, no duplicates.
- Still unverified: first scheduled run after this fix and after the monitor.py retry change; October 2026 inflow is still undetermined (no published figure found).

## 2026-12-17 — Phase 7: early-warning indicators (implemented, awaiting CI/operational verification)
- New `scripts/early_warning.py` -> `data/early_warning.json`, built by `build.py`; collapsible panel `#earlyWarning` (UZ/CY/RU/EN); `scripts/test_early_warning.py` in CI.
- Six indicators: abrupt decline (YoY <= -5% watch / -10% alert), persistent decline (2/3 months of negative 3-month YoY), surprise vs one-month projection (z <= -1.28 / -2, scale from past errors only), RUB and USD 30-day moves (5th/1st percentile of the adverse tail since 2018-02), Russia corridor share change (Q1 vs Q1; 75th percentile of annual changes 2014-21).
- Evidence: 14 of 81 months breach watch, all inside 2020, March 2022 and 2023; none elsewhere. Only two downturn episodes exist, so thresholds are checked against history, not statistically calibrated. FX percentiles are in-sample.
- Not computed (no reliable series): external disruption, labour-market conditions, latest-period HHI. Current status: all normal.
- Limits: corridor threshold mixes annual changes with a Q1 comparison; UI unit labels are English-only.

## 2026-12-17 (annual/country projections review) — Claude

Backtest `scripts/annual_eval.py` (74 annual series, 333 rolling one-step forecasts, no look-ahead):
- Blend of persistence + damped Theil-Sen trend is not measurably better than persistence (log RMSE 0.396 vs 0.398; trend-only 0.404). Kept for trend continuity, disclosed in UI and docstring.
- Own-error 80% bands covered only 69% (n=112); at 2 and 3 steps 59% and 56%. Pooled `BAND_SCALE=1.5` added (one-step scale factor 1.44; unstable across halves 1.6 / 1.05, so treat as approximate).
- National 2026 annual band had a lower bound (13.4 bn) below inflows already received Jan-Sep (15.2 bn) and ignored the monthly model. Now years covered by the monthly model take its totals (2026: 20.6 bn, 80% 20.0-21.4; 2027: 21.8, 18.4-25.8), marked `basis: monthly_model`; `totals` gained lo50/hi50.
- Horizon cut 10 -> 3 years (only 1-3 steps testable; 2030 bands were 6-107 bn). Horizon picker now 2/3 years (default 3).
- National series 2014-2025 checked: 2019-2021 values agree between historic_in and monthly sums, so no definition break. Pre-2019 vs later comparability otherwise unverified.
- Not done: country half-year projections not separately backtested; no early-warning indicators.

## 2026-12-17 (forecast redesign) — monthly projection simplified to two models (Claude)

Causal rolling-origin evaluation (`scripts/forecast_eval.py`, 24 origins from 2024-09, expanding window, nothing fitted on future errors) found:
- The previous "combined" accuracy was optimistic: inverse-MSE weights and bands used the same errors being scored. Causal version: RMSE 9.9/12.8/14.4/15.4% at 1/3/6/12 months vs the 9.5/10.3/11.0/15.0% displayed; equal weights beat inverse-MSE weights at every horizon.
- No single model suffices: benchmark is biased low (-4.5 to -8.1%) and its 80% band covers only 40-62% at 3-6 months; state-space/level models are biased high (+1 to +16%).
- The BVAR (RUB/USD cross rate) added nothing: every combination containing it was worse than the same set without it. MIDAS only nowcasts 1-3 months and cannot be backtested at longer horizons.
- Chosen: equal-weight log average of benchmark + damped-trend state-space. RMSE 9.3/11.0/10.9/14.0%, MAE 115/140/139/181 USD m, bias -1.7/-0.1/+1.8/+4.2%, causal 80% coverage 0.85-0.90 (n=10-20 tests).
- Caveat: choosing the pair from 15 subsets on 24 overlapping origins is itself data-dependent; benchmark+sa_naive and benchmark+statespace are indistinguishable (sum MAE 573 vs 575). Re-run `forecast_eval.py` as the sample grows.
- Code: `scripts/forecast.py` rewritten (BVAR/MIDAS removed, `run(months,start)`); `data/forecast.json` now has `evaluation` (RMSE, MAE, MASE, bias, coverage by horizon) and `design`; UI table, notes in 4 languages, README updated; `scripts/test_forecast.py` (look-ahead, design, band ordering) added to CI. 2027 total moves 22.0 -> 21.8 bn USD (80%: 18.4-25.8).
- Not changed: annual country forecasts (`country_forecast.py`), not evaluated here. No early-warning thresholds yet.

## 2026-12-17 (Phase 4 exports) — Report and export integrity (Claude)

Verified in a real browser against `site/data.json`: custom reports for FY2024, FY2025, Jan-Sep 2026, Q2 2025, one historical and the latest month show the selected range and exact sums; filtered CSV/JSON exports match the data, label projections (`status=model_projection` vs `published`) and parse without misaligned rows.
- Added: UTC generation time in every report footer; `dataset_version` and `generated_utc` columns in every CSV/JSON export; `-with-projection` suffix in export filenames when projections are included (filename range alone hid the 2027 months).
- Russia corridor note: the repo has no Russia H1 2023, H1 2024 or H1 2026 figure. Checked the CBU H1 2026 review (source K, p.3): its country chart covers Western and Asian countries only and does not list Russia, so this is a *source coverage* gap (not published in that bulletin), not an extraction error. Russia annual 2023/2024 exist. UI should not imply a missing H1 value is zero.
- Sandbox test caveats: PDF-text assertion fails (font mapping) and some hover/timing tests flake locally; CI is the reference run.

## 2026-12-17 (monitor) — releases job hardening (Claude)

Reproduced `python monitor.py` with network open: all 25 document/API sources `retrieved`, no revisions; only CBUSS unavailable (already exempt). The CI failures of 2026-12-16 were therefore not a persistent fault. Likely causes: timeouts on slow CBU/World Bank hosts (WB timed out on first request during verification) or a source-document revision, both of which previously exited 1. Exact CI cause remains unconfirmed (logs need authentication).
- `monitor.py`: 4 attempts with exponential backoff (2/4/8 s); `review PDF revision` now emits a warning and is staged in `review/` instead of failing the job; retrieval errors still fail it.
- Verification pending: the next scheduled `RemitWatch data refresh` run must show `releases` green.

## 2026-12-17 (WB check) — World Bank series verified (Claude)

Queried WDI live (BX/BM.TRF.PWKR.CD.DT, Uzbekistan). Received (source updated 2026-11-11) and paid (source updated 2026-12-16) both match `received.json`/`paid.json` exactly: 0 differing years. Non-null 2005-2025 (21 years each).
- 1995-2004 (and earlier): the API returns null for all years before 2005 -> *never published by the source* (class 3), not a retrieval failure.
- 2026: null -> *not yet officially published* (class 2); annual data normally appear the following year.
- The paid series was re-stamped 2026-12-16 with unchanged values; no revision. The WB API is slow (first request timed out, retry succeeded), so `monitor.py` needs a generous timeout/retry for these hosts.

## 2026-12-17 (later) — Phase 3: FX archive verification and lira repair (Claude)

PR #1 (inventory) merged by owner as 91d76ce. CBU API became reachable; `api.worldbank.org` still timed out; `gh` token still invalid.

### Verified against the live CBU dated API
- Archive start dates are the earliest official dates: AED/CNY/EUR 2003-01-07 (absent on 2002-06-03), KZT 2017-09-05 (absent 2017-09-04), SAR 2018-05-29 (absent 2018-05-28). No earlier data exist for these codes, so those are *never published* gaps, not retrieval failures.
- CBU quoted the Turkish lira as code `TRL` from 2003-01-07 until 2009-02-09, then `TRY`. The repository started TRY at 2009-02-10, omitting 2,226 days.

### Implemented
- Prepended 2003-01-07..2009-02-09 to `data/fx_history/TRY.csv` from official per-day `/TRL/{date}/` responses (2,226 rows, 0 request errors). Raw `nominal` and `quoted_rate` kept as published. Before 2005-01-01 CBU quoted per 1000 old lira; `adjusted_rate` is per new lira (x 1,000,000, redenomination 2005-01-01). Continuity check across the break: 780 -> 787 UZS per lira.
- `scripts/fx_history_sync.py`: `scale()` and validator accept the redenomination; regression test `test_lira_redenomination_continuity`.
- Rebuilt `site/` (TRY exports now start 2003-01-07), inventory regenerated.

### Limitations
- CBU published TRL fixings irregularly in 2003-2008 (306 distinct effective dates, median 7 days apart, maximum 77 days). Calendar days carry the last fixing with `effective_date` preserved; readers should not treat these as daily quotes. Pre-2005 quotes have only two decimals per 1000 old lira (about +/-0.8% resolution in UZS per new lira).
- Not yet done for TRY pre-2003: no official data exist in this archive.
- `scripts/cbu_watch.py` on 2026-12-17: no 2026-10 figure found, but retrieval was incomplete, so the October 2026 inflow remains *undetermined*, not confirmed unpublished.

### Still open
Country outflows beyond FY2024; Q1 2026 corridor shares; World Bank refresh (host unreachable); `monitor.py` failure cause (needs Actions log); RUB nominal review; Phase 4 report-period tests.

## 2026-12-17 — Takeover audit and Phase 3 start (Claude)

Checkpoint tag: `checkpoint-pre-takeover` = 46ef6b9 (production at takeover; live `data.json` reported the same commit).

### Verified
- Production (remitwatch-uz.fly.dev) HTTP 200, serves commit 46ef6b9 = `main` HEAD.
- Offline test suites pass locally: update_data check, cbu_watch, cbu_quarterly, fx_history_sync, coverage, audit, ticker, cbu_outflow_countries, country_forecast, rub_sync.
- Phase 1 and 2 code exists and is exercised by tests (audit register, manifest/snapshot, revision ledger, stale alerts, FX interior gap repair). Not independently verified: the "1,091 records" baseline figure and live source retrieval.
- FX archives (data/fx_history, rub_uzs_daily): 0 calendar gaps in all 11 files, 0 duplicates; non-fixing days are carried forward with `effective_date` preserved. The earlier "64 missing USD days" finding is resolved in the data.
- CBU monthly inflows: 93 of 93 months, 2019-01..2026-09, contiguous.

### Findings
1. Scheduled `RemitWatch data refresh` runs on record (2026-12-16 00:27 and 15:26 UTC) concluded **failure**: job `releases` (`python monitor.py`) failed; `fx`, `monthly`, `publish/verify` succeeded. `monitor.py` exits 1 for any source not `retrieved`, which includes a legitimate `review PDF revision` signal. Cause not yet confirmed because Actions logs need authentication. Scheduled automation is therefore only partly verified.
2. `Reviewed data pipeline` (remit-etl.yml) is skipped on schedule (REMIT_ETL_ENABLED unset): intentionally disabled.
3. Committed `site/` had drifted from the build output (CI builds before deploy, so production is unaffected); rebuilt output committed in this entry.
4. `test.py` assertion at line 452 (audit version inside generated PDF) fails in the takeover sandbox on unmodified HEAD too; CI passes it. Treated as environment-specific, to be confirmed in CI.
5. Open data gaps flagged by the new inventory (`audit/inventory.json|csv`): CBU monthly inflows latest 2026-09 (78 days old vs 60-day threshold); country outflows latest FY2024; Q1 corridor shares latest 2026-Q1. Whether each is "not yet published" or "not yet retrieved" cannot be decided offline.

### Implemented
- `scripts/inventory.py`: per-indicator inventory (definition, unit, frequency, geography, first/latest observation, counts, missing count, gap class from the six required categories, source, transformation, update mechanism, quality status). Never labels a gap as a retrieval failure without evidence. Published with each build as `audit/inventory.json` and `audit/inventory.csv`. Test: `scripts/test_audit.py`.

### Blocked by external dependency
- Direct pushes to `main` (and tag creation) are rejected with HTTP 403 from the takeover sandbox; pushes to other branches work. Work is on branch `claude/phase3-inventory` (58ae969+) and needs a pull request merge by the owner. Branch `review-fixes` is already contained in `main`.
- The takeover sandbox cannot reach `cbu.uz` or `api.worldbank.org` (proxy 403), and `gh` has no valid token. Official retrieval, pre-2019 monthly recovery, October 2026 data, FX pre-2003 verification for AED/CNY/EUR, KZT (from 2017-09), SAR (2018-05), TRY (2009-02) start dates, and Actions log inspection need those hosts/token allowed.

### Next
Phase 3: classify the three flagged gaps against live CBU pages; verify FX archive start dates per currency; confirm RUB nominal handling; fix `monitor.py` exit semantics once the failing source is identified. Then Phase 4.
