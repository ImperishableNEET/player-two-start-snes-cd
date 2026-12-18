import base64,io,subprocess
import numpy as np
from PIL import Image
from pathlib import Path
D=Path(__file__).resolve().parent
frames=[];effects=[]
def collect(page):
 data=page.evaluate('()=>[shots.splice(0),sounds.splice(0)]')
 for ticks,png in data[0]:
  frames.append((ticks,base64.b64decode(png.split(',')[1])))
 effects.extend(data[1])
 print('ticks',sum(t for t,_ in frames),'voices',len(effects),flush=True)
def install(page):
 page.evaluate("""()=>{
 pause(true);window.shots=[];window.sounds=[];
 window.timecode=window.timecode||0;
 deck.sound=(kind,d,p)=>{if(kind==='voice')sounds.push([timecode,p])};
 window.step=(pad=0)=>{
 let f=deck.flips,frame=deck.frame;
 paintDeck();let png=can.toDataURL();
 do{deck.tick([pad,0,0,0]);if(deck.frame-frame>25)throw Error('stalled')}while(deck.flips===f);
 timecode+=deck.frame-frame;shots.push([deck.frame-frame,png]);
 return Array.from(new Int32Array(deck.mem.buffer,0x1e0000,9))
 };
 window.go=(a)=>{let v;for(let [p,n] of a)while(n--)v=step(p);return v}
 }""")
from playwright.sync_api import sync_playwright
from pathlib import Path
D=Path(__file__).resolve().parent
with sync_playwright() as api:
 b=api.chromium.launch(channel='msedge')
 page=b.new_page()
 page.goto((D/'Play Tidebreak.html').as_uri())
 page.wait_for_function('deck?.flips>1')
 install(page)
 def go(*a):
  v=page.evaluate("a=>go(a)",a);print(v,flush=True);return v
 def snap(name):collect(page)
 def move(axis,target,button):
  v=go([0,2])
  for i in range(120):
   if abs(v[axis]-target)<38:break
   v=page.evaluate("p=>step(p)",button)
  print("moved",v,flush=True)
  assert abs(v[axis]-target)<70
  return v
 def aim(a):
  v=go([1,2])
  for i in range(155):
   diff=(a-v[3]+512)%1024-512
   if abs(diff)<=5:break
   v=page.evaluate("p=>step(p)",129 if diff>0 else 65)
  return go([1,5])
 go([0,24])
 move(1,896,1024)
 move(0,2176,16)
 assert go([0,2])[2]==328
 snap('summit')
 move(1,2944,2048)
 move(0,2944,16)
 go([0,10])
 move(0,3200,16)
 heights=[go([0,15])[2] for i in range(9)]
 assert max(heights)-min(heights)>160
 collect(page)
 page.evaluate("()=>{pause(false);document.querySelector('#reset').click()}")
 page.wait_for_function('!playingLoad && deck?.flips>1')
 install(page)
 go([0,12])
 aim(0);aim(194);aim(0)
 move(0,2870,16)
 aim(768);aim(256);v=aim(0)
 assert v[4]==0
 go([0,23])
 move(0,4608,16)
 assert go([0,2])[5]==1
 go([0,35])
 snap('exit')
 sample=np.array(page.evaluate('Array.from(new Int8Array(deck.pcm.buffer,0,12288))'))/128
 b.close()
N=sum(t for t,_ in frames)
score=np.fromfile(D/'score.pcm','<i2').reshape(-1,2)/32768
mix=np.resize(score,(N*735,2))*.82
last={}
for tick,p in reversed(effects):
 a=tick*735;slot=p['slot'];start=p['start'];n=p['n']
 length=min(int(n*44100/p['hz']),last.get(slot,len(mix))-a)
 last[slot]=a
 v=np.interp(np.arange(length)*p['hz']/44100,np.arange(n),sample[start:start+n])
 mix[a:a+length]+=v[:,None]*p['vol']/255*.55
mix[-44100:]*=np.linspace(1,0,44100)[:,None]
audio=D/'capture.pcm'
(np.clip(mix,-1,1)*28000).astype('<i2').tofile(audio)
proc=subprocess.Popen(['ffmpeg','-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','320x224','-r','60','-i','-','-f','s16le','-ar','44100','-ac','2','-i',str(audio),'-vf','scale=1280:960:flags=neighbor,setsar=1,fade=t=out:st='+str(N/60-.7)+':d=0.7','-c:v','libx264','-preset','veryfast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-b:a','256k','-movflags','+faststart',str(D/'Tidebreak.mp4')],stdin=subprocess.PIPE)
for ticks,png in frames:
 buf=Image.open(io.BytesIO(png)).convert('RGB').tobytes()
 proc.stdin.write(buf*ticks)
proc.stdin.close()
assert proc.wait()==0
