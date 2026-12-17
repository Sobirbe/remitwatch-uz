# Data governance, quality assurance and maintenance

## Governance principles

1. **Source first.** Official publications (CBU, World Bank) are the only sources of observations. Derived figures are labelled as derived.
2. **No fabrication.** No invented, interpolated or back-filled observations; no claimed DOI; no claimed endorsement.
3. **Traceability.** Each value links to its document; changes are recorded in the revision ledger.
4. **Transparency of limits.** Gaps, definitions and model weaknesses are published next to the numbers.
5. **Licensing.** Own work is CC BY 4.0; source materials keep their own terms (see [LICENSING](../LICENSING.md)). Rights are stated per dataset in the catalogue. Written clarification for report-derived CBU statistics is requested separately ([draft](LICENSING_CLARIFICATION.md); status in `data/licensing_clarification.json`).
6. **Retained by design.** Automatic updates, interactive visualisations and downloadable datasets are core functions and are kept in any change to licensing or presentation.
7. **Single accountable maintainer**, with all changes visible in the public repository history; in the current workflow, changes reach `main` through pull requests merged by the maintainer.

## Update and maintenance procedures

| Cadence | What runs | Output |
|---|---|---|
| Daily 04:17 UTC | exchange-rate refresh; World Bank and CBU source checks; CBU monthly discovery; audit snapshot | one data commit per refresh, one audit commit |
| Weekly (Mon 04:47 UTC) | scheduled run of the same workflow (see `update-data.yml` for the jobs it triggers) | as above |
| On merge to `main` | tests, build, browser tests, deployment | live site |

New CBU monthly or quarterly figures are published automatically only after extraction, anchoring and corroboration checks; otherwise a review file is produced and the run reports it without failing. A run fails only on a real retrieval error or failed test. Rollback: revert the commit on `main`; the deployment workflow redeploys the previous state.

## Quality assurance

- Offline test suites for ingestion, exchange-rate archives, coverage, audit ledger, forecasts, early warning, macro ratios and open-data release; a browser suite for reports, exports and interface behaviour.
- Reports and exports are checked against the data for the selected period (ranges, sums, year-on-year).
- Forecast tests include a no-look-ahead check (corrupting future data must not change a forecast).
- The build fails when an open-data column is undocumented or a checksum mismatches.
- Each phase of development is logged with evidence in `DEVELOPMENT_LOG.md`; current status is in `PROJECT_PROGRESS.md`.

## Known limitations

- October 2026 monthly inflow is not yet determined (no published figure found).
- Country outflows end at 2024; quarter shares end at Q1 2026; the Russia H1 amount for 2023, 2024 and 2026 and several annual Russia amounts (2022, 2023, 2025) are not in the sources used.
- Monthly CBU data begin in 2019; earlier monthly history was not recovered.
- Only two downturn episodes exist, limiting calibration of early-warning thresholds; FX percentile thresholds are in-sample.
- Annual and country projections show no measured edge over persistence; country half-year projections are untested.
- The scheduled refresh has been fixed after failures caused by an empty RSS feed and transient timeouts; sustained success of the fixed workflow is to be confirmed over several runs.
- Third-party data may be revised, and availability of CBU and World Bank sites is outside the platform's control.

## Sustainability

The platform runs on one small Fly.io machine and free CI minutes; operating cost is low. Main risks are dependence on a single maintainer, changes to CBU document layouts, and source terms. Mitigations in place: public code and data, automated tests, documented procedures. Not in place: a second maintainer, an institutional host, a registered archival DOI. These are the priorities for institutional collaboration.
