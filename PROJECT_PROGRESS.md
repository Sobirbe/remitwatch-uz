# Project progress (current state only; full history in DEVELOPMENT_LOG.md)

Updated 2026-12-17.

| Phase | Status |
|---|---|
| 1 Data integrity / automation | Implemented; tests pass; scheduled `releases` fix (monitor.py retries) awaiting operational verification |
| 2 Auditability | Implemented and exercised by tests; baseline record count not independently re-verified |
| 3 Coverage | Partially complete: inventory + lira 2003-2009 + WB verified done; country outflows (end FY2024), Q1 corridor shares (end 2026-Q1) and Oct-2026 inflow undetermined, need new CBU bulletins |
| 4 Reporting integrity | In progress: period propagation verified for FY2024, FY2025, 2026 YTD, quarter, month; generation timestamp added to report footer |
| 7 Forecast (monthly) | Redesigned to equal-weight benchmark + state-space with causal evaluation; awaiting CI; annual/country forecasts reviewed (branch annual-forecast-review); early-warning indicators implemented (Phase 7), awaiting CI and first scheduled refresh |
| 5 Autonomous maintenance | Partially complete: empty-RSS false failure fixed (merged); first scheduled run after fixes pending (18 Dec 04:17 UTC) |
| 6 Macro indicators | Implemented (claude/phase6-macro); awaiting CI. Six ratios + rolling 12m; five indicators omitted with reasons |
| 8 Open data | Merged; licence set (CC BY 4.0, terms in LICENSING.md); dataset-level rights metadata added (claude/dataset-licensing); Zenodo/DOI pending the maintainer |
| 9 Institutional readiness | Documentation written (claude/phase9-institutional); awaiting maintainer review |
| Portal upgrade | Deployed to production (PR #7 merge a5407d4; nginx `/open-data/` hotfix PR #18; Overview open-data block removed, early-warning explainer, Corridors layout PRs #20, #21); post-deploy smoke test passes; details in PORTAL_UPGRADE_PROGRESS.md |

Known environment note: in the sandbox `test.py` fails at the PDF version-text assertion because local PDF fonts lack text mapping; CI passes it.

## Historical comparisons
Matched national inflow windows and hypothetical decline calculator on /forecasts/. Monthly and cumulative growth shown separately. Source release checks remain separate from observation dates. Pending full deployment verification.

## Corridor comparisons
Matched previous-year changes for annual, first-half and Q1 publications. Inflow shares use complete national monthly windows only. Run python test_corridors.py after build.py.

## Purchasing power
FX calculator uses reviewed month-end rates, matched annual CPI or an optional scenario. Run node test_power.js and scripts/test_router.py. No transfer costs included.

## Annual exposure scenarios
Home → Macroeconomic context. WDI-only historical years and fixed-denominator 0–50% decline. Test with node test_exposure.js.

## Historical inflow declines
History & forecasts → Inflow declines and recovery. YoY monthly runs with explicit gaps, no causal attribution. Test with node test_episodes.js. CPI snapshot now precedes data.json serialization.

## Regional income
Home → Macroeconomic context. Stat.uz section VI, FY2025 and Q1 2026, 14 territories each. Preliminary income shares only. Run node test_regions.js.

## Regional history
FY 2024 added from Stat.uz regional transfer table. FY 2025 shows percentage-point changes. Q1 2026 kept separate. CSV contains 42 regional records. 2023 needs visual confirmation of column pairing.

## Retrospective performance
History & forecasts. Combined MAE vs seasonal naive on matched origins, interval coverage and next-month YoY decline counts for two signals. Current vintage, no threshold tuning. Run node test_validation.js after build.

## Regional income scenarios
Home → Macroeconomic context → regional shares. Same 0–50% decline across regions, other income fixed. Separate scenario CSV. Run node test_regions.js.

## Regional scenario map
Reuses the header geography with a fixed loss scale, region selector, keyboard controls and FY comparison. Run node test_regions.js.

## Regional brief
Latest Reports → Regional analysis. 10% illustrative shock, regional map and annual comparisons, forecast and warning validation. Print to PDF. Run node test_regional_report.js.

## Interactive regional comparison
Regional scenario → Compare regions. Shared shock, national benchmark, FY 2024/2025 and separate Q1 2026 table. Selection CSV includes sources. Run node test_regions.js.

## Regions
/regions/ replaces the regional panel on Home. All 14 income shares, one verified channel-specific bank payout (Samarkand H1 2022, UzA). No all-channel totals inferred. Run node test_regions.js and python scripts/test_router.py.

## Historical receipts
Regions → data/regional_receipts.json → regional-receipts.csv and data.sqlite (regional_receipts). Namangan migrant transfers FY 2024–25 and Samarkand bank payouts H1 2021–22. 2021 calculated. RU is included in ALL, which covers origins within the specified measure only. Namangan published change differs by USD 0.1m from displayed levels. Other regions lack verified amounts. Run python test_regional_receipts.py and node test_regions.js.

## Regional source labels
Regions and exports distinguish source_class from reported/derived status. Four statement records, one calculation, no verified statistical release for amounts. Require explicit review before enabling official_statistics in ingestion. Test with python test_regional_receipts.py and node test_regions.js.

## Simplified portal
Six primary tabs. History & forecasts nests under Remittances. Methodology, downloads, sources and About are in the footer. Research tools retain period controls. The Regions share map leads, followed by rankings, a collapsed receipts archive and scenarios. All eight HTTP routes preserved. Test scripts/test_router.py, scripts/test_lazy.py and scripts/test_early_warning_period.py after build.
