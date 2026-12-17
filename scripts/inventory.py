"""Data inventory (Phase 3, section 6.1). Offline, deterministic, derived from repository files.

Builds one record per indicator from audit.coverage() plus a curated registry of
definitions. It never contacts a source and never infers that a gap is a technical
failure: every gap carries one of six explicit classes, and where the class cannot
be established without the source it is labelled `undetermined_offline`.
"""
import csv, json, sys
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import ROOT, coverage, observations, end_date  # noqa: E402

CLASSES = {
    'should_exist': 'Missing data that should exist',
    'not_yet_published': 'Not yet officially published',
    'never_published': 'Never collected or published by the source',
    'retrieval_failure': 'Unavailable because of a technical retrieval failure',
    'excluded': 'Excluded because of methodological incompatibility',
    'provisional': 'Provisional or revised observation',
    'undetermined_offline': 'Cannot be classified without querying the source',
}
CBU = 'https://cbu.uz/'
FXAPI = 'https://cbu.uz/uz/arkhiv-kursov-valyut/json/'
WB = 'https://api.worldbank.org/v2/country/UZB/indicator/'

# label -> (definition, frequency, geography, source, source_url, transformation, update mechanism)
REGISTRY = {
    'CBU monthly inflows': ('Cross-border personal money transfers received through the CBU-reported transfer systems and banks; not BPM6 personal remittances',
        'monthly', 'Uzbekistan (national)', 'Central Bank of Uzbekistan presentations/bulletins', CBU, 'None: USD million as published, transcribed per period with page reference', 'scripts/cbu_watch.py daily; publishes only verified values'),
    'CBU reported outflows': ('Cross-border transfers sent abroad, cumulative period totals rounded to USD 100m', 'quarterly/half-year/9M', 'Uzbekistan (national)', 'CBU payment-system bulletins', CBU, 'None', 'scripts/cbu_quarterly.py weekly; editorial extraction'),
    'CBU reported inflows': ('Cumulative period totals of cross-border transfers received, rounded to USD 100m; used to reconcile monthly series', 'quarterly/half-year/9M', 'Uzbekistan (national)', 'CBU payment-system bulletins', CBU, 'None', 'scripts/cbu_quarterly.py weekly'),
    'Country inflows (amounts)': ('Bilateral inward transfers by sending country, annual and first-half periods', 'annual/half-year', 'Country of origin', 'CBU BoP/transfer publications (sources T,U,V,W,S,D,C,K,J)', CBU, 'None; aggregates flagged is_aggregate', 'Editorial extraction from new bulletins'),
    'Country outflows (amounts)': ('Bilateral outward transfers by destination country, annual and first-half periods', 'annual/half-year', 'Country of destination', 'CBU BoP/transfer publications', CBU, 'None', 'scripts/cbu_outflow_countries.py watches for new tables'),
    'Reported Q1 corridor percentage shares': ('Percentage shares of corridors in Q1 inflows as published', 'annual (Q1)', 'Country of origin', 'CBU publications (source L)', CBU, 'None', 'Editorial extraction'),
    'World Bank received': ('Personal remittances received, BX.TRF.PWKR.CD.DT (BPM6 definition)', 'annual', 'Uzbekistan', 'World Bank WDI', WB + 'BX.TRF.PWKR.CD.DT', 'USD to USD million', 'monitor.py compares API values to received.json'),
    'World Bank paid': ('Personal remittances paid, BM.TRF.PWKR.CD.DT (BPM6 definition)', 'annual', 'Uzbekistan', 'World Bank WDI', WB + 'BM.TRF.PWKR.CD.DT', 'USD to USD million', 'monitor.py compares API values to paid.json'),
    'Transfer channel shares': ('Share of transfer value by channel (bank/payment systems/other) as published', 'half-year', 'Uzbekistan', 'CBU publications', CBU, 'None', 'Editorial extraction'),
}


def months_between(a, b):
    ya, ma = int(a[:4]), int(a[5:7]); yb, mb = int(b[:4]), int(b[5:7])
    return (yb - ya) * 12 + mb - ma + 1


def classify(group, today):
    """Return (class, explanation, missing_count). Conservative: never asserts a technical failure."""
    label, check = group['label'], group['check']
    first, latest = group['first_period'], group['latest_period']
    if check == 'fx':
        # Calendar days are carried forward from the last official fixing (effective_date kept).
        return None, 'No calendar gaps; non-fixing days carry the last official rate with the effective date preserved', group.get('missing_calendar_days', 0)
    known_missing = None
    if check == 'monthly' and first and latest:
        missing = months_between(first, latest) - group['periods']
        if missing:
            return 'should_exist', f'{missing} month(s) absent inside the published range', missing
        known_missing = 0
    if group['attention_after_days'] is None:
        return None, 'Closed historical archive; no continuing publication expected (not a gap)', 0
    age = (today - date.fromisoformat(group['end_date'])).days if group['end_date'] else None
    if age is not None and age <= group['attention_after_days']:
        return None, f'Latest period ended {age} days ago, within the {group["attention_after_days"]}-day expected publication lag', known_missing if known_missing is not None else 0
    return 'undetermined_offline', f'Latest period ended {age} days ago, beyond the {group["attention_after_days"]}-day monitoring threshold: either not yet published or not yet retrieved; requires a source check', known_missing


def build(root=ROOT, today=None):
    today = today or datetime.now(timezone.utc).date()
    rows = observations(root)
    groups = coverage(rows, root)
    items = []
    for g in groups:
        cls, note, missing = classify(g, today)
        reg = REGISTRY.get(g['label'])
        if g['check'] == 'fx':
            code = g['label'].split(': ')[1]
            reg = ('Official CBU exchange rate, UZS per currency unit (raw quoted rate and nominal kept; adjusted_rate = quoted/nominal)', 'daily (calendar-filled)', 'Uzbekistan', 'Central Bank of Uzbekistan', FXAPI, 'adjusted_rate = quoted_rate / nominal', 'scripts/fx_history_sync.py daily, incremental')
        items.append(dict(
            indicator=g['label'], definition=reg[0] if reg else None, unit=g['unit'], frequency=reg[1] if reg else g['check'],
            geography=reg[2] if reg else None, earliest_observation=g['first_period'], latest_observation=g['latest_period'],
            observations=g['observations'], missing_observations=missing, gap_class=cls,
            gap_class_label=CLASSES.get(cls), gap_note=note, expected_attention_after_days=g['attention_after_days'],
            latest_official_release_dates=g['latest_release_dates'] or None,
            last_successful_retrieval=None,  # recorded per job in audit/health.json, not per indicator
            source=reg[3] if reg else None, source_url=reg[4] if reg else None,
            transformation=reg[5] if reg else None, update_mechanism=reg[6] if reg else None,
            revision_status='unspecified' if g['check'] != 'fx' else 'n/a (official fixing)',
            quality_status='attention' if cls in ('should_exist', 'undetermined_offline') else 'ok'))
    return dict(schema_version=1, generated_on=today.isoformat(), classes=CLASSES, items=items)


def write(directory, root=ROOT, today=None):
    """Write inventory.json/.csv into `directory` (the build's audit folder)."""
    data = build(root, today)
    directory = Path(directory)
    (directory / 'inventory.json').write_text(json.dumps(data, indent=1, ensure_ascii=False) + '\n', encoding='utf-8')
    with (directory / 'inventory.csv').open('w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(data['items'][0]), lineterminator='\n')
        w.writeheader()
        for r in data['items']:
            w.writerow({k: (json.dumps(v) if isinstance(v, list) else v) for k, v in r.items()})
    return data


if __name__ == '__main__':
    d = build()
    for r in d['items']:
        if r['quality_status'] != 'ok':
            print(r['indicator'], '|', r['gap_class'], '|', r['gap_note'])
    print(len(d['items']), 'indicators (use audit.publish to write files)')
