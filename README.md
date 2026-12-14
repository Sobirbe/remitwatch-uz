# RemitWatch UZ • September 2026 coverage

Open site/index.html locally. All data and interactive controls are embedded. Site exports include four September briefs and archived March 2026 briefs, a flow CSV, JSON and SQLite. Printed reports reflect the selected period. Origin and stress panels are fixed to H1 2025. They describe that historical period only. The 78% share is published by CBU. The stress test holds all other flows constant and uses USD 6.4 billion as its rounded base. No unique sender estimates, HHI or forecasts are supported by the incomplete country data.

## Evidence

See cbu.json for original links and fingerprints.json for SHA-256 checksums. CBU D chart 1 provides monthly 2023 data and the 2024 cross-check, C chart 1 supplies 2024 and confirms H1 2025, A figure 2.1.12 supplies 2025 and the original Q1 2026 vintage. B figure 2.1.9 lacks exact labels. Do not infer them from pixel heights. Rounded monthly figures need not sum to published annual totals. C page 2 and D page 3 contain rounded outward totals. The World Bank WDI API annual series in received.json and paid.json use current dollars converted to millions. Never splice these into the CBU series. Year-on-year and month-on-month growth use 100 × (current / previous − 1). Missing observations stay blank.

## Run

Python 3.11+ runs build.py with the standard library. Install playwright with pip and run python -m playwright install chromium then python test.py. Set CHROME to use a custom Chromium executable. Run python monitor.py separately to stage revisions, FX, and source pages. A failed check or revision exits nonzero. Examine review/status.json. The collector does not automatically parse new PDFs. Review new source definitions and data, extend cbu.json and update period-specific constraints, captions, tests and PDF names before releasing another period. Keep old reports. CI only deploys reviewed main pushes or manual main runs when enabled.

## Publish

Use an empty GitHub repository named remitwatch-uz. The included git bundle preserves the local commit if needed. On Windows with flyctl installed, run .\\deploy.ps1 from this extracted folder for first setup. It stops if the app name is already taken. Confirm organization and billing in Fly. For later releases run fly deploy --remote-only --ha=false from the app directory. Frankfurt is a provisional region. One shared CPU, 256 MB and zero minimum running machines, no volume. Charges may apply. GitHub Actions requires an app-scoped FLY_API_TOKEN secret and FLY_ENABLED variable set to true. Never commit credentials. No other app is targeted.

## Historical extension

CBU E slide 12 covers 2019–20. F slide 6 covers 2021–22. G slide 8 supplies January–September 2026 and revises March from 1335 to 1337 million USD. H supplies H1 2026 channel shares and rounded outflows. In annual-coverage.csv, 1995–2004 have no reported WDI values in the downloaded series. Missing dollar values are empty. The last column counts available CBU months. The January–September comparison column uses the same nine months each year. No annual extrapolation.
