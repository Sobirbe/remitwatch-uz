"""Open-data release: checksums match files, every column documented, no DOI claimed, workbook mirrors CSVs."""
import hashlib, json, sys, csv
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import open_data as od

site = od.ROOT / 'site'
cat = json.loads((site / 'open-data/catalog.json').read_text())
dd = json.loads((site / 'open-data/data-dictionary.json').read_text())
assert cat['doi'] is None and 'not registered' in cat['doi_status'] and 'not endorsed' in cat['endorsement']
assert cat['licence']['id'] == 'CC-BY-4.0' and [x['title'] for x in cat['terms']][:2] == ['Primary data source', 'Data reuse'] and 'not an official publication' in cat['terms'][4]['text']
assert cat['version'] == json.loads((site / 'audit/manifest.json').read_text())['version']
c = cat['rights_clarification']
assert c['status'] in ('drafted_not_sent', 'sent', 'answered') and (c['status'] == 'drafted_not_sent') == (c['sent_date'] is None)
for d in cat['datasets']:
    r = d['rights']
    assert r['own_work']['licence'] == 'CC-BY-4.0' and r['source_material'] and d['attribution']
    for m in r['source_material']:
        assert m['provider'] and m['basis']
        assert (m['licence'] == 'CC-BY-4.0') == (m['provider'] == 'World Bank')       # nothing but World Bank claims an open licence
        assert (m['clarification'] is not None) == (m['provider'] != 'World Bank')
n = 0
for d in cat['datasets']:
    assert d['licence_statement'] and d['identifier'].endswith('@' + cat['version_short'])
    for f in d['files']:
        p = site / f['path']
        assert hashlib.sha256(p.read_bytes()).hexdigest() == f['sha256'], f['path']
        if f['format'] == 'text/csv':
            n += 1
            assert list(dd[f['path']]) == f['columns'] and all(dd[f['path']].values()), f['path']
            assert f['rows'] == len(list(csv.reader(p.open()))) - 1
assert n >= 12
from openpyxl import load_workbook
wb = load_workbook(site / 'open-data/remitwatch-uz-data.xlsx', read_only=True)
assert wb.sheetnames[0] == 'README' and {'flows', 'country_inflows', 'observations', 'macro_indicators'} <= set(wb.sheetnames)
rows = list(wb['flows'].iter_rows(values_only=True))
src = list(csv.reader((site / 'flows.csv').open()))
assert len(rows) == len(src) and rows[1][0] == src[1][0] and rows[1][3] == float(src[1][3]) or rows[1][3] == int(src[1][3])
assert 'DOI' in (od.ROOT / 'CITATION.cff').read_text().upper() and 'doi:' not in (od.ROOT / 'CITATION.cff').read_text().lower()
# a "sent" request without a date, or an answer without a summary, must fail
import shutil
f = od.ROOT / 'data/licensing_clarification.json'; keep = f.read_text(); c0 = json.loads(keep)
try:
    f.write_text(json.dumps(dict(c0, status='sent'))); od.clarification(od.ROOT); raise SystemExit('sent without date accepted')
except AssertionError:
    pass
finally:
    f.write_text(keep)
# a new undocumented column must fail the build
try:
    od.DICT['flows.csv'].pop('usd_million'); od.build(site)
    raise SystemExit('undocumented column accepted')
except AssertionError:
    pass
print('open data tests OK')
