from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as p:
 b=p.chromium.launch(executable_path=__import__('os').getenv('CHROME',None),args=['--no-sandbox'])
 for width in (360,1280):
  tab=b.new_page(viewport={'width':width,'height':850})
  errors=[]
  tab.on('pageerror',lambda e:errors.append(str(e)))
  tab.goto((Path('site/index.html').resolve()).as_uri())
  for lang in ('EN','RU','CY','UZ'):
   tab.select_option('#lang',lang)
   print(width,lang,errors,tab.evaluate('document.documentElement.scrollWidth'))
   assert not errors and tab.evaluate('document.documentElement.scrollWidth')<=width
   assert tab.locator('[data-k]').count()==21
   tab.select_option('#period','12')
   assert tab.locator('[data-k]').count()==24
   tab.select_option('#period','92')
   tab.locator('#shock').fill('20')
   assert '20%' in tab.inner_text('#effect')
   if width==1280:
    tab.locator('#shock').fill('10')
    tab.pdf(path=f'site/2026-09-{lang}.pdf',format='A4',scale=.8,print_background=True)
 b.close()
