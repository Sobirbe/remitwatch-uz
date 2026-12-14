# RemitWatch UZ API

This is an optional service alongside the four-language dashboard. It serves the existing static site at /, the API under /api/v1, interactive documentation at /docs and the machine-readable contract at /openapi.json. The existing charts still use the reviewed static snapshot. API approvals update PostgreSQL only. No private payment telemetry is used.

## Start locally

Use a new database. From the repository root set PGPASSWORD to a local development password, then run:

    docker compose -f backend/compose.yaml up --build

Open http://localhost:8080/docs. Compose uses a persistent volume. Keep this development database private. The admin routes are disabled until ADMIN_TOKEN contains at least 32 characters. Generate a random token in your secret manager.

Alternatively use Python 3.12 and PostgreSQL 16. Set DATABASE_URL to a PostgreSQL connection URI. Use TLS for remote connections. For TimescaleDB 2.13+ set TIMESCALE=1 before initialization. Leave it unset on standard PostgreSQL. Initialize the hypertable before inserting data. Only the schema owner should run migrations.

    python -m pip install -r backend/requirements.txt
    python -m backend.jobs init
    python -m backend.jobs seed
    python -m backend.jobs fx
    python -m uvicorn backend.api:app --port 8080

Use an isolated empty database for integration tests. After init and seed set REMIT_DISPOSABLE_TEST_DB=yes and run python -m backend.test. This test inserts synthetic quotes and a test revision. Never point the test at a production database.

## Ingestion and provenance

- FX job → CBU official JSON → validate one effective date and seven distinct positive rates → divide Rate by Nominal → upsert per currency and date. The archived fixtures cover 2026-09-30 and 2026-12-13. Source https://cbu.uz/uz/arkhiv-kursov-valyut/json/all/2026-09-30/ and the daily endpoint https://cbu.uz/uz/arkhiv-kursov-valyut/json/. Use effective dates even when the fetch date differs. Fetch retries transient errors four times in total.
- Review job or authorized upload → strict parser → review queue → human approval → append-only releases → current_flows → API. Stage a normalized CSV or first-sheet XLSX using flow-template.csv as the header contract. Use ISO dates or Excel date cells, numeric values, month counts 1, 3, 6, 9 or 12 and exactly one amount scale. A channel share can have a blank amount. For other layouts, map the source to the template first. The PDF adapter targets the CBU January–September 2026 domestic FX market review, pages 1 and 3. It checks the signed net against the printed balance. Other wording, image-only reports and arbitrary bulletin layouts require review.
- In /docs authorize with the bearer token. POST /api/v1/admin/imports with file, source_url and source_release_date. GET /api/v1/admin/imports/{key} using the returned digest. Review the entire batch, source, units, period and coverage. POST /api/v1/admin/imports/{key}/approve to transact. Identical approvals insert zero rows. Later official release dates take precedence, with import sequence resolving ties. Legacy observations have null release dates where not independently established. Missing rows never delete earlier releases.
- To poll selected reviewed URLs set RELEASES to a JSON array of objects with url and date, then run python -m backend.jobs stage. URLs must be CBU HTTPS links and date is the actual release date. Do not use the download date. The job queues the changes without publishing. The separate monitor.py continues checking source documents.
- Review data source https://cbu.uz/upload/iblock/714/g0ht1xb5pejb0qpqkm0cplu8wvoufmtc/1.-Ichki-valyuta-bozori-9-oylik.pdf. Figures in billions are rounded. The USD 15.2 billion published total differs from the USD 15.17 billion sum of monthly labels. Do not sum across frequencies or aggregate and component rows.

## Endpoint examples

See responses.json for real test responses and openapi.json for all parameter types. All paths below use /api/v1.

| GET path | Interpretation |
|---|---|
| /flows/summary?timeframe=nine_months&currency=UZS | Last matching published period. Both directions and net where available |
| /flows/timeseries?start=2026-01-01&direction=inflow | Monthly CBU series by period start |
| /flows/timeseries?series=WDI&timeframe=annual | Annual World Bank series |
| /flows/summary?timeframe=halfyear&channel_type=P2P | Reported percentage, with amount null if unavailable |
| /corridors/ranking?timeframe=halfyear&period=2025-01-01&direction=inflow | Countries with published figures. EU aggregates excluded |
| /benchmarks/fees?corridor=KR&currency=KRW&send_amount_usd=500 | Historical quotes sorted newest first |
| /fx | Latest official observation per currency |

CBU cross-border transfers and WDI personal remittances use distinct definitions. The latter includes employee compensation. Neither is automatically a BPM6 personal-transfer credit or debit. Preserve their source classifications. Incoming and outgoing amounts are positive magnitudes from Uzbekistan's perspective. Net is inflow less outflow for identical period, geography, channel and series. Missing sides yield null. YoY compares the same period one year earlier. No annualization, interpolation or invented zeroes. Annual WDI starts in 2005. The first 1995–2004 cells remain empty in site/annual-coverage.csv.

fx_supply_share is 100 × gross transfers / domestic FX supply excluding CBU operations for the same period. For 9M 2026 this compares 15.2 with 43.8 billion USD. It is a scale comparison, not an observed conversion share. FX conversions use the latest common official fixing on or before period end within four calendar days. This is an illustrative valuation, not a transaction-weighted BPM6 conversion. Null indicates no qualifying fixing.

## Quotes and scheduling

Set QUOTE_URLS to a JSON list of approved, public HTTPS feeds that return arrays in this format. Never embed credentials in URLs. Example for testing only:

    [{"corridor":"US","provider":"Synthetic","currency_code":"USD","send_amount_usd":200,"flat_fee_usd":2,"quoted_uzs":11702.9682,"captured_at":"2026-09-30T12:00:00Z"}]

Run python -m backend.jobs fees. Each feed should quote both 200 and 500 USD equivalents for RU/RUB, KZ/KZT, KR/KRW, US/USD, GB/GBP, TR/TRY and individual euro-area senders such as DE/EUR. Use the provider's offered UZS per source unit before explicit fees. Enter all explicit charges as their USD equivalent. Spread is 100 × (1 − quote / reference). Total cost adds 100 × explicit charges / principal. Missing quotes stay empty. No provider feed is provisioned. This collector polls normalized JSON. Provider-specific authentication and website adapters are outside this release. For historical checks see The World Bank, Remittance Prices Worldwide, available at https://remittanceprices.worldbank.org. These historical benchmarks are not live quotes.

GitHub Actions remit-etl.yml is disabled by default. Configure a restricted REMIT_DATABASE_URL secret accessible from the runner, REMIT_ETL_ENABLED=true, and optional REMIT_RELEASES and REMIT_QUOTE_URLS repository variables. Scheduled 03:15 UTC, 08:15 Tashkent. If the database is private, use a runner within the private network. Do not expose the database publicly. Failed jobs surface in Actions.

## Fly.io

The optional fly.backend.toml uses 512 MB provisionally. It requires an existing persistent PostgreSQL database. Set DATABASE_URL, optional TIMESCALE and ADMIN_TOKEN as Fly secrets. Deploy from the project root with fly deploy --config fly.backend.toml --remote-only --ha=false. This would replace the static container for the configured app. Disable the old automatic static deploy before switching. Validate database backups, restricted roles, HTTPS, rate limits, upload body limits at the proxy and memory use before a public launch. Use a separate migration role in production. The example release command assumes initialization privileges. Database and compute charges may apply.
