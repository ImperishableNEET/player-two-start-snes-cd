from playwright.sync_api import sync_playwright
from pathlib import Path
with sync_playwright() as api:
    browser=api.chromium.launch(channel="msedge")
    page=browser.new_page()
    errors=[]
    page.on("pageerror",lambda e:errors.append(str(e)))
    page.add_init_script("requestAnimationFrame=()=>0")
    page.goto(Path(__file__).with_name("index.html").resolve().as_uri())
    page.wait_for_function("!!deck",polling=50)
    page.click("#start")
    page.evaluate("""()=>{
      for(let i=0;i<400&&!deck.flips;i++)tick();
      if(!deck.flips||can.width!==320||error)throw Error(error||'boot failed');
      window.mockPad={axes:[0,0],buttons:[]};
      Object.defineProperty(navigator,'getGamepads',{value:()=>[null,mockPad]});
      for(const [x,y,bits] of [[-.8,0,64],[1,0,128],[0,-1,16],[0,1,32],[.2,.1,0]]){
        mockPad.axes=[x,y];
        if(pads()[0]!==bits)throw Error('stick '+bits);
      }
      mockPad.buttons[0]={pressed:true};
      if(pads()[0]!==1)throw Error('jump');
      mockPad.buttons=[];
    }""")
    page.keyboard.down("ArrowRight")
    assert page.evaluate("pads()[0]")==128
    page.keyboard.up("ArrowRight")
    for area in (1,0):
        page.click("#section")
        assert page.evaluate("()=>{for(let i=0;i<24;i++)tick();return new Int32Array(deck.mem.buffer,0x1e0000,12)[3]}")==area
    page.keyboard.press("Enter")
    assert page.evaluate("paused")
    page.keyboard.press("Enter")
    assert page.evaluate("!paused && !error")
    assert not errors,errors
    browser.close()
    print("PASS boot, virtual standard pad, keyboard, both section switches and pause")
