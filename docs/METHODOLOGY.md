# Methodological framework

## 1. Statistical definitions

Two remittance definitions exist in the platform and are never added or compared in one ratio:

- **CBU cross-border transfers** (monthly since 2019; annual and half-year by country): transfers through payment and money-transfer systems as published by CBU. Used for the main charts, country corridors, projections and early-warning rules.
- **World Bank balance-of-payments series** (BX.TRF.PWKR.CD.DT received, BM.TRF.PWKR.CD.DT paid; annual): used only for macro-context ratios, over World Bank denominators of the same year. For 2024 the two differ (about USD 17.2bn against 14.9bn).

Partial-year figures (Q1, H1, nine months) are labelled and are not compared with full-year figures. A blank value means "not published", never zero.

## 2. Provenance and revisions

Every observation is stored with its source identifier and document link (page number where known) and is recorded in an observation ledger. Source documents are fingerprinted (SHA-256). When a published value changes, the ledger keeps the earlier value and the revision is listed in `audit/revisions.json`. The dataset version is the hash of the manifest of all published data, so identical data always yields the same identifier.

## 3. Missing data

Each gap is classified into one of six categories and, offline, a seventh "undetermined" class is used when the repository cannot tell: should exist; not yet published; never published; technical retrieval failure; methodological exclusion; provisional or revised. A retrieval failure is never asserted without evidence of a failed request. Missing values are not interpolated.

## 4. Automated updates

A daily job retrieves exchange rates and checks CBU and World Bank sources; a weekly job refreshes slower series. New monthly or quarterly figures are accepted automatically only when extracted from the official document, anchored to known values, and corroborated; conflicting or unverified candidates are held for review. Retrieval failures retry with backoff and are reported, not hidden.

## 5. Monthly projection

Two models are combined with equal weights on the log scale: a seasonal-naive benchmark with drift (seasonal factors exclude 2020 and 2022) and a damped local-linear-trend state-space model. All subsets of the candidate models (including a BVAR and a MIDAS model) were compared by strictly causal rolling-origin evaluation (24 origins); a four-model inverse-error blend that had looked better was found to leak information and was dropped. Reported accuracy for h = 1, 3, 6, 12 months: RMSE 9.3%, 11.0%, 10.9%, 14.0%; 80% interval coverage 0.85-0.90 in the causal evaluation. The choice between the two retained models and simpler alternatives is not statistically distinguishable on this sample.

## 6. Annual and country projections

Persistence plus a damped Theil-Sen log trend. A backtest over 74 series (333 forecasts) showed no measurable gain over persistence (RMSE of logs 0.398 vs 0.396), so the blend is presented as a scenario range, with bands scaled by 1.5 after own-error bands covered only 69% of outcomes. The horizon is three years. National figures for years covered by the monthly model are taken from that model. Country half-year projections have not been separately backtested.

## 7. Early-warning indicators

Monitoring rules, not forecasts or causal claims. Thresholds come from history: single-month year-on-year decline (watch -5%, alert -10%; 14 of 81 months breached watch, all inside 2020, March 2022 and 2023), persistent decline (2 and 3 months), surprise against the one-month projection (z -1.28 and -2), 30-day RUB and USD/UZS moves (5th and 1st percentile of the adverse tail since 2018-02), and change in the Russia corridor share. Only two downturn episodes exist, so thresholds are checked against history, not statistically calibrated. External disruptions and labour-market conditions are not measured.

## 8. Macro-context indicators

Remittances/GDP, per capita, net balance, share of goods exports and of reserves, real value in soums (annual average rate deflated by CPI, 2018 = 100) and rolling 12-month inflows. Series start in 2018 because the 2017 exchange-rate unification breaks USD ratios. Omitted for lack of defensible data: country HHI for the latest periods, exchange-rate sensitivity, volatility, household FX supply, resilience composite.

## 9. Reproducibility

`python build.py` regenerates the site from the repository; scripts under `scripts/` have offline tests that run in CI. Evaluation scripts (`forecast_eval.py`, `annual_eval.py`) reproduce the figures quoted above.
