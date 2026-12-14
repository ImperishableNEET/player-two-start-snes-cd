'use strict';
// Headless SNES-CD runner: node run.cjs <kit> <disc> [--frames N] [--shots a,b,c] [--raw out.rgba] [--every 2] [--pad tick:mask,...]
const path=require('path'),fs=require('fs');
const kit=path.resolve(process.argv[2]);
require(path.join(kit,'r3000'));
const {createR3000}=require(path.join(kit,'r3000-bus'));
const {Deck}=require(path.join(kit,'machine'));
const disc=fs.readFileSync(process.argv[3]);
const opt={frames:600,shots:[],raw:null,every:2,stats:null};
for(let i=4;i<process.argv.length;i++){
  const a=process.argv[i],v=process.argv[i+1];
  if(a==='--frames'){opt.frames=+v;i++}
  else if(a==='--shots'){opt.shots=v.split(',').map(Number);i++}
  else if(a==='--raw'){opt.raw=v;i++}
  else if(a==='--every'){opt.every=+v;i++}
  else if(a==='--stats'){opt.stats=v;i++}
}
const deck=new Deck(disc,()=>{},(_rom,mem)=>({vram:new Uint8Array(65536),tick(){mem[8]=(mem[8]+1)&255;}}),createR3000);
const out={w:0,buf:null};
function frameRGBA(){
  const w=deck.width||256;
  if(out.w!==w){out.w=w;out.buf=new Uint32Array(w*224);}
  deck.scan(out.buf);
  return {w,data:Buffer.from(out.buf.buffer)};
}
const rawFd=opt.raw?fs.openSync(opt.raw,'w'):null;
let cdStart=null,lastFlips=0,flipTicks=[],maxCarry=0,t0=Date.now();
for(let f=0;f<opt.frames;f++){
  deck.tick([0,0,0,0]);
  if(cdStart===null&&deck.cdAudio&&deck.cdAudio.active)cdStart=f;
  if(deck.flips!==lastFlips){flipTicks.push(f);lastFlips=deck.flips;}
  maxCarry=Math.max(maxCarry,deck.cost);
  if(rawFd&&cdStart!==null&&(f-cdStart)%opt.every===0){const {w,data}=frameRGBA();if(w!==320)throw Error('capture expects 320 wide, got '+w);fs.writeSync(rawFd,data);}
  if(opt.shots.includes(f)){const {w,data}=frameRGBA();fs.writeFileSync(path.join(path.dirname(process.argv[3]),`shot-${f}.rgba`),data);fs.writeFileSync(path.join(path.dirname(process.argv[3]),`shot-${f}.json`),JSON.stringify({w}));}
}
if(rawFd)fs.closeSync(rawFd);
const gaps=flipTicks.slice(1).map((t,i)=>t-flipTicks[i]);
const hist={};gaps.forEach(g=>hist[g]=(hist[g]||0)+1);
const info={frames:opt.frames,wallMs:Date.now()-t0,cdStart,flips:deck.flips,gapHist:hist,maxCarry,width:deck.width,state:deck.state,boot:deck.bootReadyFrame};
console.log(JSON.stringify(info));
if(opt.stats)fs.writeFileSync(opt.stats,JSON.stringify({...info,flipTicks}));
