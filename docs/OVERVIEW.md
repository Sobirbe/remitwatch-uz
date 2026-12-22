# RemitWatch UZ: project overview

RemitWatch UZ is an independent research platform that tracks cross-border remittances to and from Uzbekistan and related macroeconomic indicators. It collects publicly available statistics, keeps each value tied to the document it came from, and publishes them with the reasoning needed to check them. Live site: https://remitwatch-uz.fly.dev/ · Code and history: https://github.com/Sobirbe/remitwatch-uz

**Status and independence.** The platform is not an official publication of the Central Bank of Uzbekistan (CBU), the Institute for Macroeconomic and Regional Studies, or any other institution, and has not been endorsed by any. It has no registered DOI. Maintainer: Sobir Shukurov (ORCID 0000-0002-2561-3589).

## What it provides

| Layer | Content | Where |
|---|---|---|
| Observations | Monthly CBU inflows (Jan 2019 to Sep 2026), annual and half-year flows by country in both directions, channel shares, official exchange rates (daily, 11 currencies) | main page, `site/*.csv`, `site/exchange-rates/` |
| Provenance | Source link and page per value, revision ledger, coverage register, per-indicator inventory with a six-way gap classification, snapshot checksums | `site/audit/` |
| Analysis | Monthly projection with backtested accuracy; annual and country projections; macro-context ratios; early-warning indicators | main page panels, `site/data.json`, CSV exports |
| Reports | Period-accurate reports (month, quarter, year, custom range) in Uzbek (Latin and Cyrillic), Russian and English, as PDF and CSV/JSON exports | main page |

## Research applications

- Studying the size, seasonality and revision behaviour of remittance inflows, with every figure traceable to a CBU or World Bank document.
- Corridor analysis (the Russia share was 70-87% of annual inflows in the years with published country detail between 2014 and 2024).
- Teaching and replication: the data, the dictionary and the scripts that build the site are public.

## Policy applications

- Monitoring inflow momentum with explicit, history-checked rules (early-warning panel) instead of ad hoc reading of monthly changes.
- Placing remittances in macro context (share of GDP, goods exports and reserves; real value in soums) using one stated definition.
- Showing forecast uncertainty and the evidence for it, so projections are used as ranges and not point claims.

## What it does not do

Its monthly projection runs to the end of next year; separate annual and country projections offer five- and ten-year illustrative horizons with wider uncertainty ranges. It does not claim causes for movements, estimate exchange-rate elasticities, or fill missing observations. Where a figure is not published it says so and why.

See also: [METHODOLOGY](METHODOLOGY.md) · [GOVERNANCE_AND_QA](GOVERNANCE_AND_QA.md) · [ARCHITECTURE](ARCHITECTURE.md) · [LICENSING](../LICENSING.md)
