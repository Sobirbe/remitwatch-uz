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
   assert tab.locator('[data-k]').count()>=1
   tab.locator('#scrub').fill('2025')
   tab.select_option('#flowDir','annual_out')
   assert tab.input_value('#scrub')=='2021'
   tab.select_option('#measure','UZS')
   tab.select_option('#flowDir','annual')
   tab.locator('#scrub').fill('2025')
   tab.select_option('#measure','YoY %')
   assert tab.locator('#rails g').count()==3
   tab.click('#run')
   assert tab.input_value('#scrub')=='2014'
   tab.click('#run')
   tab.select_option('#measure','USD')
   tab.select_option('#period','12')
   assert tab.locator('[data-k]').count()==24
   tab.select_option('#period','92')
   tab.locator('#shock').evaluate('e=>e.closest("details").open=true')
   tab.locator('#shock').fill('20')
   assert '20%' in tab.inner_text('#effect')
   if width==1280 and tab.locator('#period option').count()==93:
    tab.locator('#shock').fill('10')
    tab.pdf(path=f'site/2026-09-{lang}.pdf',format='A4',scale=.8,print_background=True)
  tab.emulate_media(reduced_motion='reduce')
  for link in ['trend','warnings','countries','channels','archive','history','sources','overview']:
   tab.locator(f'.tabs a[href="#{link}"]').click(timeout=3000)
   tab.locator(f'.tabs a[aria-current][href="#{link}"]').wait_for(timeout=2000)
  tab.locator('#prev').click()
  assert tab.input_value('#period')=='91'
  tab.locator('#nextMonth').click()
  assert tab.input_value('#period')=='92'
  assert 'Sentabr' in tab.inner_text('#tip')
  tab.locator('.tabs a[href="#countries"]').click()
  tab.locator('#shock').fill('20')
  tab.select_option('#lang','EN')
  assert '20%' in tab.inner_text('#effect')
  assert tab.evaluate('scrollY')>300
  tab.locator('#up').click()
  tab.wait_for_function('scrollY<50',timeout=2000)
  assert not errors
 b.close()
