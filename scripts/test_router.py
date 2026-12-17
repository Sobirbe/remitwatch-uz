"""Router / shared-shell tests (Phase 2). Run after build.py. CHROME env = browser path (default system Chrome)."""
import json, os, re, sys, time
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

ROUTES = json.loads(Path('routes.json').read_text())
R = {r['id']: r for r in ROUTES['routes']}
nav_ms = {}

# Drift guards: nginx.conf knows every shell route; every #app child is owned by some route.
nginx = Path('nginx.conf').read_text()
for r in ROUTES['routes']:
    slug = r['path'].strip('/')
    if slug and not r.get('standalone'):
        assert slug in nginx, ('nginx.conf missing route', slug)

srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
with sync_playwright() as p:
    exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    pg = b.new_page(viewport={'width': 1280, 'height': 800})
    errors = []
    pg.on('pageerror', lambda e: errors.append(str(e)))
    pg.on('console', lambda m: errors.append(m.text) if m.type == 'error' and 'Failed to load resource' not in m.text else None)
    pg.on('response', lambda r: errors.append('%d %s' % (r.status, r.url)) if r.status >= 400 else None)

    def visible_sections(): return pg.evaluate("[...document.querySelectorAll('#app>*')].filter(e=>!e.hidden).map(e=>e.id||e.className)")
    def nav_hrefs(): return pg.eval_on_selector_all('#tabs a', 'a=>a.map(x=>x.getAttribute("href"))')
    def path(): return pg.evaluate('location.pathname')

    # 1. Overview shell: header/nav/ticker/lang persistent, 8 nav links, only overview sections shown.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#tabs a')
    assert len(nav_hrefs()) == len(ROUTES['routes']) == 8, nav_hrefs()
    assert pg.is_visible('#macroBar') and pg.is_visible('#langPicker') and pg.is_visible('.brand')
    assert 'trend' not in visible_sections() and 'countries' not in visible_sections() and 'hero' in visible_sections()
    # every #app child belongs to at least one route
    pg.evaluate("document.querySelectorAll('#app>*').forEach(e=>e.hidden=false)")
    owned = pg.evaluate("ROUTES.flatMap(r=>r.sections||[])")
    orphans = pg.evaluate("sel=>[...document.querySelectorAll('#app>*')].filter(e=>!sel.some(s=>e.matches(s))).map(e=>e.outerHTML.slice(0,60))", owned)
    assert not orphans, orphans
    pg.reload(); pg.wait_for_selector('#tabs a')

    # 2. Client-side navigation: no document reload, persistent header node, pushState URL.
    pg.evaluate("window.__marker=1;document.querySelector('header').__m=1")
    for rid in ('remittances', 'corridors', 'forecasts', 'reports', 'open-data', 'methodology'):
        t0 = time.time()
        pg.click('#tabs a[href^="%s"]' % R[rid]['path'])
        pg.wait_for_function("sel=>[...document.querySelectorAll('#app>*')].some(e=>!e.hidden&&e.matches(sel))", arg=R[rid]['sections'][0])
        nav_ms[rid] = round((time.time() - t0) * 1000)
        assert path() == R[rid]['path'], (rid, path())
        assert pg.evaluate("window.__marker===1&&document.querySelector('header').__m===1"), rid + ': full reload happened'
        assert pg.get_attribute('#tabs a[aria-current="page"]', 'href').startswith(R[rid]['path'])
        assert 'lang=EN' in pg.evaluate('location.search')
        assert pg.evaluate("document.querySelector('link[rel=canonical]').href").endswith(R[rid]['path'])
        assert not any(s in visible_sections() for s in ('hero',)), rid
    assert 'sources' in visible_sections()
    assert pg.evaluate("document.getElementById('dataGuide').open"), 'methodology focus panel closed'

    # 3. Back / forward.
    pg.go_back(); assert path() == '/open-data/'
    pg.go_back(); assert path() == '/reports/' and 'warnings' in visible_sections()
    pg.go_forward(); assert path() == '/open-data/'
    assert pg.evaluate('window.__marker===1'), 'history navigation reloaded the document'

    # 4. Direct deep link to a route (nginx-style fallback) and exchange-rates stays a real page.
    pg.goto(base + '/corridors/?lang=RU'); pg.wait_for_selector('#countries')
    assert visible_sections() == ['countries'] and pg.evaluate('document.documentElement.lang') == 'ru'
    assert pg.evaluate("document.title").startswith('Коридоры')
    pg.goto(base + '/exchange-rates/?lang=EN'); assert pg.is_visible('main') and path() == '/exchange-rates/'

    # 5. Legacy hash URLs land on the owning route.
    for h, rid in (('trend', 'remittances'), ('countries', 'corridors'), ('archive', 'reports'), ('history', 'forecasts'), ('sources', 'open-data'), ('dataGuide', 'methodology')):
        pg.goto(base + '/?lang=EN#' + h); pg.wait_for_selector('#tabs a')
        assert path() == R[rid]['path'] and pg.evaluate('location.hash') == '#' + h, (h, path())
        assert pg.evaluate("h=>{const e=document.getElementById(h);return !!e&&e.offsetParent!==null}", h), h

    # 6. Language persists across routes, links carry it.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#tabs a')
    pg.click('#langPicker button'); pg.click('#langPicker li[data-lang="RU"]')
    pg.wait_for_function("document.documentElement.lang==='ru'")
    assert all('lang=RU' in h for h in nav_hrefs()) and 'lang=RU' in pg.evaluate('location.search')
    pg.click('#tabs a[href^="/remittances/"]'); pg.wait_for_selector('#trend')
    assert 'lang=RU' in pg.evaluate('location.search') and pg.evaluate('document.documentElement.lang') == 'ru'

    # 7. Selected period persists across routes and reload.
    pg.goto(base + '/?lang=EN'); pg.wait_for_selector('#period')
    first = pg.evaluate("document.querySelectorAll('#period option')[3].value")
    pg.select_option('#period', first); pg.wait_for_function("location.search.includes('period=')")
    want = pg.evaluate("new URLSearchParams(location.search).get('period')")
    pg.click('#tabs a[href^="/corridors/"]'); pg.wait_for_selector('#countries')
    assert pg.evaluate("new URLSearchParams(location.search).get('period')") == want
    pg.reload(); pg.click('#tabs a[href^="/"]:first-child'); pg.wait_for_selector('#period')
    assert pg.evaluate("document.querySelector('#period').value") == first

    # 8. Per-route filters persist: explorer query survives leaving and returning via the nav.
    pg.goto(base + '/forecasts/?lang=EN&series=monthly&from=2020-01&to=2023-12'); pg.wait_for_selector('#explorer')
    q = pg.evaluate('location.search'); assert 'from=2020-01' in q
    pg.click('#tabs a[href^="/corridors/"]'); pg.wait_for_selector('#countries')
    assert 'from=2020-01' not in pg.evaluate('location.search')
    pg.click('#tabs a[href^="/forecasts/"]'); pg.wait_for_selector('#explorer')
    assert 'from=2020-01' in pg.evaluate('location.search') and 'to=2023-12' in pg.evaluate('location.search')

    # 9. Legacy file: mode shows every section (used by test.py).
    pg2 = b.new_page(); pg2.goto((Path('site/index.html').resolve()).as_uri()); pg2.wait_for_selector('#trend')
    assert pg2.evaluate("[...document.querySelectorAll('#app>*')].every(e=>!e.hidden)")
    assert pg2.evaluate("[...document.querySelectorAll('#tabs a')].map(a=>a.getAttribute('href')).join()").startswith('#overview')

    assert not errors, errors[:5]
    b.close()
srv.shutdown()
print('Router tests passed; click->section-visible ms (dev server, unthrottled):', nav_ms)
