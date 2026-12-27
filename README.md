# RemitWatch UZ • September 2026 coverage

Open site/index.html locally. All data and interactive controls are embedded. Site exports include four September briefs and archived March 2026 briefs, a flow CSV, JSON and SQLite. Printed reports reflect the selected period. No unique sender estimates, HHI or forecasts are supported by the incomplete country data.

## Documentation

Institutional documentation is in `docs/`: [overview](docs/OVERVIEW.md), [methodology](docs/METHODOLOGY.md), [governance, QA and limitations](docs/GOVERNANCE_AND_QA.md), [architecture](docs/ARCHITECTURE.md). Licensing: [LICENSING.md](LICENSING.md). Downloads are the CSV, JSON and SQLite exports linked from the site; provenance and source-check status are at https://remitwatch-uz.fly.dev/audit/

## Evidence

See cbu.json for original links and fingerprints.json for SHA-256 checksums. CBU D chart 1 provides monthly 2023 data and the 2024 cross-check, C chart 1 supplies 2024 and confirms H1 2025, A figure 2.1.12 supplies 2025 and the original Q1 2026 vintage. B figure 2.1.9 lacks exact labels. Do not infer them from pixel heights. Rounded monthly figures need not sum to published annual totals. C page 2 and D page 3 contain rounded outward totals. The World Bank WDI API annual series in received.json and paid.json use current dollars converted to millions. Never splice these into the CBU series. Year-on-year and month-on-month growth use 100 × (current / previous − 1). Missing observations stay blank.

## Run

Python 3.11+ runs build.py with the standard library. Install playwright with pip and run python -m playwright install chromium then python test.py. Set CHROME to use a custom Chromium executable. Run python monitor.py separately to stage revisions, FX, and source pages. A failed check or revision exits nonzero. Examine review/status.json. The collector does not automatically parse new PDFs. Review new source definitions and data, extend cbu.json and update period-specific constraints, captions, tests and PDF names before releasing another period. Keep old reports. CI only deploys reviewed main pushes or manual main runs when enabled.

## Publish

Production deploys from `main` through GitHub Actions when the repository variable `FLY_ENABLED` is `true` and an app-scoped `FLY_API_TOKEN` secret is set; the workflow builds, tests, deploys to the Fly.io app `remitwatch-uz` and runs a post-deploy smoke test. For a manual release, run `fly deploy --remote-only --ha=false` from the app directory. The app runs in Frankfurt (`fra`) on one shared CPU with 256 MB of memory, one minimum running machine and no volume, as configured in `fly.toml`. Charges may apply. Never commit credentials. No other app is targeted.

## Historical extension

CBU E slide 12 covers 2019–20. F slide 6 covers 2021–22. G slide 8 supplies January–September 2026 and revises March from 1335 to 1337 million USD. H supplies H1 2026 channel shares and rounded outflows. In annual-coverage.csv, 1995–2004 have no reported WDI values in the downloaded series. Missing dollar values are empty. The last column counts available CBU months. The January–September comparison column uses the same nine months each year. No annual extrapolation.

## Expanded dashboard and historical archive

Open the Reports tab or use a URL like /?report=2026-09&lang=EN#archive. The 93 briefs are retrospective, generated from the same reviewed monthly snapshot, January 2019 to September 2026. They are not contemporaneous releases. The separate dashboard PDFs include warnings, the national balance, selected corridors and WDI. Printing a brief prints only that month.

The country explorer includes annual and first-half flows in both directions and selected Q1 shares. site/countries.csv contains 860 observations across 36 individual economies and three geographic groupings. annual and half describe inflows, annual_out and half_out describe outflows, and q1_pct contains first-quarter shares. Zeros are as published in rounded tables. Missing observations are omitted. Year-on-year growth requires the same period one year earlier and a positive base. Comparisons are based on displayed amounts, so differences from published rates calculated before rounding are possible. No sender counts are inferred. Country coverage varies. Russia's 2026 first-half growth is available separately, without an exact amount in the selected sources. Country shares measure value only.

The country map's top-level CSV link downloads `country-inflows.csv` or `country-outflows.csv`, depending on the selected direction. These contain all published annual and first-half monetary amounts for that direction, retaining the source identifiers and URLs. Hovering or focusing a country on the map (or choosing its ranking entry) also exposes country-specific inflow, outflow and net-flow CSVs under `site/country/`. Net flow is inflow minus outflow for the same country, year and reporting period; it is only calculated where both monetary amounts were published. Missing directions are not treated as zero. The combined `countries.csv` continues to include Q1 percentage shares.

research.json contains source links keyed by the letters used on the page and in the CSV. Annual bilateral transfers use T for 2014–19, U for 2020 and V for 2021. T reports full-year 2019 values that reconcile to quarterly amounts within rounding. U shows inconsistent 2019 amounts for several non-CIS countries and is used here for 2020 only. W supplies the first halves of 2020–22. Q (2023 annual report, p. 101) gives five destination-country outflow amounts for 2022 and 2023; the 2022 values are rounded chart labels and the 2023 values use the more precise report text. Z (2024 annual report, p. 110) gives five destination-country outflow amounts for 2024. These years are explicitly partial, and other destinations are omitted rather than imputed. National outflow totals are a separate series. Later country amounts use J diagram 7, K diagram 2, S figure 3.2.2.5, C and D. For Türkiye in 2024 the later comparison J gives 406 million versus 405 million in D. The historical CBU annual totals through 2021 supersede sums of rounded monthly values in the annual panel. Annual inflows in 2022–25 are monthly sums. The 2008–09 Bank of Russia series is limited to money transfer operators in one bilateral corridor; it is available only as a clearly marked supplementary `site/country/RU-MTO-2008-2009.csv` download when inspecting Russia. It is not added to Uzbekistan totals or to the main bilateral inflow, outflow and net-flow files. The 1995–2004 WDI gap remains missing.

Inflow alerts appear for a year-on-year decline of at least 5% in the selected month or its trailing three-month total. Declines above 10% are marked as sharp. The optional PostgreSQL API uses site/countries.csv and excludes noncountry aggregates from rankings.

## Research portal refresh

Actions → RemitWatch data refresh runs daily at 04:17 UTC (09:17 Tashkent, best effort). Inspect the run summary and release-review artifact. Use Run workflow on main if delayed. The FX job commits validated changes only. Dates without a capture remain missing. The annual flow explorer ranks up to six reported countries and shows independently reported channels. Path widths encode USD volume relative to each panel maximum. UZS uses an explicitly fixed FX date. YoY uses adjacent years only.

The remittances job checks registered publications and WDI for revisions. New bulletins require editorial extraction. To propose one observation, choose remittances and supply JSON with period (YYYY-MM), usd_million (positive integer), status (preliminary, final or revised), source (unique uppercase identifier), release_date (ISO date) and url (CBU URL). Check evidence, any derived benchmarks and related static reports before merging. Git history preserves past snapshots. Enable Actions PR creation and allow the bot to push FX updates to main. No initial sync timestamp is inferred for the historical seed.

Use python scripts/update_data.py check, python build.py and python test.py with Playwright Chromium installed. The Fly publication gate requires repository variable FLY_ENABLED=true and app-scoped secret FLY_API_TOKEN. Run RemitWatch manually to retry deployment. Keep credentials out of the repository.

## 4.0 overview

The main selector controls year-to-date cards, inflow trend and monthly flow warnings. Missing outflows leave the balance unavailable. The country panel has its own frequency and year. The map shows categorical coverage, not transfer volume. Select a reported country or a row for details. The channel charts and annual explorer each carry their own periods. The September 2026 monthly sum rounds to the published 9M figure.

Map geometry is a simplified equirectangular rendering of Natural Earth via world-atlas countries-110m, with antimeridian corrections. See world-LICENSE. Small territories may have no polygon at this resolution and remain accessible through the list.

## Interactive statistics

Open #history to explore national monthly and complete quarterly inflows, annual CBU totals, World Bank personal remittances or individual country series. The date range is local to this explorer. The graph stays chronological when the table is sorted. Hover, tap, use arrow keys or focus a period in the table. YoY uses the matching prior-year observation even outside the displayed window. Q1 shares use percentage-point differences. Missing comparisons stay blank. CSV and JSON use the filtered rows in table order with units, source identifiers and unrounded calculations.

Open /?compare=1#history or use Compare countries to plot up to five matched country series. Annual inflows default to Kazakhstan, South Korea, Türkiye and the US. Country choices are kept separately for each indicator while browsing. Chart lines break for missing years. Filtered exports include a row per country and period, with missing values represented as blank CSV fields or JSON null. Q1 share changes use percentage points.

## RRAS-informed public indicators

The [UNCDF guide](https://migrantmoney.uncdf.org/wp-content/uploads/2023/01/UNCDF-RRAS_reference-guide.pdf), pp. 15–17 and 23, informs the coverage panel and quality checks. RemitWatch publishes aggregate statistics. It does not collect customer or transaction identifiers and is not a regulatory reporting system.

data/coverage.json records the publication and PDF page. Compare each bulletin with the monthly series at its published precision. Any material discrepancy stops the build for editorial review. Revisit both sources and the revision log before changing a benchmark. Independent rounding of monthly values can require review. An outbound total without a full monthly series has no reconciliation result.

For additions, use one record per period and direction, with the same population, currency coverage and reporting boundary for all measures in a row. Only use published, disclosure-safe aggregates. Transaction counts refer to completed transfers. Unique people count distinct recipients for inflows and senders for outflows across the full period. Never sum monthly or provider headcounts. Use female_people only for a compatible published subgroup with a known denominator. Do not infer it from migration employment data. A null means evidence is unavailable in the reviewed source. Channel percentages refer to amounts in P2P, MTO, SWIFT order. Never infer a country-by-channel breakdown from independent totals.

Run python scripts/test_coverage.py and python build.py before publication. The browser test suite runs these validation unit tests as well. All numbers used in the unit tests are synthetic and kept out of the release datasets.

Country comparison defaults to Share of total (%). Each numerator is divided by the national CBU total for the identical period and direction, irrespective of which countries are displayed. Annual inflows use CBU published totals to 2021 and sums of 12 monthly observations thereafter. Annual outflows use reported annual totals. H1 2020–22 uses the totals in CBU Addendum 9 (W, PDF p. 42), including 3,330 and 6,535 million USD in 2021 and 2022. Other H1 inflows use six complete months. Q1 shares come directly from source L. Dollar amounts and denominators are rounded in the underlying publications, so derived shares are approximate. Share changes are percentage-point differences calculated before rounding. Filtered monetary corridor exports include amount_usd_million, national_total_usd_million and share_pct.

## Motion and accessibility

The page animates newly visible charts, bars, report sparklines, table rows and rankings. Sorting retains the chart and selected period. Map arcs connect representative country locations to Uzbekistan and reverse for outflows. They illustrate direction only. Their width and path carry no information about transaction volume, exact addresses or payment intermediaries. Reduced-motion preferences and printing disable motion effects. Annual timeline playback remains user-controlled.

### Macro ticker

The 37px strip in ticker.html is compiled by build.py with the validated data/macro_ticker.json snapshot. The Sources button shows observation periods, UTC timestamps of the last saved change and links. When CBU does not identify the inflation month, period stays null. The annual ratio divides twelve reviewed months of CBU inward transfers by same-year World Bank current USD GDP. This is a portal calculation. FX deltas are percentages against the preceding official fixing. The browser can display a newer complete CBU fixing ahead of the next commit. Its timestamp reflects retrieval. A network failure leaves the embedded figures intact.

Run python scripts/test_ticker.py, python scripts/ticker.py, python scripts/update_data.py check and python build.py from the repository root. The updater checks CBU FX, the CBU English dashboard, e-GDDS reserves and World Bank GDP independently. A missing or malformed feed retains its previous observations and emits a workflow warning. Review warnings and publication periods after source layout changes. The separate release monitor checks CBUSS.

GitHub Actions → RemitWatch data refresh runs daily at 04:17 UTC (09:17 Tashkent). Scheduled runs can be delayed. Check the fx job and its summary, or use Run workflow on main with dataset fx and observation blank to refresh the ticker manually. Only changes are committed. Inspect the history of data/macro_ticker.json for saved vintages. The publish job reuses the tested Fly deployment.

### Monthly archive and automated refresh

CBU table 2 (https://cbu.uz/ru/press_center/reviews/38771/) reports January–April 2018 transfers disbursed and sent in USD millions. The explorer offers separate inflow, outflow and calculated net series. No interpolation across May–December 2018 is used. The uninterrupted monthly inflow series starts January 2019.

The daily fx job also runs scripts/history_sync.py. It checks both table totals, month order and the two World Bank annual remittance series before publishing changes. Missing years or bad responses retain the last saved values. PDF tables still require review for scope, units and period before publication. Monitor artifacts are evidence for review, not proof of new observations. Use the remittances workflow for monthly updates. Country and channel data require changes to research.json or cbu.json.

## USD/UZS exchange rate history

The reference page is the portal route `/exchange-rates/` (module `fx.js`); its data is built into `site/exchange-rates/archive.json` and fetched on demand. The historical month-end observations and the recent daily backfill are in `data/usd_uzs_monthly.csv` and `data/usd_uzs_daily.csv`. Values are the official CBU rates per one US dollar. The month-end backfill was sampled on each calendar month's final day using the [CBU archive API](https://cbu.uz/uz/arkhiv-kursov-valyut/veb-masteram/). Each row retains the CBU effective date.

The existing FX refresh appends validated observations to `data/fx_rates_history.csv`. The build merges those USD fixings into the daily series and derives subsequent monthly points from the last recorded fixing in each month. The current month shows the latest available fixing. The exchange-rate page deploys through the same workflow as the dashboard.

## Independent analysis

analysis.js renders the Analysis section (#analysis) for the selected month in all four languages. It is rule-based and computed from the published series only: month and year-to-date growth with absolute changes, rank among the same calendar month since 2019, distance from the monthly record, YoY streaks, trailing 12-month and 3-month momentum, seasonal factors (ratio to calendar-year mean, excluding 2020 and 2022) with a seasonally adjusted month-on-month change, CBU rounded outflows, the soʻm value at the official month-end rate (data/usd_uzs_monthly.csv), and the latest structural data within a year of the selection (Russia's Q1 share, H1 corridor growth on bases of at least USD 20 million, P2P channel share). It infers no causes and makes no forecasts.

## Automatic monthly updates

The daily "RemitWatch data refresh" workflow runs scripts/cbu_watch.py after the FX refresh. It reads the CBU news feed and press-release list, keeps publications about the FX market or remittances, and extracts text from the pages and their PDFs. The next month's value is taken only from directly after a run of at least four numbers matching the months already in the series. It must also agree with a stated January–month total, or appear in two documents, and fall within plausible bounds. A verified value is added as a preliminary observation, rebuilt, put through the full browser test suite, committed and deployed. If a publication mentions the month but the value cannot be verified, or any step fails, the workflow opens a GitHub issue with the evidence. Run the workflow with dataset "watch-test" to replay September 2026 against the live CBU site without publishing. Offline parser tests: python scripts/test_cbu_watch.py.

## Automatic quarterly indicators

Every Monday the "RemitWatch data refresh" workflow runs scripts/cbu_quarterly.py. It reads the same CBU feed and releases as the monthly watcher. It extracts period totals for Q1, January–June, January–September and the full year: outflows, channel shares (P2P, transfer systems, SWIFT), inflow totals, country amounts (January–June, full year, Q1 shares) and corrections to past months. Outflows must be plausible against the same period a year earlier and rise through the year. Channel shares must sum to 100. Inflow totals are stored at the CBU's USD 100m precision and the build requires them to equal the monthly series. Country amounts need at least three countries, each plausible against the prior year, with a total not above the national figure. A past-month correction must be confirmed by a stated year-to-date total. Verified figures go to data/coverage.json, research.json and the monthly series, then through the full browser tests and the deploy. Stored values are never overwritten: differences and anything unverifiable open a GitHub issue. Outflow cards, channel charts and CSV exports read these files directly. Run dataset "quarterly-test" to check the extractor against the CBU documents behind the stored H1 2025, H1 2026 and 9M 2026 figures without publishing. Offline tests: python scripts/test_cbu_quarterly.py.

## Historical exchange rates (USD and RUB)

`/exchange-rates/` shows official CBU rates for eleven currencies (`?cur=RUB`, `?fxint=daily`, `?fxfrom=`/`fxto=` persist the view); the old `/exchange-rates/index.html` URL redirects there.
The historical exchange-rate page covers USD, RUB, EUR, GBP, JPY, KRW, KZT, CNY, TRY, AED and SAR. Source: Central Bank of Uzbekistan's dated exchange-rate JSON archive. The supplied calendar-day series (through 2026-11-30) are stored in `data/fx_history/<CCY>.csv`; the existing complete RUB archive remains `data/rub_uzs_daily.csv`. USD's reviewed month-end observations are retained for incomplete historical months. Each currency offers month-end, complete-month average, published daily fixings and full calendar-day CSV downloads. Gaps in EUR, GBP, JPY, KRW, CNY and AED within their historical coverage have been checked against the official dated CBU JSON archive; recovered observations retain the requested date, effective fixing date, original nominal, quoted rate and exact source URL in `data/fx_history_backfill.csv`. Unverified observations are never interpolated. A valid month-end fixing is retained even if other days of its month are missing; incomplete-month averages remain blank. The current month-end series is provisional. Rates are normalized per one currency unit; pre-1998 RUB is expressed in new rubles (1,000 old = 1 new).
The daily GitHub Actions data refresh runs `scripts/fx_history_sync.py`, which requests all currencies for each missing calendar date, validates the effective date and nominal, and retries from the first unavailable day. `scripts/fx_archive.py` rebuilds the page and downloadable CSVs. The existing daily workflow publishes the rebuilt site to Fly.io. A stale CBU history is reported as a failed refresh, not silently substituted with estimates.


## Model projection (Interactive statistics)

`scripts/forecast.py` projects monthly inflows up to the end of next year and shows the result as a projection in the Interactive statistics chart. It averages two models with equal weights: a seasonal benchmark (same month last year times the latest twelve-month growth) and a damped-trend state-space model on seasonally adjusted log inflows. They err in opposite directions out of sample, so the average has lower bias and error than either alone (RMSE about 9% at one month and 14% at twelve, against 11.5% and 16.4% for the benchmark). No weights are fitted, so the reported errors contain no look-ahead. A BVAR with the ruble cross rate and a MIDAS nowcast were removed in December 2026 because they added no accuracy in 24 rolling origins; `scripts/forecast_eval.py` reproduces the comparison. Estimation starts in January 2023 on seasonally adjusted data and is repeated at every origin since September 2024. The 50% and 80% bands come from the combination's realised out-of-sample errors; `data/forecast.json` also records MAE, MASE, bias and 80% coverage by horizon. With only 24 overlapping origins the accuracy figures are indicative. `build.py` recomputes the projection when numpy and scipy are installed; otherwise it uses `data/forecast.json`. The projection is for illustration only. It is not an official forecast.

## Design

The page follows an editorial layout in the manner of The Economist. Content sits in a single 1280px column with side margins on a white page. Headlines are set in serif and sections are separated by hairline rules. Each section opens with a short lapis bar, and there are no boxed cards. The colours keep the Samarkand identity: lapis (#192E53) for the brand and structure, tile cobalt (#2F5DA8) for inflows, pomegranate (#A32D48) for outflows and sky-tile blue (#5B9BD5) for highlights and projections. Piazzolla is used for headlines and the brand name, and Inter for body text, interface and figures. Both fonts are self-hosted under the SIL Open Font License (`static/fonts/`). The logo is an eight-pointed girih star with a rising line (`static/mark.svg`).


### Automatic destination-country outflows

The weekly quarterly workflow (Monday 09:47 Tashkent time) checks the official
CBU annual-report index for the latest two reports and scans recent CBU
releases for dated annual and January–June outgoing personal transfers by
destination. The conservative parser in scripts/cbu_outflow_countries.py
accepts only clearly outgoing country breakdowns with at least three named
destinations, explicit USD amounts, a stated country count, a stated share and
a consistent national total. It checks the national total against the stored
figure when available. Existing rows are preserved; conflicts, incomplete
extractions and download errors are recorded for review. Unsupported chart or
table formats are not guessed. Verified new observations carry the source
URL/page and are marked partial, because the CBU may only report selected
destinations. The standard build, browser tests, commit and Fly.io deployment
publish them in the country tabs and CSV exports. No missing amounts are filled
with estimates or zeros. The quarterly-test mode remains read-only.
Offline tests: python scripts/test_cbu_outflow_countries.py.

### Interactive statistics and corridor forecasts

Choose a direction (inflows, outflows or balance), coverage (Uzbekistan total,
by country, or January–April 2018 archive), frequency and published date range.
Country comparisons remain available. The forecast control offers five- and
ten-year horizons from each eligible series' most recent reported observation.
The annual national series and annual/January–June country series use a
fixed equal-weight blend of persistence and a damped Theil–Sen log(1+x)
trend. No missing years are filled. At least five published observations
spanning four years and a last observation no more than two reporting years
behind the current national series are required. Rolling historical errors
are scaled by elapsed time; illustrative 50% and 80% ranges widen with the
horizon. These are not guaranteed probability intervals or official forecasts.
Corridor models are independent and are not reconciled to national totals.
New data rebuilds the models automatically. Exports identify forecasts and
include ranges, period and country. The original short-horizon national
monthly model remains separate.

### Downloadable reports

The monthly analysis and archive open the **Executive Brief** by default.
A shared report renderer offers three formats in Uzbek Latin, Uzbek Cyrillic,
Russian and English:

- Executive Brief (2 pages): headline, monthly, YoY and year-to-date KPIs,
  comparison chart, matched-period net flows, published corridor amounts and
  Russia's explicitly dated Q1 share where available. Compact notes and source
  references are placed at the bottom of each page.
- Analytical Report (5 pages): the executive brief plus historical benchmarks,
  seasonality, exchange-rate translation, and matched corridor contributions.
  Contribution is a corridor's absolute change divided by the matching prior
  national inflow total in USD. Missing countries and aggregate groups are
  excluded. No full HHI is calculated from partial data. FX conversion is
  descriptive, not a causal decomposition.
- Forecast & Risk Outlook (4 pages): current monthly forecast median and
  50/80% ranges, rolling backtest errors and risk indicators, independent
  annual national projections, and available five-year country projections.
  Country base years may differ; independent projections do not add up to
  national totals. Annual model ranges are illustrative, not probability
  guarantees. The forecast format is enabled only when the selected period
  is the latest observation and the model is current.

The latest month PDFs for all supported formats are generated during the
browser test suite; older factual reports are printed/saved through the
browser. The report link preserves language, selected month and format
(`?report=2026-09&lang=EN&format=analytical#archive`). Reports are retrospective
and use the current reviewed snapshot; they are not contemporaneous releases.
From Interactive statistics, **Download report** opens a selection-specific
Executive Brief (one page by default), two-page Analytical Report or, where
the selected model is available and the view reaches the latest observation,
two-page Forecast & Risk Outlook. The filters, display units, selected
countries, periods and projection horizon are preserved in the shareable
report link. Custom reports use browser Save PDF; CSV/JSON remain available
for the underlying data. The comparison uses the last shared reported period
when possible, and missing values are never treated as zero. Currency
translation uses official month-end rates.
 
Historical shock notes are included only for documented, directionally
consistent USD inflow changes of at least 15% YoY in supported periods.
The evidence covers the COVID-19 interruptions of spring 2020, the 2022
transfer/value surge and 2023 normalization, with linked World Bank sources.
These notes are evidence-based context, not causal effect estimates;
unexplained changes do not receive a speculative reason. Forecast formats
include an illustrative ±10% sensitivity of the model median, separate from
the published model uncertainty ranges.


### Phase 1 reliability safeguards

Scheduled source checks distinguish **checked / updated / review needed / source unavailable**. The monthly and quarterly watchers retain per-source retrieval errors in the Actions review artifacts and step summary. Missing or malformed feeds/pages/PDFs cannot produce a clean “nothing new” result. A partial scan (some sources timed out but documents were retrieved) keeps the `source_unavailable` status, opens a deduplicated review issue and exits 20 without failing the job or blocking downstream jobs; retrieval that fails outright (nothing retrieved, or failures outnumbering successes) exits 30 and fails the job. Verified values may still be published when unrelated sources fail, with the degraded status and issue retained. CBUSS is a supplementary source: its outage is a visible warning in the publication monitor rather than a failure of independently retrieved documents.

Historical narrative statistics use only completed reference windows up to the selected month, and P2P shares are compared across identical windows in consecutive years. The map remains independently selectable; later windows are explicitly identified. Forecasts are only available for the current reporting period. This is reference-period consistency, not yet historical release-vintage reconstruction.

The official FX archive updater also attempts a bounded repair of missing **interior** calendar dates using the CBU's dated API. It does not overwrite reviewed observations, extrapolate before a currency's archive starts, or interpolate when the source is unavailable. Unresolved gaps retain their incomplete coverage labels.

### Phase 2: public audit register

The **Data audit and update status** link opens a separate page at `/audit/index.html`.
It provides a coverage register, last recorded source-check outcomes (including incomplete
or failed retrievals), links to the workflow evidence, a source register, known revisions
and exact build-input checksums. It does not show a successful check until real evidence is
recorded. Each report page identifies the current data snapshot and the build commit;
the selected report month is a reference period, not a reconstructed publication vintage.

The audit exports are:

- `audit/observations.csv`: observation ID, period, dimensions, unit, value, provenance,
  release date if actually recorded, and observation status. Legacy source mappings or
  unidentified sources are explicitly labelled. Null values and unknown dates remain blank.
- `audit/coverage.json`: dates, observation counts, monitoring thresholds and missing
  calendar-day counts for FX files (where applicable).
- `audit/health.json`: source-check outcomes and workflow evidence, separate from data dates.
- `audit/revisions.json`: original documented revisions plus a baseline and observed
  additions/revisions/removals/metadata changes from subsequent successful captures.
- `audit/sources.json`: source URLs and previously recorded hashes, if available.
- `audit/manifest.json` and `audit/snapshot.zip`: content-addressed SHA-256 manifest and exact
  input bytes for the current build, including model results if present. Code is pinned by
  the build commit. FX archives have file checksums and existing detailed CSV downloads;
  the audit observation ledger covers core published aggregate and latest ticker records,
  not each individual historical FX fixing. Git history preserves committed input files.

The audit ledger starts with the existing reviewed snapshot; do not infer vintage dates
from the period or the baseline timestamp. Scheduled FX/history/ticker (daily),
monthly (daily), quarterly (weekly), and source monitor jobs save their successes or errors;
the last job persists status even if an upstream data job failed or found no new release.
One validated site deployment follows those checks. Freshness thresholds are internal
monitoring rules, not CBU promised release deadlines. An automatically maintained GitHub
issue summarizes attention items. The public page also calculates age relative to today.

Run `python scripts/test_audit.py` for offline tests, `python scripts/audit.py capture` after
verified changes (before committing), and `BUILD_SHA=$(git rev-parse HEAD) python build.py`
to reproduce a site from the selected checkout. For older pre-audit dates, full
point-in-time datasets and actual publication dates may not exist. The public snapshot ZIP
is the current build; each Git commit and CI artifact provides evidence of historical builds.
