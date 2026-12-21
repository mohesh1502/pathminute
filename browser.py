import os
from pathlib import Path
from pathminute import analyze,load,page
from playwright.sync_api import sync_playwright
from tempfile import TemporaryDirectory
with sync_playwright() as pw,TemporaryDirectory() as temp:
 b=pw.chromium.launch(executable_path=os.environ.get('CHROME_BIN','/usr/bin/google-chrome'),args=['--disable-background-networking'])
 for w in (360,390,1280):
  p=b.new_page(viewport=dict(width=w,height=800),offline=True,service_workers='block')
  errs=[]
  p.on('websocket',lambda _:errs.append('websocket'))
  p.on('pageerror',lambda e:errs.append(str(e)))
  p.on('request',lambda r:errs.append(r.url) if not r.url.startswith('file:') else None)
  p.on('console',lambda e:errs.append(e.text) if e.type=='error' else None)
  f=Path(temp)/'view.html';f.write_text(page(analyze(load(Path(__file__).with_name('demo.json')))),encoding='utf-8')
  p.goto(f.as_uri())
  assert not p.locator("img").count()
  p.locator('summary').last.focus();p.keyboard.press('Enter')
  assert 'docs, lint, unit' in p.locator('details[open]').inner_text()
  assert not errs and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  bad=analyze({k:dict(ms=1,needs=[]) for k in ['A'*120,'<img src=x>']})
  f.write_text(page(bad),encoding='utf-8')
  p.reload()
  assert p.locator('img').count()==0 and p.locator('details').count()==2
  assert 'Critical' in p.locator('body').inner_text() and not errs and p.evaluate('document.documentElement.scrollWidth<=innerWidth')
  print(w,'PASS');p.close()
 b.close()
