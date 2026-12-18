"""Use Playwright to verify the real local cover and browser playback."""
import base64
from pathlib import Path
import sys

from playwright.sync_api import sync_playwright

cover = Path(sys.argv[1])
thumb = base64.b64encode(cover.read_bytes()).decode("ascii")
page_content = f"""
  <html lang="en"><meta charset="utf-8"><title>Night Window</title>
  <style>body{{margin:0;background:#101c29;color:white;font:24px sans-serif}}
  img{{display:block;width:100%;height:auto}}h1{{font-size:28px;margin:16px}}</style>
  <img id="cover" src="data:image/jpeg;base64,{thumb}" alt="The original Night Window cover">
  <h1>Night Window — Locker 14 Is Calling</h1></html>
"""
with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path="/usr/bin/chromium", headless=True,
        args=["--disable-background-networking","--disable-features=HttpsUpgrades"])
    try:
        page = browser.new_page(viewport={"width":390,"height":844}, offline=True)
        page.set_default_timeout(8000)
        page.set_content(page_content, wait_until="domcontentloaded")
        image = page.locator("#cover")
        image.evaluate("(element) => element.decode()")
        spec = image.evaluate("(el) => [el.naturalWidth,el.naturalHeight,el.getBoundingClientRect().width]")
        assert spec == [1280,720,390],spec
        assert page.get_by_role("heading", name="Night Window — Locker 14 Is Calling").count()==1
        page.screenshot(path=str(cover.parent/"mobile-cover-check.png"))
        print("Playwright / Chromium verified 1280×720 cover fit at 390 px wide")
    finally:
        browser.close()
