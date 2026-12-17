"""Post-deploy smoke test (HTTP only, read-only). usage: python scripts/smoke.py https://remitwatch-uz.fly.dev
Exit code 1 on any failure; the failures name what to roll back."""
import hashlib, json, re, sys, urllib.error, urllib.request
base = sys.argv[1].rstrip('/') if len(sys.argv) > 1 else 'http://127.0.0.1:8000'
routes = [r for r in json.load(open('routes.json'))['routes']]
fails = []
def get(path, follow=True):
    class NoRedirect(urllib.request.HTTPRedirectHandler):
        def redirect_request(self, *a, **k): return None
    op = urllib.request.build_opener() if follow else urllib.request.build_opener(NoRedirect)
    try:
        r = op.open(base + path, timeout=30); return r.status, r.read(), r.headers
    except urllib.error.HTTPError as e: return e.code, b'', e.headers
def check(ok, msg):
    if not ok: fails.append(msg); print('FAIL', msg)
shell = None
for r in routes:
    s, body, h = get(r['path'] + '?lang=EN'); check(s == 200 and b'<main id=app' in body, f"route {r['path']} -> {s}")
    if r['path'] == '/': shell = body.decode('utf-8', 'replace')
for r in routes:
    if r['path'] != '/':
        s, body, _ = get(r['path']); check(s == 200 and body == get('/')[1], f"{r['path']} is not the app shell")
s, _, h = get('/exchange-rates/index.html', follow=False); check(s == 301, f'/exchange-rates/index.html should redirect, got {s}')
mods = re.findall(r'js/[a-z]+\.[0-9a-f]{10}\.js', shell or '')
check(len(set(mods)) == 4, f'expected 4 module files in the shell, found {sorted(set(mods))}')
for m in set(mods):
    s, body, h = get('/' + m); check(s == 200 and 'immutable' in (h.get('Cache-Control') or ''), f'{m}: {s} {h.get("Cache-Control")}')
s, body, _ = get('/data.json'); data = json.loads(body) if s == 200 else {}; check(s == 200, 'data.json')
s, body, _ = get('/open-data.json'); man = json.loads(body) if s == 200 else {}; check(s == 200, 'open-data.json')
check(man.get('version') == data.get('audit', {}).get('version'), 'open-data version != data.json audit version')
bad = 0
for g in man.get('groups', []):
    for f in g['files']:
        s, body, _ = get('/' + f['path'])
        if s != 200 or len(body) != f['bytes'] or hashlib.sha256(body).hexdigest() != f['sha256']: bad += 1; print('FAIL file', f['path'], s)
check(bad == 0, f'{bad} open-data files differ from the manifest')
s, body, _ = get('/open-data/index.html'); check(s == 200 and b'<main id=app' not in body and b'open data' in body.lower(), 'static release catalogue page /open-data/index.html')
s, body, _ = get('/open-data/catalog.json'); check(s == 200 and json.loads(body).get('licence', {}).get('id'), 'open-data/catalog.json')
s, body, _ = get('/exchange-rates/archive.json'); check(s == 200 and len(body) > 100000, 'FX archive.json')
s, body, _ = get('/sitemap.xml'); check(s == 200 and all(r['path'].encode() in body for r in routes if r['path'] != '/'), 'sitemap lacks routes')
if data:
    last = data['months'].__len__() - 1; period = '%d-%02d' % (2019 + last // 12, last % 12 + 1)
    s, _, _ = get(f'/reports/remitwatch-{period}-EN.pdf'); check(s == 200, f'latest report PDF {period}')
print('SMOKE OK' if not fails else f'SMOKE FAILED ({len(fails)})', base)
sys.exit(1 if fails else 0)
