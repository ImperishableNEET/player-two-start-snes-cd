"""Replay fixed guest times/pads for equality. Use bench.py separately for actual FPS."""
from pathlib import Path
import sys,json
from playwright.sync_api import sync_playwright
D=Path(__file__).resolve().parent
E=D/'precision'
file=D/sys.argv[1]
name=sys.argv[2]
with sync_playwright() as api:
 b=api.chromium.launch(channel='msedge')
 page=b.new_page()
 page.add_init_script('window.requestAnimationFrame=()=>0')
 page.goto(file.as_uri())
 page.wait_for_function('!!deck',polling=100)
 rows=page.evaluate("""async extra=>{
 const runs=[['start',0,6],['approach',16,18],['close',0,6],['channel',16,33],['turn',128,64],
 ['fire',129,35],['jump',256,10],['return',0,6],['reset',0,0],
 ['left',1024,23],['stairs',16,35],['deck',2048,46],['cross',16,23],['lift',0,88],['upperTurn',64,64]];
 if(extra)runs.splice(0,runs.length,['fireEast',1,6],['south',129,32],['recover',65,32],['forward',16,51],['sweep',129,128],['open',0,24],['escape',16,40],['victory',0,5]);
 const results=[];
 let plan=[],pad=0,frame=0,stage,prev=0,raster=0,count=0,div=0;
 async function boot(){
  let d=await mountPts2(media,()=>{});deck=d;
  const read=d.read.bind(d),draw=d.indexedFrame.bind(d),batch=d.indexedBatch.bind(d),core=d.cpu.core,divide=core.divide.bind(core);
  const hostTick=d.host.tick.bind(d.host);
  d.host.tick=(...args)=>{hostTick(...args);d.dv.setUint16(0,pad,true)};
  let idx=-2;prev=raster=div=0;
  core.divide=(...args)=>{div++;return divide(...args)};
  d.read=a=>{
   if(a!==0xffff0000)return read(a);
   idx++;pad=plan[Math.max(idx,0)]||0;d.dv.setUint16(0,pad,true);
   return 120+Math.max(0,idx)*4;
  };
  d.indexedBatch=()=>{let before=d.cost;batch();raster+=d.cost-before};
  d.indexedFrame=()=>{
   if(idx!==frame)throw Error('unexpected timestamp '+idx+' vs '+frame);
   const bytes=new Uint8Array(64768);
   bytes.set(d.mem.subarray(d.r[4],d.r[4]+64000));
   bytes.set(d.mem.subarray(d.r[5],d.r[5]+768),64000);
   let hash=crypto.subtle.digest('SHA-256',bytes);
   const state=Array.from(new Int32Array(d.mem.buffer,0x1e0000,9));
   results.push({stage,frame,pad:plan[frame],state,hash,cpu:core.cycles-prev,raster,div});
   prev=core.cycles;div=raster=0;frame++;draw();
  };
  frame=0;
 }
 const inputs=start=>{plan=[];for(const [label,p,n] of runs.slice(start)){if(label==='reset')break;for(let j=0;j<n;j++)plan.push(p)}};
 inputs(0);await boot();
 for(const [label,input,n] of runs){
  if(label==='reset'){inputs(1+runs.findIndex(a=>a[0]==='reset'));await boot();continue}
  stage=label;
  let end=frame+n;
  while(frame<end){deck.tick([pad,0,0,0]);if(deck.frame>4000)throw Error('timeout')}
 }
 for(const r of results)r.hash=Array.from(new Uint8Array(await r.hash),x=>x.toString(16).padStart(2,'0')).join('');
 return results;
 }""",name.startswith("exit-"))
 b.close()
path=E/(name+'.json')
refName='exit-reference' if name.startswith('exit-') else 'fixed-reference'
if name==refName:assert not path.exists()
if name.startswith('exit-'): print('Exit state',rows[-1]['state'])
path.write_text(json.dumps(rows,indent=1))
ref=json.loads((E/(refName+'.json')).read_text())
assert len(ref)==len(rows)
bad=[i for i,(a,b) in enumerate(zip(ref,rows)) if any(a[k]!=b[k] for k in ['hash','state','stage','pad','frame'])]
for stage in ['start','approach','close','channel','turn','deck','lift']:
 group=[r for r in rows if r['stage']==stage and r['frame']]
 if group:print(stage,*[sum(r[k] for r in group)//len(group) for k in ['cpu','raster','div']])
print(len(rows),'pictures',len(bad),'mismatches',bad[:5])
assert not bad
