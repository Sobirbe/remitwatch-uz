"""Phase 8: open-data release. Builds site/open-data/ (catalog, data dictionary, Excel workbook, JSON endpoints)
and the root CITATION.cff / .zenodo.json from the files the site already publishes.

The dataset version is the content hash of the audit manifest (stable for identical data). No DOI is claimed:
doi is null until a Zenodo (or other) record exists and its identifier is entered by the maintainer.
"""
import csv, hashlib, json, shutil
from datetime import datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SITE_URL = 'https://remitwatch-uz.fly.dev'
REPO = 'https://github.com/Sobirbe/remitwatch-uz'
TERMS = [
    ('Primary data source', 'Central Bank of the Republic of Uzbekistan (https://cbu.uz).'),
    ('Data reuse', 'Officially designated open datasets are reused and redistributed in accordance with the applicable open-data regulations and source-specific terms of the Republic of Uzbekistan.'),
    ('Data processing', 'RemitWatch UZ collects, harmonizes, validates and transforms publicly available statistical information. Derived indicators, visualizations, forecasts and analytical interpretations are independently produced by RemitWatch UZ.'),
    ('Attribution', 'Users reproducing or redistributing datasets obtained through this platform should acknowledge both the original data provider and RemitWatch UZ where applicable.'),
    ('Independence', 'RemitWatch UZ is not an official publication of the Central Bank of the Republic of Uzbekistan. Its analytical findings and forecasts do not necessarily represent the views of the Central Bank.'),
    ('Third-party rights', 'Original source materials remain subject to their respective terms of use. Redistribution through RemitWatch UZ does not supersede those terms.'),
    ('Disclaimer', 'Data may be subject to revisions by the original providers. RemitWatch UZ does not guarantee the completeness or uninterrupted availability of third-party data.'),
]
OWN_LICENCE = 'CC-BY-4.0'
CBU_NOTE = ('Source figures: Central Bank of Uzbekistan, reused under the platform data terms (see terms in catalog.json); original source terms continue to apply. '
            'RemitWatch UZ harmonisation, derived indicators and documentation: CC BY 4.0.')
WDI_NOTE = 'World Bank World Development Indicators, CC BY 4.0 (attribute the World Bank).'

COMMON = {
    'source': 'Source identifier: a letter code listed in the site source list, a World Bank indicator code, or a URL.',
    'source_url': 'Link to the document (and page) the value was taken from.',
    'unit': 'Unit of the value column.', 'is_aggregate': '1 if the row is a total or regional group, 0 for a single country.',
}
DICT = {
    'flows.csv': {'period': 'Month YYYY-MM, or year YYYY for annual rows.', 'series': 'CBU = cross-border transfers (CBU definition); WDI = World Bank balance-of-payments series; CBU_UZS_subset = UZS-denominated subset.',
                  'direction': 'in/out = CBU series; received/paid = World Bank series.', 'usd_million': 'Value in USD million.', **{k: COMMON[k] for k in ('source', 'source_url')}},
    'annual-coverage.csv': {'year': 'Calendar year.', 'WDI_received_USD_mn': 'World Bank received (BX.TRF.PWKR.CD.DT), USD million.', 'WDI_paid_USD_mn': 'World Bank paid (BM.TRF.PWKR.CD.DT), USD million.',
                            'CBU_12_month_inflows_USD_mn': 'Sum of 12 CBU monthly inflows, when all 12 exist.', 'CBU_Jan_Sep_inflows_USD_mn': 'Sum of CBU January-September inflows.',
                            'CBU_months_available': 'Number of CBU monthly values available for the year.', 'CBU_reported_in_USD_mn': 'CBU-reported annual inflow total.', 'CBU_reported_out_USD_mn': 'CBU-reported annual outflow total.',
                            'CBU_9M_reported_in_USD_mn': 'CBU-reported nine-month inflow.', 'CBU_9M_reported_out_USD_mn': 'CBU-reported nine-month outflow.'},
    'countries.csv': {'year': 'Calendar year.', 'period': 'annual, half (H1), annual_out, half_out, or q1_pct (share of the quarter, percent).', 'origin': 'Country or group code (ISO 3166 alpha-2 where available).',
                      'value': 'Reported value; blank values are not published, never zero.', **COMMON},
    'country-inflows.csv': {'year': 'Calendar year.', 'period': 'annual or half (H1).', 'country': 'Counterpart country or group code.', 'direction': 'in.', 'value': 'Reported value; absent rows are not published.', **COMMON},
    'country-outflows.csv': {'year': 'Calendar year.', 'period': 'annual, half, or annual partial.', 'country': 'Counterpart country or group code.', 'direction': 'out.', 'value': 'Reported value.', **COMMON},
    'audit/observations.csv': {'observation_id': 'Stable identifier of the observation.', 'indicator': 'Indicator family (monthly_inflows, corridor_in, corridor_out, corridor_share, wdi_BX, wdi_BM, historic_total_in/out).',
                               'period': 'Reference period.', 'dimension': 'Country code or UZB for national totals.', 'value': 'Observed value.', 'unit': 'Unit.', 'source_id': 'Source identifier.', 'source_url': 'Document link.',
                               'release_date': 'Publication date when known.', 'status': 'legacy_mapped, legacy_source_unconfirmed, rounded, derived, revised, unavailable, unspecified.',
                               'observation_updated_at': 'When the ledger last saw a change.', 'detail': 'Additional note.'},
    'audit/inventory.csv': {'indicator': 'Indicator name.', 'definition': 'What is measured.', 'unit': 'Unit.', 'frequency': 'Publication frequency.', 'geography': 'Coverage.', 'earliest_observation': 'First period held.',
                            'latest_observation': 'Latest period held.', 'observations': 'Observations held.', 'missing_observations': 'Expected but absent periods.', 'gap_class': 'Missing-data category.', 'gap_class_label': 'Readable gap category.',
                            'gap_note': 'Explanation.', 'expected_attention_after_days': 'Days after which a new release is expected.', 'latest_official_release_dates': 'Latest known publication dates.',
                            'last_successful_retrieval': 'Last successful automated retrieval.', 'source': 'Source name.', 'source_url': 'Source link.', 'transformation': 'Any transformation applied.',
                            'update_mechanism': 'How the series is updated.', 'revision_status': 'Revision state.', 'quality_status': 'Quality state.'},
}
FX_DAILY = {'date': 'Calendar day.', 'effective_date': 'Date of the official fixing in force (weekends and holidays carry the last rate).', 'uzs_per_*': 'UZS per unit of the currency (RUB, KZT etc. per their CBU nominal).'}
FX_MONTHLY = {'month': 'YYYY-MM.', 'average': 'Mean of daily rates in force.', 'month_end': 'Rate on the last day.', 'month_end_effective': 'Fixing date behind the month-end rate.', 'observations': 'Days observed.', 'expected_days': 'Days in month.', 'complete': 'True if all days observed.'}

# Rights per dataset. Report-derived CBU statistics (figures read from PDF reports, presentations and press
# materials) are tracked separately because their redistribution terms are the subject of a written clarification.
CBU_REPORT = dict(provider='Central Bank of Uzbekistan', material='statistics extracted from published reports and presentations', licence=None,
                  basis='maintainer-stated reuse terms (LICENSING.md); original source terms continue to apply', clarification='report_derived_statistics')
CBU_API = dict(provider='Central Bank of Uzbekistan', material='official exchange-rate publication', licence=None,
               basis='maintainer-stated reuse terms (LICENSING.md); not separately confirmed for this publication', clarification='report_derived_statistics')
WB = dict(provider='World Bank', material='World Development Indicators', licence='CC-BY-4.0', basis='World Bank open data terms', clarification=None)
OWN = dict(licence=OWN_LICENCE, applies_to='harmonisation, derived indicators, documentation')
RIGHTS = {
    'monthly-flows': dict(own_work=OWN, source_material=[dict(CBU_REPORT, rows='series CBU, CBU_UZS_subset'), dict(WB, rows='series WDI')]),
    'annual-coverage': dict(own_work=OWN, source_material=[dict(CBU_REPORT, columns='CBU_*'), dict(WB, columns='WDI_*')]),
    'country-corridors': dict(own_work=OWN, source_material=[CBU_REPORT]),
    'audit-ledger': dict(own_work=OWN, source_material=[CBU_REPORT, WB]),
    'exchange-rates': dict(own_work=OWN, source_material=[CBU_API]),
    'analytics': dict(own_work=dict(OWN, applies_to='model outputs and indicators'), source_material=[CBU_REPORT, WB]),
}
ATTRIBUTION = 'Source: Central Bank of Uzbekistan / World Bank; processed by RemitWatch UZ (https://remitwatch-uz.fly.dev/).'


def clarification(root):
    c = json.loads((root / 'data/licensing_clarification.json').read_text())
    assert c['status'] in ('drafted_not_sent', 'sent', 'answered'), c['status']
    assert c['status'] == 'drafted_not_sent' or c['sent_date'], 'a sent request needs its date'
    assert c['status'] != 'answered' or (c['response_date'] and c['response_summary']), 'an answer needs date and summary'
    return c


GROUPS = [
    ('monthly-flows', 'Monthly and annual cross-border flows', 'CBU monthly inflows and outflows with the World Bank annual series, one row per observation.', ['flows.csv'], 'CBU / World Bank', CBU_NOTE + ' World Bank rows: ' + WDI_NOTE),
    ('annual-coverage', 'Annual coverage and reconciliation', 'Annual totals from each source side by side; definitions differ and are not summed.', ['annual-coverage.csv'], 'CBU / World Bank', CBU_NOTE + ' ' + WDI_NOTE),
    ('country-corridors', 'Corridors by country', 'Inflows and outflows by counterpart country, annual and half-year, with source page per row.', ['country-inflows.csv', 'country-outflows.csv', 'countries.csv'], 'CBU', CBU_NOTE),
    ('audit-ledger', 'Observation ledger and indicator inventory', 'Every stored observation with status, plus coverage and gap classification per indicator.', ['audit/observations.csv', 'audit/inventory.csv'], 'RemitWatch UZ audit', 'Derived from the sources above; same terms apply.'),
]


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def table(path):
    with path.open(newline='') as f:
        rows = list(csv.reader(f))
    return rows[0], rows[1:]


def dictionary_for(rel):
    if rel in DICT:
        return DICT[rel]
    return FX_MONTHLY if rel.endswith('_monthly.csv') else FX_DAILY


def build(site=ROOT / 'site', version=None, data_through=None, root=ROOT):
    site = Path(site)
    out = site / 'open-data'
    out.mkdir(exist_ok=True)
    version = version or json.loads((site / 'audit/manifest.json').read_text())['version']
    short = version[:12]
    macro = json.loads((root / 'data/macro_indicators.json').read_text())
    # JSON endpoints: the analytical layers the page draws on.
    for name, src in [('early-warning.json', 'data/early_warning.json'), ('macro-indicators.json', 'data/macro_indicators.json'), ('forecast.json', 'data/forecast.json')]:
        shutil.copyfile(root / src, out / name)
    datasets = []
    for slug, title, desc, files, creator, licence in GROUPS:
        fl = [dict(path=f, url=f'{SITE_URL}/{f}', format='text/csv', sha256=sha(site / f), bytes=(site / f).stat().st_size,
                   rows=len(table(site / f)[1]), columns=table(site / f)[0]) for f in files]
        datasets.append(dict(id=slug, identifier=f'rw-uz:{slug}@{short}', title=title, description=desc, creator=creator, licence_statement=licence, rights=RIGHTS[slug], attribution=ATTRIBUTION, files=fl))
    fx = sorted((site / 'exchange-rates').glob('*.csv'))
    datasets.append(dict(id='exchange-rates', identifier=f'rw-uz:exchange-rates@{short}', title='Official CBU exchange rates (daily and monthly)',
                         description='Daily official rate with the effective fixing date, and monthly summaries, for USD, EUR, RUB, KZT, CNY, GBP, JPY, KRW, AED and TRY.',
                         creator='CBU', licence_statement=CBU_NOTE, rights=RIGHTS['exchange-rates'], attribution=ATTRIBUTION,
                         files=[dict(path='exchange-rates/' + p.name, url=f'{SITE_URL}/exchange-rates/{p.name}', format='text/csv', sha256=sha(p), bytes=p.stat().st_size,
                                     rows=len(table(p)[1]), columns=table(p)[0]) for p in fx]))
    datasets.append(dict(id='analytics', identifier=f'rw-uz:analytics@{short}', title='Early-warning, macro-context and forecast layers',
                         description='Machine-readable JSON behind the early-warning panel, the macroeconomic context table and the monthly projection. Model outputs, not observations.',
                         creator='RemitWatch UZ', rights=RIGHTS['analytics'], attribution=ATTRIBUTION, licence_statement='Model outputs derived from the sources above; macro ratios use World Bank data (' + WDI_NOTE + ').',
                         files=[dict(path=f'open-data/{n}', url=f'{SITE_URL}/open-data/{n}', format='application/json', sha256=sha(out / n), bytes=(out / n).stat().st_size)
                                for n in ('early-warning.json', 'macro-indicators.json', 'forecast.json')]))
    # Data dictionary
    dd = {}
    for d in datasets:
        for f in d['files']:
            if f['format'] == 'text/csv':
                doc = dictionary_for(f['path'])
                for c in f['columns']:
                    key = c if c in doc else ('uzs_per_*' if c.startswith('uzs_per_') else None)
                    assert key, f"undocumented column {c} in {f['path']}"
                dd[f['path']] = {c: doc.get(c) or doc['uzs_per_*'] for c in f['columns']}
    (out / 'data-dictionary.json').write_text(json.dumps(dd, ensure_ascii=False, indent=1) + '\n')
    cite = f'RemitWatch UZ (Shukurov, S.). Remittance observatory for Uzbekistan, dataset version {short}. {SITE_URL}/ (accessed YYYY-MM-DD).'
    catalog = dict(schema_version=1, name='RemitWatch UZ open data', url=f'{SITE_URL}/open-data/', version=version, version_short=short,
                   data_through=data_through, doi=None, doi_status='not registered; no DOI is claimed until a record exists',
                   creator=dict(name='Shukurov Sobir Mamasolievich', orcid='https://orcid.org/0000-0002-2561-3589', affiliation='Institute for Macroeconomic and Regional Studies, Uzbekistan'),
                   endorsement='Independent research platform; not endorsed by the Central Bank of Uzbekistan or any other institution.',
                   licence=dict(id=OWN_LICENCE, url='https://creativecommons.org/licenses/by/4.0/', applies_to='RemitWatch UZ own work: harmonised tables, derived indicators, forecasts, documentation and code. Does not relicense third-party source materials.'),
                   terms=[dict(title=t, text=x) for t, x in TERMS],
                   rights_clarification=clarification(root), suggested_citation=cite, data_dictionary=f'{SITE_URL}/open-data/data-dictionary.json',
                   revision_history=f'{SITE_URL}/audit/revisions.json', reproduce=f'{REPO}#readme', datasets=datasets)
    (out / 'catalog.json').write_text(json.dumps(catalog, ensure_ascii=False, indent=1) + '\n')
    workbook(site, out, catalog, dd, macro)
    page(out, catalog)
    root_files(root, catalog)
    return catalog


def number(c):
    try:
        v = float(c)
    except ValueError:
        return c
    if c[:1] == '0' and len(c) > 1 and c[1] != '.':      # keep codes such as 01 as text
        return c
    return int(v) if v.is_integer() and '.' not in c else v


def rights_line(d):
    parts = [f"own work {d['rights']['own_work']['licence']}"]
    for m in d['rights']['source_material']:
        parts.append(f"{m['provider']} {m['material']}: " + (m['licence'] + ' (confirmed)' if m['licence'] else 'terms per source; written clarification ' + ('pending' if m['clarification'] else 'n/a')))
    return '; '.join(parts)


def page(out, catalog):
    import html
    rows = ''.join(f"<tr><td><b>{html.escape(d['title'])}</b><br><small>{html.escape(d['description'])}</small><br><small>{html.escape(d['licence_statement'])}</small><br><small><b>Rights:</b> {html.escape(rights_line(d))}</small></td><td>"
                   + '<br>'.join(f"<a href='{html.escape('../' + f['path'])}'>{html.escape(f['path'])}</a> <small>{f.get('rows', '')} rows · sha256 {f['sha256'][:12]}</small>" for f in d['files']) + '</td></tr>' for d in catalog['datasets'])
    terms = ''.join(f"<p><b>{html.escape(t['title'])}.</b> {html.escape(t['text'])}</p>" for t in catalog['terms'])
    (out / 'index.html').write_text(f'''<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width,initial-scale=1"><title>RemitWatch UZ open data</title>
<style>body{{font:16px/1.5 system-ui,sans-serif;margin:0;padding:24px 4vw;color:#16233a}}table{{border-collapse:collapse;width:100%}}td{{border-top:1px solid #ccd;padding:10px;vertical-align:top}}small{{color:#4a566b}}code{{background:#eef;padding:1px 4px}}</style>
<h1>RemitWatch UZ open data</h1><p>Version <code>{catalog['version_short']}</code> · data through {catalog['data_through']} · DOI: not registered. {html.escape(catalog['endorsement'])}</p>
<p><a href='remitwatch-uz-data.xlsx'>Excel workbook (all tables)</a> · <a href='catalog.json'>catalog.json</a> · <a href='data-dictionary.json'>data dictionary</a> · <a href='../audit/revisions.json'>revision history</a> · <a href='../audit/'>audit</a></p>
<p><b>Licence:</b> RemitWatch UZ own work is released under <a href='https://creativecommons.org/licenses/by/4.0/'>CC BY 4.0</a>; third-party source materials keep their own terms.</p>{terms}<p><b>Clarification of report-derived statistics:</b> status <code>{catalog['rights_clarification']['status']}</code>. {html.escape(catalog['rights_clarification']['note'])}</p><p><b>Suggested citation:</b> {html.escape(catalog['suggested_citation'])}</p>
<p><b>Definitions:</b> CBU cross-border transfers and World Bank balance-of-payments remittances differ and are never summed. A blank value means not published, not zero. Model outputs (early warning, forecast) are labelled as such.</p>
<table>{rows}</table>''')


def workbook(site, out, catalog, dd, macro):
    from openpyxl import Workbook
    from openpyxl.styles import Font
    wb = Workbook(); ws = wb.active; ws.title = 'README'
    for r in [['RemitWatch UZ open data'], ['Dataset version', catalog['version']], ['Data through', catalog['data_through']], ['DOI', 'not registered'],
              ['Citation', catalog['suggested_citation']], ['Endorsement', catalog['endorsement']], ['Licence', 'RemitWatch UZ own work: CC BY 4.0. World Bank data: CC BY 4.0. Report-derived CBU statistics: source terms apply; written clarification ' + catalog['rights_clarification']['status'].replace('_', ' ') + '. See catalog.json (rights per dataset).'],
              ['Definitions', 'CBU cross-border transfers and World Bank balance-of-payments remittances differ; they are never summed. Blank means not published, not zero.'],
              ['Sheets', 'one per CSV, named after the file; macro_indicators is the flattened context table; see data-dictionary.json for columns.']]:
        ws.append(r)
    ws['A1'].font = Font(bold=True)
    ws.column_dimensions['A'].width = 18; ws.column_dimensions['B'].width = 110
    seen = set()
    for d in catalog['datasets']:
        for f in d['files']:
            if f['format'] != 'text/csv' or f['path'].startswith('exchange-rates/'):
                continue
            name = Path(f['path']).stem.replace('-', '_')[:31]
            assert name not in seen; seen.add(name)
            head, rows = table(site / f['path'])
            sh = wb.create_sheet(name); sh.append(head)
            for row in rows:
                sh.append([number(c) for c in row])
            for c in sh[1]: c.font = Font(bold=True)
            sh.freeze_panes = 'A2'
    sh = wb.create_sheet('macro_indicators'); sh.append(['indicator', 'unit', 'source', 'period', 'value'])
    for i in macro['indicators']:
        for k, v in i['series'].items():
            sh.append([i['id'], i['unit'], i['source'], k, v])
    for c in sh[1]: c.font = Font(bold=True)
    wb.properties.creator = 'RemitWatch UZ'
    wb.properties.created = wb.properties.modified = datetime(2000, 1, 1)   # fixed: identical data gives an identical file
    wb.save(out / 'remitwatch-uz-data.xlsx')


def root_files(root, catalog):
    c = catalog['creator']
    (root / 'CITATION.cff').write_text(f"""cff-version: 1.2.0
message: "If you use this data, please cite it as below. No DOI has been registered yet."
title: "RemitWatch UZ: remittance observatory for Uzbekistan"
version: "{catalog['version_short']}"
type: dataset
license: CC-BY-4.0
url: "{SITE_URL}/"
repository-code: "{REPO}"
authors:
  - family-names: "Shukurov"
    given-names: "Sobir Mamasolievich"
    orcid: "{c['orcid']}"
    affiliation: "{c['affiliation']}"
""")
    (root / '.zenodo.json').write_text(json.dumps(dict(
        title='RemitWatch UZ: remittance observatory for Uzbekistan', upload_type='dataset', license='cc-by-4.0', version=catalog['version_short'],
        creators=[dict(name='Shukurov, Sobir Mamasolievich', affiliation=c['affiliation'], orcid='0000-0002-2561-3589')],
        description='Auditable remittance statistics for Uzbekistan (CBU, World Bank) with source links, revision ledger, early-warning and macro-context layers. Independent platform; not endorsed by any institution.',
        related_identifiers=[dict(identifier=SITE_URL + '/open-data/', relation='isDescribedBy', scheme='url')],
        notes='Metadata prepared for a Zenodo deposit; no DOI exists until the maintainer publishes the record.'), indent=1, ensure_ascii=False) + '\n')


if __name__ == '__main__':
    d = json.load(open(ROOT / 'site/data.json'))
    m = d['months']; k = len(m) - 1; s = d['start']
    last = f"{int(s[:4]) + (int(s[5:]) - 1 + k) // 12}-{(int(s[5:]) - 1 + k) % 12 + 1:02d}"
    cat = build(data_through=last)
    print('open data', cat['version_short'], len(cat['datasets']), 'datasets')
