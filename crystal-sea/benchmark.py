"""Measure CPU ticks per submitted picture and retain frame/state fingerprints."""
from pathlib import Path
import argparse
import json
from playwright.sync_api import sync_playwright

def measure(folder, route=None):
    with sync_playwright() as api:
        browser=api.chromium.launch(channel="msedge")
        page=browser.new_page()
        page.add_init_script("requestAnimationFrame=()=>0")
        page.goto((folder/"index.html").resolve().as_uri())
        page.wait_for_function("!!deck",polling=50)
        results=page.evaluate("""routes=>{
          const out=[], state=new Int32Array(deck.mem.buffer,0x1e0000,12);
          let prev, area, total=0;
          const submit=deck.indexedFrame.bind(deck);
          deck.indexedFrame=function(){
            const [addr,pal,w,h]=this.r.slice(4,8);
            let hash=2166136261;
            for(const [start,n] of [[addr,w*h],[pal,768]])
              for(let i=start;i<start+n;i++)hash=Math.imul(hash^this.mem[i],16777619);
            if(prev!==undefined) out.push([area,this.frame,total+this.words-prev,hash,...state]);
            prev=total+this.words;
            submit();
          };
          const flips=[];
          const tick=p=>{
            const id=deck.flips;
            deck.tick([p,0,0,0]);
            total+=deck.words;
            if(area && id!==deck.flips)flips.push(deck.frame);
          };
          for(let i=0;i<480&&!deck.flips;i++)tick(0);
          if(!deck.flips)throw Error('boot');
          if(routes){
            area='route';
            for(const pad of routes)tick(pad);
            if(!state[4])throw Error('missed beacon');
            const snapshot=[...state];
            const count=out.length, displayed=flips.length;
            for(let i=0;i<6;i++)tick(0);
            for(let i=0;i<6;i++)tick(4);
            if(state[4]||state[0]!==snapshot[9]+42||state[11]!==snapshot[11])
              throw Error('retry after beacon failed');
            out.length=count;
            flips.length=displayed;
          }else for(area of ['reef','dome']){
            for(let i=0;i<600;i++)tick(i<12&&area==='dome'?3076:0);
          }
          if(!state[3])throw Error('section switch failed');
          return {out,flips};
        }""",json.loads((folder/route).read_text()) if route else None)
        browser.close()
    flips=results['flips']
    print(len(flips),'flips, max gap',max(b-a for a,b in zip(flips,flips[1:])))
    results=results['out']
    for area in sorted(set(r[0] for r in results)):
        rows=[r for r in results if r[0]==area]
        print(area,len(rows),'submissions, CPU per picture',round(sum(r[2] for r in rows)/len(rows)))
    return {"flips": flips, "submissions": results}

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("route",nargs="?",help="Replay JSON relative to folder")
    args=parser.parse_args()
    args.output.write_text(json.dumps(measure(args.folder,args.route)))
