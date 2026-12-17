import os
os.makedirs('tests/output',exist_ok=True)
from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.webkit.launch()
 p=b.new_page(**{**pw.devices['iPhone 13'],'device_scale_factor':1})
 errors=[]
 p.on("response",lambda r:print(r.status,r.url,flush=True) if r.request.method=="POST" else None)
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
 click('listen:0');p.wait_for_selector('#audition audio',timeout=45000)
 click('jobs');p.wait_for_timeout(100);shot('queue')
 p.goto(url+'/star2.html',wait_until='domcontentloaded')
 p.eval_on_selector('video','v=>{v.muted=true;v.play()}')
 for _ in range(60):
  if p.eval_on_selector('video','v=>v.currentTime')>0.4:break
  p.wait_for_timeout(150)
 else:raise RuntimeError(p.eval_on_selector('video','v=>[v.readyState,v.error?.message]'))
 print(p.eval_on_selector('video','v=>[v.videoWidth,v.videoHeight,v.duration,v.error?.message]'))
 shot('watch')
 with p.expect_download() as result:
  p.locator('a[download="ERR-Star-2.mp4"]').click()
 assert result.value.path().stat().st_size==os.stat('public/ERR-Star-2.mp4').st_size
 p.goto(url+'/developer.html',wait_until='networkidle')
 p.select_option('#module','timing');p.click('#run')
 p.get_by_text('Тесты пройдены',exact=True).wait_for()
 shot('developer')
 print('errors',errors);assert not errors
