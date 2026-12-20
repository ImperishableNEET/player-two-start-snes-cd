"""Run each feedback controller with flip and spring counters in the actual player."""
from pathlib import Path
import sys,json
from playwright.sync_api import sync_playwright
root=Path(__file__).parent.resolve()
name=sys.argv[1]
assert name in ('route','upper')
with sync_playwright() as api:
    page=api.chromium.launch(channel="msedge").new_page()
    page.add_init_script("requestAnimationFrame=()=>0")
    page.goto((root/"index.html").as_uri())
    page.wait_for_function("!!deck",polling=50)
    page.evaluate("""()=>{
      for(let i=0;i<360&&!deck.flips;i++)deck.tick();
      if(!deck.flips)throw Error("boot");
      const tick=deck.tick.bind(deck),state=new Int32Array(deck.mem.buffer,0x1e0000,14);
      let last=deck.frame,base=deck.flips;
      window.stats={maxGap:0,bounces:[],flips:0};
      deck.tick=p=>{
        let n=state[12],f=deck.flips;
        tick(p);
        if(n!==state[12])stats.bounces.push([state[13],state[0],state[1],state[7]]);
        if(f!==deck.flips){
          stats.maxGap=Math.max(stats.maxGap,deck.frame-last);
          last=deck.frame;stats.flips=deck.flips-base;
        }
      };
    }""")
    result=page.evaluate((root/(name+'.js')).read_text())
    stats=page.evaluate("stats")
    print(name,result,stats,flush=True)
    assert result[6]==1 and result[4]==7 and (name!='upper' or result[13]==127)
    pads=page.evaluate("inputs")
    print('FPS',60*stats['flips']/len(pads))
    assert page.evaluate("()=>{for(let i=0;i<8;i++)deck.tick([8,0,0,0]);return new Int32Array(deck.mem.buffer,0x1e0000,14)[0]<60}")
    (root/(name+'.json')).write_text(json.dumps(pads))
