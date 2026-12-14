const assert=require('node:assert/strict'),fs=require('node:fs');
global.FieldCPU=require('./cpu').FieldCPU;
const {Deck}=require('./machine');
const bytes=fs.readFileSync('Sunward.ptscd');
assert.throws(()=>new Deck(bytes.subarray(0,4096)));
const plays=[],d=new Deck(bytes,(t,m,p)=>plays.push([t,p]));
d.tick();assert(d.job);assert.equal(d.head,0);
for(let i=0;i<6;i++)d.tick();
assert.equal(d.head,0);d.tick();assert.equal(d.head,18);
while(!d.flips&&d.frame<160)d.tick();
assert.equal(d.head,d.end/2048);assert.equal(d.flips,1);
d.tick([8,0,0,0]);
for(let i=0;i<2700;i++){
 let pads=Array.from({length:4},(_,j)=>{
  const y=d.mem[16+j*4],target=d.cpu.r[12]+5;
  return Math.abs(y-target)<2?1:y<target?32:16
 });
 d.tick(pads);
}
assert.equal(d.cpu.r[13],0);
for(let i=0;i<4;i++){
 assert.equal(d.mem[32+i*4],20);
 assert.equal(d.host.vram[36+i*8],3);
 assert.equal(d.host.vram[37+i*8],1);
}
assert.equal(d.save[0],20);assert.equal(plays.filter(x=>x[0]==='voice').length,80);
assert.equal(plays[0][0],'track');
d.tick([8,0,0,0]);d.tick();assert.equal(d.cpu.r[13],20);assert.equal(d.mem[32],0);
d.r.set([0,0,0,2097150,10],4);
assert.throws(()=>d.write(0xffff0000,2),/DMA/);
const diag=new Deck(fs.readFileSync('Port Check.ptscd'));
for(let i=0;i<100;i++)diag.tick([1,2,4,8]);
assert.deepEqual([...diag.mem.slice(0,8)],[1,0,2,0,4,0,8,0]);
assert.equal(diag.video[diag.front*256*224+80*256+128],0x5db9);
console.log('PASS • disc, DMA, supervisor, four perfect races, score carry, audio, replay, polygon');
