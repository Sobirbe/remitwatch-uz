"""The early-warning indicators follow the selected reporting month. Run after build.py."""
import json, os, sys
from pathlib import Path
from playwright.sync_api import sync_playwright
sys.path.insert(0, str(Path(__file__).resolve().parent))
from serve import serve

srv = serve(0, 'site'); base = 'http://127.0.0.1:%d' % srv.server_address[1]
ew = json.load(open('data/early_warning.json'))
yoy = next(i for i in ew['indicators'] if i['id'] == 'abrupt_decline')['monthly']
with sync_playwright() as p:
    exe = os.getenv('CHROME') or ('/usr/bin/google-chrome' if os.path.exists('/usr/bin/google-chrome') else None)
    b = p.chromium.launch(executable_path=exe, args=['--no-sandbox'])
    pg = b.new_page(); errs = []; pg.on('pageerror', lambda e: errs.append(str(e)))
    pg.goto(base + '/methodology/?lang=EN'); pg.wait_for_selector('#earlyWarning')
    summ = lambda: pg.evaluate("document.querySelector('#earlyWarning summary').textContent")
    rows = lambda: pg.evaluate("[...document.querySelectorAll('#earlyWarning .signal')].map(s=>s.textContent)")
    assert 'September 2026' in summ()
    for label, key in (('April 2020', '2020-04'), ('June 2023', '2023-06'), ('May 2019', '2019-05')):
        pg.locator('#period').select_option(label=label); pg.wait_for_timeout(400)
        assert label in summ(), (label, summ())
        first = rows()[0]
        if key in yoy:
            assert str(yoy[key][0]) in first and yoy[key][1].capitalize() in first, (key, first, yoy[key])
        else:
            assert 'No data' in first, (key, first)
    pg.locator('#period').select_option(label='April 2020'); pg.wait_for_timeout(300)
    assert 'Alert' in summ(), summ()                      # the pandemic collapse must show as an alert
    pg.locator('#period').select_option(label='September 2026'); pg.wait_for_timeout(300)
    assert 'Normal' in summ() and len(rows()) == 6, (summ(), len(rows()))
    assert not errs, errs
    b.close()
print('Early-warning period tests passed')
