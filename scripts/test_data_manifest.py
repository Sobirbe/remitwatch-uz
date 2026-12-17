"""Open-data manifest (site/open-data.json) integrity: every listed file exists with the recorded size and SHA-256; nothing public is unlisted."""
import hashlib, json
from pathlib import Path

site = Path('site')
man = json.loads((site / 'open-data.json').read_text(encoding='utf-8'))
data = json.loads((site / 'data.json').read_text(encoding='utf-8'))
assert man['version'] == data['audit']['version'], 'manifest version differs from data.json audit version'
listed = {}
for g in man['groups']:
    assert g['files'] and g['title'].count('|') == 3 and g['desc'].count('|') == 3, g['id']
    for f in g['files']:
        assert f['path'] not in listed, ('duplicate', f['path'])
        path = site / f['path']
        raw = path.read_bytes()
        assert len(raw) == f['bytes'] and hashlib.sha256(raw).hexdigest() == f['sha256'], f['path']
        listed[f['path']] = g['id']
assert {g['id'] for g in man['groups']} == {'core', 'countries', 'fx', 'audit', 'reports', 'release'}
for pattern in ('country/*.csv', 'exchange-rates/*.csv', 'exchange-rates/archive.json', 'audit/*', 'open-data/*', 'reports/*.pdf', '20*.pdf', 'data.json', 'data.sqlite', 'flows.csv'):
    for path in site.glob(pattern):
        if path.is_file():
            assert path.relative_to(site).as_posix() in listed, ('not in manifest', path)
print('Open-data manifest OK:', len(listed), 'files')
