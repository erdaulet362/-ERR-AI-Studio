from playwright.sync_api import sync_playwright
with sync_playwright() as pw:
 b=pw.webkit.launch()
 p=b.new_page(**pw.devices['iPhone 13'])
 p.set_default_timeout(9000)
 p.goto('http://127.0.0.1:3000/',wait_until='networkidle')
 p.locator('[data-do=projects]').first.click()
 p.locator('details:has(#insights) summary').click()
 p.fill('[name=views]',' '.join(['100']*19+['1000']))
 p.fill('[name=retention]','0:98 1:94 2:65')
 p.click('#insights button')
 value=p.inner_text('#metricResult')
 assert '≥10×' in value and '29.0' in value
 assert p.evaluate('document.body.scrollWidth')<=390
 print(value)
 b.close()
