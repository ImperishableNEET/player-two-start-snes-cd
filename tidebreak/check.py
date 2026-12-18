from playwright.sync_api import sync_playwright
from pathlib import Path
D=Path(__file__).resolve().parent
with sync_playwright() as p:
 b=p.chromium.launch(channel='msedge')
 page=b.new_page()
 page.on("pageerror",lambda e:print('ERROR',e))
 page.on("dialog",lambda d:(print(d.message),d.dismiss()))
 page.goto((D/'Play Tidebreak.html').as_uri())
 page.wait_for_timeout(2200)
 page.click('#start')
 page.wait_for_timeout(800)
 print(page.evaluate('[error,deck?.frame,deck?.flips,deck?.cdAudio.number,ac.state]'))
 page.screenshot(path=str(D/'view.png'))
 page.keyboard.down('Space');page.keyboard.down('w')
 page.wait_for_timeout(2300)
 page.keyboard.up('w');page.keyboard.up('Space')
 print(page.evaluate('[error,deck?.frame,deck?.flips,deck?.cdAudio.position]'))
 page.locator('canvas').screenshot(path=str(D/'walk.png'))
 b.close()
