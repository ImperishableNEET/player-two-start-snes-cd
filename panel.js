const $=id=>document.getElementById(id),can=document.querySelector('canvas'),ctx=can.getContext('2d');
let img,pixels;
const decode=s=>Uint8Array.from(atob(s),c=>c.charCodeAt(0));
let deck,media,index=0,paused=false,muted=false,ac,output,track,voices=[],pending,keys=new Set(),pulse=0,error='',saveError='';
let playingLoad=false;
function unlock(){
 if(!ac){ac=new AudioContext();output=ac.createGain();output.connect(ac.destination);output.gain.value=muted?0:.65}
 if(!paused)ac.resume();
 if(pending){let args=pending;pending=null;audio(...args)}
}
function audio(type,d,p){
 if(type==='stop'||type==='cdstop'){
  pending=null;track?.stop();track=null;
  if(type==='stop'){voices.forEach(v=>v?.source.stop());voices=[]}
  return;
 }
 if(type==='voiceStop'){voices[p]?.source.stop();voices[p]=null;return}
 if(type==='voiceMix'){
  const voice=voices[p.slot];
  if(voice){voice.vol.gain.value=p.gain/255;voice.pan.pan.value=p.pan/127.5-1}
  return;
 }
 if(!ac){
  if(type==='track'||type==='cdda')pending=[type,d,p];
  return;
 }
 const source=ac.createBufferSource();
 if(type==='track'||type==='cdda'){
  if(type==='cdda'&&p.done)return;
  track?.stop();track=source;
  const entry=type==='cdda'?p.tracks[p.number-2]:{offset:0,frames:d.samples};
  const data=new DataView(d.disc.buffer,d.disc.byteOffset+d.end+entry.offset*4,entry.frames*4);
  source.buffer=ac.createBuffer(2,entry.frames,44100);
  for(let c=0;c<2;c++){
   const out=source.buffer.getChannelData(c);
   for(let i=0;i<entry.frames;i++)out[i]=data.getInt16(i*4+c*2,true)/32768;
  }
  source.loop=type==='cdda'?p.loop:!!p;
  source.loopStart=type==='cdda'?p.startPosition/44100:0;
  source.connect(output);
  source.start(0,type==='cdda'?p.position/44100:0);
  return;
 }
 voices[p.slot]?.source.stop();
 source.buffer=makeSampleVoiceBuffer(ac,d.pcm,p.start,p.n,p.hz,p.loop);
 source.loop=!!p.loop;
 const vol=ac.createGain(),pan=ac.createStereoPanner();
 vol.gain.value=Math.min(1,p.vol/255);
 pan.pan.value=p.pan/127.5-1;
 source.connect(vol).connect(pan).connect(output);
 voices[p.slot]={source,vol,pan};
 source.onended=()=>{if(voices[p.slot]?.source===source)voices[p.slot]=null};
 source.start();
}
const map=[['KeyX','KeyZ','ShiftRight','Enter','ArrowUp','ArrowDown','ArrowLeft','ArrowRight','KeyC','KeyV','KeyA','KeyD'],[,,,, 'KeyW','KeyS'],[,,,,'KeyI','KeyK'],[,,,,'Digit8','Digit5']];
function pads(){
 const p=map.map(row=>row.reduce((v,k,i)=>keys.has(k)?v|1<<i:v,0));
 if(pulse>0){p[0]|=8;pulse--}
 let i=0;
 for(let g of navigator.getGamepads?.()||[]){
  if(!g||i>=4)continue;
  [0,2,8,9,12,13,14,15,1,3,4,5].forEach((b,j)=>{if(g.buttons[b]?.pressed)p[i]|=1<<j});
  if(g.axes[1]<-.45)p[i]|=16;if(g.axes[1]>.45)p[i]|=32;
  if(p[i]&&!ac)unlock();i++
 }
 document.querySelectorAll('.port').forEach((e,i)=>e.classList.toggle('active',!!p[i]));
 return p
}
function save(){
 if(!deck?.dirty)return;
 try{localStorage.setItem('pts1-'+deck.id,btoa(String.fromCharCode(...deck.save)));deck.dirty=false}
 catch{saveError=' • Save unavailable'}
}
async function mount(data,n){
 const version=++mountVersion;
 const wasPaused=paused;
 playingLoad=false;
 let next;
 try{
  if(data?.[3]===50){
   pause(true);playingLoad=true;render();
   next=await mountPts2(data,audio);
   if(mountVersion!==version)return;
  }else if(data)next=new Deck(data,audio);
 }catch(e){
  if(mountVersion!==version)return;
  playingLoad=false;pause(wasPaused);
  alert(e.message);$('tray').selectedIndex=index;return;
 }
 playingLoad=false;
 save();saveCartridge();cartridge?.dispose?.();cartridge=null;
 can.width=next?.width??W;can.height=H;lag=0;frameCount=0;cartAudioTime=0;$('bp').value='';
 img=pixels=null;
 audio('stop');media=data;deck=next;index=n;error=saveError='';pulse=0;keys.clear();
 $('tray').selectedIndex=n;$('title').textContent=deck?.title||'Tray open';
 $('help').textContent=n===0?'Fly through 20 rings. Use any other port’s keys to join mid-flight. Gamepads work too.':
  n===1?'Hold a key or gamepad button on each port to reveal its plane.':
  n===ASSET_CHECK?'X requests a new screen asset. Enter switches between chip music and CD music. Right Shift asks for Disc 2. Watch the SNES scene while the drive reads.':
  n===DIAGNOSTIC?'Press any mapped controller button to test its port. Enter toggles CD audio. C switches tracks. The SNES draws the scrolling layer, sprite and scanline colors.':
  'Load a PTS1 or PTS2 disc with Open disc…';
 if(deck)try{const s=localStorage.getItem('pts1-'+deck.id);if(s&&s.length===43692)deck.save.set(decode(s))}catch{saveError=' • Save unavailable'}
 ctx.clearRect(0,0,W,H);pause(false);render();
}
function pause(v){
 paused=v;$('pause').textContent=v?'Resume':'Pause';
 if(ac){if(v)ac.suspend();else ac.resume()}
 render()
}
function render(){
 renderDrive();
 if(playingLoad){
  $('msg').hidden=false;$('msg').textContent='Starting the SNES core…';
  return;
 }
 if(cartridge){
  const msg=error||(paused?'Paused':'');
  $('msg').hidden=!msg;$('msg').textContent=msg;
  $('status').textContent=error?'Fault':paused?'Paused':'Cartridge';
  $('meter').textContent='SNES CARTRIDGE  /  '+cartridge.fps.toFixed(1)+' Hz'+saveError;
  $('stats').textContent='Frame '+frameCount+'  /  '+can.width+' × '+can.height;
  $('instruction').disabled=$('bp').disabled=true;
  return;
 }
 $('instruction').disabled=$('bp').disabled=typeof deck?.cpu.stepInstruction!=='function';
 let msg=error||(!deck?'No disc':paused?'Paused':!deck.flips&&deck.format==='PTS1'?'Reading disc…':'');
 $('msg').hidden=!msg;$('msg').textContent=msg;
 $('status').textContent=!deck?'Empty':error?'Fault':paused?'Paused':deck.requestedDisc?'Waiting for disc':deck.job?'Reading':'Ready';
 $('meter').textContent=deck?'LBA '+String(deck.head).padStart(5,'0')+'  /  '+(deck.cdAudio?.number?'CD-DA '+String(deck.cdAudio.number).padStart(2,'0')+'  /  '+(deck.cdAudio.position/44100).toFixed(2)+' s':track?'CD-DA 02':'DATA 01')+saveError:'Offline';
 $('stats').textContent=deck?'Frame '+deck.frame+'   PC $'+(deck.cpu.pc*(deck.format==='PTS1'?4:1)).toString(16)+'   '+(deck.state||'boot')+'\n'+Array.from(deck.cpu.r,(v,i)=>'R'+String(i).padStart(2,'0')+' '+v.toString(16).padStart(8,'0')+(i%2?'\n':'   ')).join(''):'No media';
}
function paintDeck(){
 if(!img||img.width!==deck.width){
  can.width=deck.width;can.height=H;
  img=ctx.createImageData(deck.width,H);pixels=new Uint32Array(img.data.buffer);
 }
 deck.scan(pixels);ctx.putImageData(img,0,0);
}
function tick(){
 if(error||playingLoad)return;
 if(cartridge){
  try{
   cartridge.tick(pads());
   paintCartridge();
   playCoreAudio(cartridge.audio(),cartridge.sampleRate);
   if(++frameCount%60===0)saveCartridge();
  }catch(e){error=e.message;pause(true)}
  return;
 }
 if(!deck)return;
 try{
  deck.tick(pads());save();
  playCoreAudio(deck.host.audio?.()||[],deck.host.sampleRate);
  paintDeck();
  if(deck.state==='break')pause(true);
 }
 catch(e){error=e.message;audio('stop');pause(true)}
}
let last=0,lag=0,frameCount=0;
function loop(now){
 lag+=Math.min(66,now-last);last=now;
 const interval=1000/(cartridge?.fps||60);
 while(lag>=interval){if(!paused)tick();lag-=interval}
 if(!paused&&(deck?.frame%8===0||pulse||deck?.flips===1||cartridge&&frameCount%8===0))render();
 requestAnimationFrame(loop)
}
function start(){if(!deck&&!cartridge)return;unlock();pause(false);pulse=cartridge||deck.flips?3:deck.format==='PTS2'?5:90}
$('start').onclick=can.onclick=start;
$('pause').onclick=()=>pause(!paused);$('step').onclick=()=>{pause(true);tick();render()};
$('instruction').onclick=()=>{
 if(!deck?.cpu.stepInstruction)return;
 pause(true);
 try{
  deck.state=deck.cpu.stepInstruction();
  deck.cost+=deck.cpu.used;
  paintDeck();
 }catch(e){error=e.message}
 render();
};
$('bp').onchange=()=>{
 if(!deck?.cpu.stepInstruction)return;
 const value=$('bp').value.trim().replace(/^[$]|^0x/i,'');
 const address=/^[0-9a-f]{1,8}$/i.test(value)?parseInt(value,16):null;
 deck.cpu.breakAt=address!==null&&address%4===0?address:null;
 $('bp').value=deck.cpu.breakAt===null?'':deck.cpu.breakAt.toString(16);
};
$('reset').onclick=()=>{if(cartridge){saveCartridge();cartridge.reset();frameCount=0;pause(false)}else mount(media,index)};$('full').onclick=()=>$('screen').requestFullscreen();
$('sound').onclick=()=>{unlock();muted=!muted;output.gain.value=muted?0:.65;$('sound').textContent=muted?'Sound off':'Sound on'};
$('open-disc').onclick=()=>$('file').click();
$('tray').onchange=()=>{
 const tray=$('tray'), choice=tray.selectedIndex;
 tray.blur();
 if(choice===FILE||choice===CART){
  tray.selectedIndex=index;
  $(choice===CART?'cartfile':'file').click();
  return;
 }
 const imageIndex=new Map([[0,0],[1,1],[DIAGNOSTIC,2],[ASSET_CHECK,3]]).get(choice);
 mount(imageIndex===undefined?null:decode(images[imageIndex]),choice);
};
$('file').onchange=async e=>{let f=e.target.files[0];if(f)mount(new Uint8Array(await f.arrayBuffer()),2);e.target.value=''};
$('cartfile').onchange=async e=>{const f=e.target.files[0];if(f)await mountCartridge(new Uint8Array(await f.arrayBuffer()),f.name);e.target.value=''};
window.addEventListener('pagehide',()=>{save();saveCartridge()});
window.onkeydown=e=>{
 if(e.target.tagName==='INPUT'||(e.target.tagName==='SELECT'&&e.code!=='Enter')||e.ctrlKey||e.metaKey||e.altKey)return;
 if(e.code==='Space'){e.preventDefault();if(!e.repeat)pause(!paused);return}
 if(map.some(a=>a.includes(e.code))){e.preventDefault();keys.add(e.code);if(!e.repeat){if(e.code==='Enter')start();else unlock()}}
};
window.onkeyup=e=>keys.delete(e.code);window.onblur=()=>keys.clear();
document.onvisibilitychange=()=>{if(document.hidden&&deck)pause(true)};
wireDrive();
mount(decode(images[3]),ASSET_CHECK);requestAnimationFrame(loop)
