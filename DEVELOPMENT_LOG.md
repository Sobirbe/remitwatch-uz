# RemitWatch UZ development log

Resume-point for any developer or AI assistant. Newest entry first. Status terms: Verified complete / Implemented but awaiting operational verification / Partially complete / Blocked by external dependency / Not started.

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
