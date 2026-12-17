import os
os.makedirs('tests/output',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.webkit.launch()
 p=b.new_page(**{**pw.devices['iPhone 13'],'device_scale_factor':1})
 errors=[]
 p.on('pageerror',lambda e:errors.append(str(e)))
 p.set_default_timeout(12000)
 url='http://127.0.0.1:3000'
 def click(x):p.locator('[data-do="'+x+'"]').first.click()
 def shot(name):
  p.screenshot(path='tests/output/'+name+'.png')
  assert p.evaluate('document.body.scrollWidth')==390
 p.goto(url,wait_until='networkidle')
 shot('home2')
 click('settings')
 p.wait_for_selector('[data-model="0"]')
 shot('router')
 click('sync')
 p.wait_for_timeout(500)
 p.select_option('[data-model="0"]','err-qwen')
 click('home');click('tool:0')
 assert 'err-qwen' in p.locator('main').inner_text()
 click('home');click('format:0');p.locator('dialog [data-do=cartoon]').click()
 p.wait_for_selector('#queue .panel')
 shot('cartoon')
 click('jobs');p.wait_for_timeout(100);shot('queue')
 p.goto(url+'/star.html',wait_until='domcontentloaded')
 p.eval_on_selector('video','v=>{v.muted=true;v.play()}')
 for _ in range(60):
  if p.eval_on_selector('video','v=>v.currentTime')>0.4:break
  p.wait_for_timeout(150)
 else:raise RuntimeError(p.eval_on_selector('video','v=>[v.readyState,v.error?.message]'))
 print(p.eval_on_selector('video','v=>[v.videoWidth,v.videoHeight,v.duration,v.error?.message]'))
 shot('watch')
 with p.expect_download() as result:
  p.locator('a[download="ERR-Star.mp4"]').click()
 assert result.value.path().stat().st_size==os.stat('public/star.mp4').st_size
 print('errors',errors);assert not errors
