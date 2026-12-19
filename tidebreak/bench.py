from pathlib import Path
import json,sys
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent
with sync_playwright() as api:
 b=api.chromium.launch(channel="msedge")
 p=b.new_page()
 p.add_init_script("window.requestAnimationFrame=()=>0")
 p.goto((D/sys.argv[1]).as_uri())
 p.wait_for_function("!!deck",polling=100)
 results=p.evaluate("""()=>{
 const stats={};
 for(const [name,pad,ticks] of [['start',0,180],['approach',16,72],['close',0,120],['channel',16,135],['turn',128,256]]){
 let gaps=[],old=deck.flips,last=deck.frame;
 if(!old)while(!deck.flips)deck.tick([0,0,0,0]);
 old=deck.flips;last=deck.frame;
 for(let i=0;i<ticks;i++){
 deck.tick([pad,0,0,0]);
 if(deck.flips!=old){gaps.push(deck.frame-last);old=deck.flips;last=deck.frame}
 }
 stats[name]=[+(60*gaps.length/ticks).toFixed(2),Math.max(...gaps),...new Int32Array(deck.mem.buffer,0x1e0000,4)]
 }
 return stats
 }""")
 print(results);(D/(sys.argv[2]+'.json')).write_text(json.dumps(results,indent=2))
 b.close()
