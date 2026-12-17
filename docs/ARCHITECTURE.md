# Technical architecture

**Static site, generated.** `build.py` combines `template.html`, `explorer.js`, `overview.js`, `analysis.js` and the data files into `site/` (HTML, `data.json`, SQLite, CSV, PDF reports, audit and open-data folders). The site is served by nginx in a container on Fly.io (region fra, one machine minimum, HTTPS enforced). There is no runtime database or server-side code for the public site.

```
CBU / World Bank  ->  retrieval scripts (scripts/*.py, monitor.py)  ->  data/ , cbu.json, research.json
                                                                   ->  audit ledger (scripts/audit.py)
                                  build.py  ->  site/  ->  Docker + nginx  ->  Fly.io
                                  forecast.py, country_forecast.py, early_warning.py, macro_indicators.py, open_data.py (called by build)
```

## Components

| Component | Role |
|---|---|
| `scripts/update_data.py`, `cbu_watch.py`, `cbu_quarterly.py`, `cbu_outflow_countries.py`, `history_sync.py`, `ticker.py`, `fx_*.py`, `rub_sync.py` | Retrieval and extraction, with validation checks that stop on implausible input |
| `scripts/audit.py`, `inventory.py`, `coverage_checks.py` | Observation ledger, manifest and checksums, coverage register, gap classification |
| `scripts/forecast.py`, `country_forecast.py`, `early_warning.py`, `macro_indicators.py` | Analytical layers (deterministic given data) |
| `scripts/open_data.py` | Catalogue, dictionary, workbook, citation metadata |
| `.github/workflows/` | `site.yml` (test, build, browser test, deploy on push to `main`); `update-data.yml` (scheduled refresh jobs); `remit-etl.yml` (optional database pipeline, disabled) |
| `backend/` | Optional database and API prototype (not used by the public site) |

## Data flow and safety

Scheduled jobs commit refreshed data to `main`; each commit is rebuilt and tested before deployment. Source checks never overwrite a good snapshot with a failed fetch. Secrets (deploy token) live in repository secrets, never in files. The build is reproducible from the repository; the dataset version identifies exactly what a build contained.

## Operating constraints

Python 3.12 with numpy, scipy and openpyxl for the build; Playwright with Chromium for the browser tests. Sources are fetched over HTTPS from cbu.uz and api.worldbank.org.
