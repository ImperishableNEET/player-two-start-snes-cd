const bindings={ArrowLeft:64,ArrowRight:128,ArrowUp:16,ArrowDown:32,KeyA:64,KeyD:128,KeyW:16,KeyS:32,KeyZ:1,Space:1,KeyC:256,KeyX:2,ShiftLeft:2,ShiftRight:2,KeyV:512,Backspace:4};
const pressed=new Map();
let sectionPulse=0;
const buttons=[0,2,8,9,12,13,14,15,1,3,4,5];
function firstPad(){
 for(const pad of navigator.getGamepads?.()||[])if(pad)return pad;
}
function pads(){
 let bits=0;
 for(const value of pressed.values())bits|=value;
 const g=firstPad();
 if(g){
  for(let i=0;i<buttons.length;i++)if(g.buttons[buttons[i]]?.pressed)bits|=1<<i;
  const [x,y]=g.axes;
  if(x<-.45)bits|=64;
  if(x>.45)bits|=128;
  if(y<-.45)bits|=16;
  if(y>.45)bits|=32;
  if(bits&&!ac)unlock();
 }
 if(pulse>0){bits|=8;pulse--}
 if(sectionPulse>0){bits|=3076;sectionPulse--}
 return [bits,0,0,0];
}
function menu(){
 if(deck&&new Int32Array(deck.mem.buffer,0x1e0000,5)[4])start();
 else if(deck)pause(!paused);
}
window.onkeydown=e=>{
 if(e.metaKey||e.ctrlKey||e.altKey)return;
 if(e.code==='Enter'||e.code==='KeyP'){
  e.preventDefault();if(!e.repeat){unlock();menu()}return;
 }
 if(bindings[e.code]){
  e.preventDefault();pressed.set(e.code,bindings[e.code]);if(!e.repeat)unlock();
 }
};
window.onkeyup=e=>pressed.delete(e.code);
window.onblur=()=>pressed.clear();
for(const button of document.querySelectorAll('[data-pad]')){
 button.onpointerdown=e=>{
  e.preventDefault();button.setPointerCapture(e.pointerId);unlock();
  pressed.set(e.pointerId,+button.dataset.pad);
 };
 button.onlostpointercapture=e=>pressed.delete(e.pointerId);
}
let previousStart=false;
function pollMenu(){
 const g=firstPad();
 const down=!!g?.buttons[9]?.pressed;
 if(down&&!previousStart){unlock();menu()}
 previousStart=down;
 requestAnimationFrame(pollMenu);
}
requestAnimationFrame(pollMenu);


const sectionButton=document.getElementById('section');
sectionButton.onclick=()=>{
 if(!deck?.flips)return;
 sectionPulse=12;
 unlock();pause(false);
};
