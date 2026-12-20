"""Record indexed gameplay at its emulated cadence and mix the disc cues."""
import json
import base64
import io
from pathlib import Path
import tempfile
import subprocess
import numpy as np
from PIL import Image
from playwright.sync_api import sync_playwright
from build import score

root = Path(__file__).resolve().parent
with sync_playwright() as api:
    browser = api.chromium.launch(channel="msedge")
    page = browser.new_page()
    page.on("console",lambda message:print(message.text,flush=True))
    page.add_init_script("requestAnimationFrame=()=>0")
    page.goto((root/"index.html").as_uri())
    page.wait_for_function("!!deck",polling=50)
    shots, events, samples = page.evaluate("""inputs=>{
      for(let i=0;i<240&&!deck.flips;i++) deck.tick([0,0,0,0]);
      if(!deck.flips)throw Error('Boot did not present a picture');
      let shots=[],events=[],ticks=0,previous=-1,spring;
      const state=()=>new Int32Array(deck.mem.buffer,0x1e0000,14);
      deck.sound=(kind,d,p)=>{if(kind==='voice')events.push([ticks,p]);};
      function tick(p){
        if(deck.flips!==previous){
          paintDeck();
          shots.push([ticks,state()[3],can.toDataURL().split(',')[1]]);
          previous=deck.flips;
        }
        deck.tick([p,0,0,0]);ticks++;
        if(spring===undefined&&state()[12])spring=ticks;
      }
      for(const pad of inputs)tick(pad);
      if(!state()[4]||state()[11]!==127||spring===undefined)throw Error('Replay missed secret ending or spring');
      console.log('Spring '+spring+'; victory '+ticks);
      for(let i=0;i<240;i++)tick(0);
      shots.push([ticks,1,'']);
      return [shots,events,Array.from(new Int8Array(deck.pcm.buffer,0,8192))];
    }""",json.loads((root/"upper.json").read_text()))
    browser.close()

total = shots[-1][0]
cue_change = next(tick for tick,air,_ in shots if air)*735
tracks = [np.frombuffer(score(roots),"<i2").reshape(-1,2)/32768
          for roots in ([38,41,33,45],[41,45,48,36])]
blocks = [np.resize(track,(n,2)) for track,n in zip(tracks,(cue_change,total*735-cue_change))]
mix = np.concatenate(blocks)
sample = np.array(samples)/128
for tick,event in events:
    begin=tick*735
    start,count,rate = (event[key] for key in ("start","n","hz"))
    n=min(len(mix)-begin,int(count*44100/rate))
    voice=np.interp(np.arange(n)*rate/44100,np.arange(count),sample[start:start+count])
    mix[begin:begin+n]+=voice[:,None]*event["vol"]/255*.45
mix[-22050:]*=np.linspace(1,0,22050)[:,None]
audio=Path(tempfile.gettempdir())/"crystal-sea-secret-mix.pcm"
(np.clip(mix,-1,1)*32767).astype("<i2").tofile(audio)
cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
     "-s","320x224","-r","60","-i","-","-f","s16le","-ar","44100","-ac","2",
     "-i",str(audio),"-vf","scale=960:672:flags=neighbor,setsar=14/15","-c:v","libx264",
     "-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-c:a","aac","-b:a","192k",
     "-movflags","+faststart",str(root/"Crystal-Sea-Spring-Tide-Full-Secret.mp4")]
with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encode:
    for (t,_,png),(next_t,_,_) in zip(shots,shots[1:]):
        pixels=Image.open(io.BytesIO(base64.b64decode(png))).convert("RGB")
        assert pixels.size==(320,224),pixels.size
        encode.stdin.write(pixels.tobytes()*(next_t-t))
    encode.stdin.close()
    if encode.wait():
        raise SystemExit("Video encoding failed")
audio.unlink()
print(f"{total/60:.1f} seconds, {len(shots)-1} captured pictures, {len(events)} sound effects")



