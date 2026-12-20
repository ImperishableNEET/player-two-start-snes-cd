from playwright.sync_api import sync_playwright
from pathlib import Path
import json
root=Path(__file__).resolve().parent
with sync_playwright() as api:
    b=api.chromium.launch(channel='msedge')
    p=b.new_page()
    p.on('console',lambda msg:print(msg.text,flush=True))
    p.on('pageerror',lambda err:print(err))
    p.add_init_script('requestAnimationFrame=()=>0')
    p.goto((root/'index.html').as_uri())
    p.wait_for_function('!!deck',polling=50,timeout=5000)
    print(p.evaluate('()=>{for(let i=0;i<360&&!deck.flips;i++)deck.tick([0,0,0,0]);return [deck.flips,deck.frame]}'),flush=True)
    p.keyboard.down('ArrowRight')
    assert p.evaluate('pads()[0]&128')
    p.keyboard.up('ArrowRight')
    result=p.evaluate((root/'upper.js').read_text())
    print(result,flush=True)
    p.evaluate("paintDeck();document.querySelector('#msg').hidden=true")
    p.locator('canvas').screenshot(path=str(root/'upper.png'))
    assert result[6]==1 and result[4]==7 and result[13]==127
    (root/'upper.json').write_text(json.dumps(p.evaluate('inputs')))
    assert p.evaluate('()=>{for(let i=0;i<8;i++)deck.tick([8,0,0,0]);return new Int32Array(deck.mem.buffer,0x1e0000,11)[0]<60}')
    b.close()
