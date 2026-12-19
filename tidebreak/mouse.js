// Port 2 carries accumulated yaw so a slow picture never drops movement.
// Skip opposing d-pad bits. Port 3 counts short taps between guest polls.
let yaw=0, fractional=0, buttons=0, shots=0, jumps=0;
const captured=()=>document.pointerLockElement===can;
function mousePad(p){
 p[0]|=buttons;
 p[1]=(yaw&31)|((yaw&32)<<1)|((yaw&960)<<2);
 p[2]=0x800|shots|(jumps<<8);
 return p;
}
function releaseMouse(){
 buttons=0; fractional=0;
 if(captured())document.exitPointerLock();
}
function resetMouse(){
 releaseMouse(); yaw=shots=jumps=0;
}
function mouseHint(){
 $('mouse-help').textContent=captured()?'Esc releases mouse':'Click view to capture mouse';
}
document.addEventListener('pointerlockchange',()=>{
 buttons=0;fractional=0;mouseHint();
});
document.addEventListener('pointerlockerror',()=>{
 $('mouse-help').textContent='Mouse capture blocked. Open in a regular browser tab.';
});
document.addEventListener('mousemove',e=>{
 if(!captured()||paused||!Number.isFinite(e.movementX))return;
 fractional+=e.movementX*0.75;
 const step=Math.trunc(fractional);
 fractional-=step;yaw=(yaw+step)&1023;
});
can.onclick=null;
can.addEventListener('mousedown',async e=>{
 if(!deck||playingLoad||error)return;
 if(!captured()){
  if(e.button!==0)return;
  e.preventDefault();unlock();pause(false);
  try{await can.requestPointerLock()}
  catch{$('mouse-help').textContent='Mouse capture blocked. Open in a regular browser tab.'}
  return;
 }
 if(paused)return;
 e.preventDefault();
 if(e.button===0){buttons|=1;shots=(shots+1)&15}
 if(e.button===2){buttons|=256;jumps=(jumps+1)&7}
});
window.addEventListener('mouseup',e=>{
 if(e.button===0)buttons&=~1;
 if(e.button===2)buttons&=~256;
});
can.addEventListener('contextmenu',e=>e.preventDefault());
window.addEventListener('blur',releaseMouse);
document.addEventListener('visibilitychange',()=>{if(document.hidden)releaseMouse()});
mouseHint();
