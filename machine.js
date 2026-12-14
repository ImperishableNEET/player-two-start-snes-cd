'use strict';
const W=256,H=224,S=2048,clock=21477000;
function check(ok,msg){if(!ok)throw Error(msg)}
const rgb=new Uint32Array(32768);
for(let i=0;i<32768;i++)rgb[i]=0xff000000|(i&31)*255/31|((i>>5&31)*255/31<<8)|((i>>10)*255/31<<16);

// The host sees a byte-wide cartridge bus. The accelerator sees word registers.
// A send writes the receiving side's latch and raises an event until it is acknowledged.
const HANDS_HOST_REGS=0x5ff0,HANDS_ACCEL_REGS=0xffff0080;
const HANDS_MAIL=1,HANDS_CD=2,HANDS_DMA=4,HANDS_MEDIA=8;
class HandsBridge {
 constructor(ram){
  check(ram instanceof Uint8Array&&ram.length===0x200000,'H.A.N.D.S. requires 2 MiB shared RAM');
  this.ram=ram;
  this.page=0;
  this.hostData=0;
  this.accelData=0;
  this.hostEvent=0;
  this.accelEvent=0;
  this.hostMask=0;
  this.accelMask=0;
 }
 get hostIRQ(){return (this.hostEvent&this.hostMask)!==0}
 get accelIRQ(){return (this.accelEvent&this.accelMask)!==0}
 hostRead(address){
  if(address>=0x6000&&address<=0x7fff)return this.ram[(this.page<<13)+(address&0x1fff)];
  const offset=address-HANDS_HOST_REGS;
  if(offset>=0&&offset<4)return this.hostData>>>(8*offset)&255;
  switch(offset){
   case 8:return this.page;
   case 9:return this.hostEvent;
   case 10:return this.hostMask;
   case 12:return +this.hostIRQ;
   default:return 0;
  }
 }
 hostWrite(address,value){
  value&=255;
  if(address>=0x6000&&address<=0x7fff){
   const at=(this.page<<13)+(address&0x1fff);
   if(at<0x80||at>=0x100)this.ram[at]=value;
   return;
  }
  const offset=address-HANDS_HOST_REGS;
  if(offset>=4&&offset<8){
   const shift=8*(offset-4);
   this.accelData=(this.accelData&~(255<<shift)|value<<shift)>>>0;
   return;
  }
  switch(offset){
   case 8:this.page=value;break;
   case 10:this.hostMask=value&15;break;
   case 11:this.hostEvent&=~value;break;
   case 12:if(value&1)this.accelEvent|=HANDS_MAIL;break;
  }
 }
 accelRead(offset){
  switch(offset){
   case 0:return this.accelData;
   case 8:return this.accelEvent;
   case 12:return this.accelMask;
   case 20:return +this.accelIRQ;
   default:return 0;
  }
 }
 accelWrite(offset,value){
  switch(offset){
   case 4:this.hostData=value>>>0;break;
   case 12:this.accelMask=value&15;break;
   case 16:this.accelEvent&=~value;break;
   case 20:if(value&1)this.hostEvent|=HANDS_MAIL;break;
  }
 }
 signal(event){
  this.hostEvent|=event;
  this.accelEvent|=event;
 }
}

const SHARED_HEAD=1,SPINUP_FRAMES=30;
const CD_AUDIO_TICK=735,CD_AUDIO_CAPACITY=240*CD_AUDIO_TICK,CD_AUDIO_PRIME=180*CD_AUDIO_TICK,
 CD_AUDIO_MAX_DEFER_TICKS=18;
const DRIVE_IDLE=0,DRIVE_OPEN=1,DRIVE_SPINUP=2,DRIVE_SEEK_DATA=3,
 DRIVE_READ_DATA=4,DRIVE_SEEK_AUDIO=5,DRIVE_PLAY_AUDIO=6;
const READ_PENDING=0,READ_COMPLETE=1,READ_CANCELLED=2,READ_UNAVAILABLE=3,
 READ_INVALID=4,READ_BUSY=5;

function decodeDisc(bytes,allowContinuation=false){
 check(bytes instanceof Uint8Array&&bytes.length>=S,'Short disc');
 const header=new DataView(bytes.buffer,bytes.byteOffset);
 const word=offset=>header.getUint32(offset,true);
 const format=String.fromCharCode(...bytes.subarray(0,4));
 check(format==='PTS1'||format==='PTS2','Expected a PTS1 or PTS2 disc');
 const mediaRevision=format==='PTS2'?word(28):0;
 check(mediaRevision===0||mediaRevision===SHARED_HEAD,'Unsupported PTS2 drive revision');
 const code=word(4),host=word(8),end=word(12)*S,samples=word(16),id=word(20);
 const setId=mediaRevision?word(476):0;
 check(!mediaRevision||id&&setId,'Rev 3 discs need nonzero media and set IDs');
 const bootFlags=mediaRevision?word(480):0;
 const bufferedAudio=mediaRevision?word(484):0;
 check(bufferedAudio<=1,'Invalid CD audio buffer flag');
 check(bootFlags<=1&&(!bootFlags||code>=36&&code<=512*1024),'Invalid resident boot image');
 const continuation=allowContinuation&&mediaRevision&&code===0&&host===0;
 check((continuation||code>0&&code%4===0&&host>0)&&S+code+host<=end
  &&end+samples*4===bytes.length,'Invalid track directory');
 const title=new TextDecoder().decode(bytes.subarray(32,80)).split('\0')[0];
 return {header,format,mediaRevision,code,host,end,samples,id,setId,title,bootFlags,bufferedAudio};
}

function cdAudioType(){
 return typeof module==='undefined'?DiscAudio:require('./cd-audio').DiscAudio;
}

// Cartridge supervisor runs a small native 65C816 instruction subset in 8-bit mode.
class Host {
 constructor(rom,bridge){
  this.rom=rom;this.bridge=bridge;this.pc=this.a=0;this.wram=new Uint8Array(131072);
  this.vram=new Uint8Array(65536);this.va=0;
  this.sp=255;this.flags=0x34;
 }
 read(a,pads){
  if(a>=0x4218&&a<0x4220)return pads[(a-0x4218)>>1]>>(8*(a&1))&255;
  if(a>=HANDS_HOST_REGS&&a<0x8000)return this.bridge.hostRead(a);
  return this.wram[a];
 }
 write(a,v){
  if(a===0x2116)this.va=this.va&65280|v;
  else if(a===0x2117)this.va=this.va&255|v<<8;
  else if(a===0x2118)this.vram[this.va++&65535]=v;
  else if(a>=HANDS_HOST_REGS&&a<0x8000)this.bridge.hostWrite(a,v);
  else this.wram[a]=v;
 }
 push(value){this.wram[0x100+this.sp]=value;this.sp=(this.sp-1)&255}
 pop(){this.sp=(this.sp+1)&255;return this.wram[0x100+this.sp]}
 enterIRQ(){
  check(this.rom.length>=0x8000,'Missing supervisor IRQ vector at $FFFE');
  const address=0x8000+this.pc;
  this.push(address>>8);
  this.push(address);
  this.push(this.flags&~0x10);
  this.flags=(this.flags&~8)|4;
  this.pc=(this.rom[0x7ffe]|this.rom[0x7fff]<<8)-0x8000;
 }
 tick(pads){
  const next=()=>{check(this.pc>=0&&this.pc<this.rom.length,'Supervisor fetch');return this.rom[this.pc++]};
  for(let i=0;i<8192;i++){
   if(this.bridge.hostIRQ&&!(this.flags&4))this.enterIRQ();
   switch(next()){
    case 0xad:this.a=this.read(next()|next()<<8,pads);break;
    case 0xa9:this.a=next();break;
    case 0x8d:this.write(next()|next()<<8,this.a);break;
    case 0x49:this.a^=next();break;
    case 0x29:this.a&=next();break;
    case 0x09:this.a|=next();break;
    case 0x80:{let d=next()<<24>>24;this.pc+=d;break}
    case 0x4c:this.pc=(next()|next()<<8)-32768;break;
    case 0x58:this.flags&=~4;break;
    case 0x78:this.flags|=4;break;
    case 0x40:this.flags=this.pop()|0x30;this.pc=(this.pop()|this.pop()<<8)-32768;break;
    case 0xcb:return;
    default:throw Error('Unsupported supervisor instruction');
   }
  }
 }
}
class Deck {
 constructor(bytes,sound=()=>{},hostFactory,cpuFactory){
  const {header,format,mediaRevision,code,host,end,samples,id,setId,title,bootFlags,bufferedAudio}=decodeDisc(bytes);
  this.format=format;
  check(this.format!=='PTS2'||typeof hostFactory==='function','PTS2 needs a full SNES core');
  check(this.format!=='PTS2'||typeof cpuFactory==='function','PTS2 needs an R3000 accelerator core');
  this.end=end;this.samples=samples;
  this.title=this.mediaTitle=title;
  this.id=this.mediaId=id;this.setId=setId;this.disc=bytes;this.sound=sound;
  this.mediaRevision=mediaRevision;
  this.residentBoot=!!bootFlags;
  this.requestedDisc=0;this.mediaGeneration=mediaRevision?1:0;this.spinup=0;
  this.audioSeek=null;this.readResult=READ_PENDING;this.cdHoldFrames=0;
  this.bufferedAudio=!!bufferedAudio;
  this.audioQueued=this.audioReadPosition=this.cdBufferUnderruns=0;
  this.frame=this.head=this.words=this.cost=0;this.job=null;this.dma=null;
  this.r=new Uint32Array(32);
  const program=bytes.slice(S,S+code);
  this.cpu=this.format==='PTS2'?cpuFactory(program,this):new FieldCPU(program,this);
  check(this.cpu&&typeof this.cpu.run==='function'&&this.cpu.data instanceof DataView
   &&this.cpu.data.byteLength===0x200000&&this.cpu.data.buffer===this.cpu.ram?.buffer
   &&this.cpu.data.byteOffset===this.cpu.ram.byteOffset,'Invalid accelerator core');
  this.mem=this.cpu.ram;this.dv=this.cpu.data;
  this.bridge=new HandsBridge(this.mem);
  const hostROM=bytes.slice(S+code,S+code+host);
  this.host=this.format==='PTS2'?hostFactory(hostROM,this.mem,this.bridge):new Host(hostROM,this.bridge);
  check(this.host&&typeof this.host.tick==='function'&&this.host.vram instanceof Uint8Array
   &&this.host.vram.length===65536,'Invalid SNES host');
  this.video=new Uint16Array(262144);this.front=0;this.width=W;this.rasterStride=320;this.rasterWidth=320;this.rasterHeight=200;
  this.pcm=new Uint8Array(262144);this.save=new Uint8Array(32768);
  this.banks=[this.mem,new Uint8Array(this.video.buffer),this.pcm,this.save,this.host.vram];
  this.dirty=false;this.flips=0;
  this.cdAudio=this.format==='PTS2'?new (cdAudioType())(this,header,true):null;
  this.ppuLines=this.format==='PTS2'?64:0;
  this.ppuKey=-1;
  if(this.residentBoot){
   this.bootBytes=code;
   this.bootReadyFrame=null;
   this.job={lba:1,n:Math.ceil(code/S),dst:0x2000,delay:this.seekDuration(1),phase:0,left:code};
  }
 }
 read(a){
  check(a%4===0&&a>=0xffff0000&&a<=(this.mediaRevision?0xffff00b8:0xffff0098),'Invalid register');
  if(a>=0xffff009c){
   switch(a-0xffff009c){
    case 0:return this.mediaId;
    case 4:return this.requestedDisc;
    case 8:return this.driveState;
    case 12:return this.head;
    case 16:return this.driveWait;
    case 20:return this.mediaGeneration;
    case 24:return this.readResult;
    case 28:return this.cdHoldFrames;
   }
  }
  if(a===0xffff0098)return this.dma?.remaining||0;
  if(a>=HANDS_ACCEL_REGS)return this.bridge.accelRead(a-HANDS_ACCEL_REGS);
  if(this.cdAudio&&a>=0xffff0060&&a<=0xffff0074){
   const cd=this.cdAudio;
   const track=cd.tracks[cd.number-2];
   const transportFlags=this.mediaRevision?(cd.active&&!cd.emitting?8:0)+(cd.emitting?16:0):0;
   return [cd.number,cd.position,+!!cd.number+2*(+cd.done)+4*(+cd.loop)+transportFlags,
    track?.frames||0,cd.tracks.length,cd.voices.reduce((bits,voice,slot)=>bits|(voice?1<<slot:0),0)][(a-0xffff0060)/4];
  }
  let i=(a&127)>>2;
  return i===0?this.frame:i===1?+!!this.job:i===2?this.head:this.r[i];
 }
 write(a,v){
  check(a%4===0&&a>=0xffff0000&&a<=(this.mediaRevision?0xffff00b8:0xffff0098),'Invalid register');
  if(a>=0xffff009c)return;
  if(a>=HANDS_ACCEL_REGS){this.bridge.accelWrite(a-HANDS_ACCEL_REGS,v);return}
  const r=this.r,i=(a&127)>>2;r[i]=v;
  if(i)return;
  switch(v){
   case 1:{
    const [lba,n,dst]=r.slice(4,7);
    if(this.mediaRevision){this.requestRead(lba,n,dst);break}
    check(!this.job&&n&&((lba+n)*S<=this.end)&&dst+n*S<=this.mem.length,'Bad CD read');
    this.job={lba,n,dst,delay:lba===this.head?0:6,phase:0};break
   }
   case 2:this.transfer(false);break;
   case 3:this.blit();break;
   case 4:this.front^=1;this.flips++;break;
   case 5:
    check(this.samples>0,'Missing track');
    if(this.cdAudio)this.cdAudio.play(2,0,!!r[4]);else this.sound('track',this,r[4]);
    break;
   case 6:{
    const [slot,start,n,hz,vol,loop,pan]=r.slice(4,11);
    check(slot<16&&n&&start+n<=this.pcm.length&&hz>=1000&&hz<=48000,'Bad sample');
    const config={slot,start,n,hz,vol,loop,pan};
    if(this.cdAudio){check(vol<=255&&pan<=255,'Bad voice mix');this.cdAudio.trigger(config)}
    else this.sound('voice',this,config);
    break
   }
   case 7:if(this.cdAudio)this.cdAudio.stopAll();else this.sound('stop',this);break;
   case 8:this.triangle();break;
   case 9:this.transfer(true);break;
   case 10:this.texturedTriangle();break;
   case 11:check(this.cdAudio,'PTS2 audio command');this.cdAudio.play(r[4],r[5],!!r[6]);break;
   case 12:check(this.cdAudio,'PTS2 audio command');this.cdAudio.stop();break;
   case 13:check(this.cdAudio,'PTS2 audio command');this.cdAudio.mix(r[4],r[5],r[6]);break;
   case 14:check(this.cdAudio,'PTS2 audio command');this.cdAudio.stopVoice(r[4]);break;
   case 15:
    check(this.format==='PTS2'&&r[4]<=H&&(r[5]<=32767||r[5]===65535),'Invalid PPU composite mode');
    this.ppuLines=r[4];this.ppuKey=r[5]===65535?-1:r[5];break;
   case 19:{
    const [stride,width,height]=r.slice(4,7);
    check(this.format==='PTS2'&&stride>=1&&stride<=4096&&width>=1&&width<=640&&height>=1&&height<=480&&stride>=width,'Invalid raster target');
    this.rasterStride=stride;this.rasterWidth=width;this.rasterHeight=height;break;
   }
   case 20:
    check(this.format==='PTS2'&&(r[4]===256||r[4]===320),'Invalid display mode width');
    if(r[4]!==this.width){this.width=r[4];this.video.fill(0);}
    break;
   case 17:this.indexedFrame();break;
   case 18:this.indexedBatch();break;
   case 16:
    check(this.mediaRevision&&r[4]!==0,'Rev 3 disc request needs a media ID');
    this.requestedDisc=r[4];
    this.ejectDisc();
    break;
   default:throw Error('Unknown command '+v)
  }
 }
 get driveState(){
  if(!this.disc)return DRIVE_OPEN;
  if(this.spinup)return DRIVE_SPINUP;
  if(this.job&&!this.job.audioReserve)return this.job.delay?DRIVE_SEEK_DATA:DRIVE_READ_DATA;
  if(this.cdAudio?.active)return this.cdAudio.emitting?DRIVE_PLAY_AUDIO:DRIVE_SEEK_AUDIO;
  return DRIVE_IDLE;
 }
 get driveWait(){
  if(this.spinup)return this.spinup;
  if(this.job&&!this.job.audioReserve)return this.job.delay;
  if(this.job?.audioReserve)return this.audioSeek??0;
  if(this.cdAudio?.active&&!this.cdAudio.emitting)return this.audioSeek??this.seekDuration(this.cdAudio.sector);
  return 0;
 }
 seekDuration(target){
  return this.head===target?0:6+Math.min(24,Math.floor(Math.abs(target-this.head)/450));
 }
 requestRead(lba,n,dst){
  if(!this.disc||this.spinup)this.readResult=READ_UNAVAILABLE;
  else if(this.job)this.readResult=READ_BUSY;
  else if(!n||(lba+n)*S>this.end||dst+n*S>this.mem.length)this.readResult=READ_INVALID;
  else{
   this.readResult=READ_PENDING;
   this.job={lba,n,dst,delay:this.seekDuration(lba),phase:0};
   if(this.bufferedAudio){
    // Let a low queue refill before moving the head away from the track.
    const needed=Math.min(220,65+Math.ceil(n*2/5))*CD_AUDIO_TICK;
    if(this.cdAudio.emitting&&this.audioQueued<needed){
     this.job.audioReserve=needed;
     this.job.audioDeadline=this.frame+CD_AUDIO_MAX_DEFER_TICKS;
    }
    else this.audioSeek=null;
   }else this.scheduleAudio();
  }
 }
 scheduleAudio(){
  this.cdAudio.hold();
  this.clearAudioBuffer();
 }
 clearAudioBuffer(){
  this.audioSeek=null;
  this.audioQueued=0;
  this.audioReadPosition=this.cdAudio.position;
 }
 ejectDisc(){
  check(this.mediaRevision,'This disc session does not support live media changes');
  if(!this.disc)return;
  if(this.job){
   this.job=null;
   this.readResult=READ_CANCELLED;
   if(this.bootReadyFrame===null)this.bootFailed=true;
   this.bridge.signal(HANDS_CD);
  }
  this.cdAudio.stop();
  this.cdAudio.tracks=[];
  this.head=this.spinup=this.mediaId=this.end=this.samples=0;
  this.mediaTitle='';
  this.disc=null;
  this.audioSeek=null;
  this.mediaGeneration++;
  this.bridge.signal(HANDS_MEDIA);
 }
 swapDisc(bytes){
  check(this.mediaRevision,'This disc session does not support live media changes');
  const media=decodeDisc(bytes,true);
  check(media.mediaRevision===this.mediaRevision&&media.setId===this.setId,'Disc belongs to a different set');
  check(!this.requestedDisc||media.id===this.requestedDisc,'This is not the requested disc');
  // Validate the whole directory before changing any guest-visible state.
  const tracks=cdAudioType().decodeTracks(media.header,true,media.samples,media.end/S);
  this.ejectDisc();
  this.disc=bytes;
  this.end=media.end;
  this.samples=media.samples;
  this.mediaTitle=media.title;
  this.mediaId=media.id;
  this.cdAudio.tracks=tracks;
  this.bufferedAudio=!!media.bufferedAudio;
  this.spinup=SPINUP_FRAMES;
  this.mediaGeneration++;
 }
 tickSharedDrive(){
  const audio=this.cdAudio;
  if(this.spinup){
   this.spinup--;
   if(!this.spinup){
    this.requestedDisc=0;
    this.bridge.signal(HANDS_MEDIA);
   }
   audio.tick(false);
   return 0;
  }
  if(this.bufferedAudio)return this.tickBufferedDrive();
  if(this.job){
   if(audio.active)this.cdHoldFrames++;
   const bytes=this.tickData();
   audio.tick(false);
   return bytes;
  }
  if(!audio.active){
   audio.tick(false);
   return 0;
  }
  if(!audio.emitting){
   if(this.audioSeek===null)this.audioSeek=this.seekDuration(audio.sector);
   if(this.audioSeek){
    this.audioSeek--;
    audio.tick(false);
    return 0;
   }
   this.head=audio.sector;
   audio.resume();
   // Output begins at exactly the guest cursor on the release tick.
   audio.tick(false);
   return 0;
  }
  const track=audio.tracks[audio.number-2];
  const wrapped=audio.tick();
  if(wrapped||audio.done)this.head=track.lba+Math.ceil(track.frames/588);
  else this.head=audio.sector;
  if(wrapped)this.scheduleAudio();
  return 0;
 }
 fillAudioBuffer(audio){
  const track=audio.tracks[audio.number-2];
  if(this.audioQueued>=CD_AUDIO_CAPACITY||this.audioReadPosition>=track.frames)return;
  const sector=track.lba+Math.floor(this.audioReadPosition/588);
  if(this.audioSeek===null)this.audioSeek=this.seekDuration(sector);
  if(this.audioSeek){
   this.audioSeek--;
   return;
  }
  const frames=Math.min(CD_AUDIO_TICK*2,CD_AUDIO_CAPACITY-this.audioQueued,
    track.frames-this.audioReadPosition);
  this.audioQueued+=frames;
  this.audioReadPosition+=frames;
  this.head=track.lba+Math.floor(this.audioReadPosition/588);
  this.audioSeek=null;
  if(audio.loop&&this.audioReadPosition===track.frames)this.audioReadPosition=audio.startPosition;
 }
 tickBufferedDrive(){
  const audio=this.cdAudio;
  let bytes=0;
  if(this.job?.audioReserve){
   const track=audio.tracks[audio.number-2];
   if(!audio.active||this.frame>=this.job.audioDeadline||this.audioQueued>=this.job.audioReserve||
      !audio.loop&&this.audioReadPosition===track.frames){
    this.job.audioReserve=0;
    this.job.delay=this.seekDuration(this.job.lba);
    this.audioSeek=null;
   }
  }
  const servicingData=!!this.job&&!this.job.audioReserve;
  if(servicingData){
   bytes=this.tickData();
  }else if(audio.active)this.fillAudioBuffer(audio);
  if(!audio.active){
   audio.tick(false);
   return bytes;
  }
  const track=audio.tracks[audio.number-2];
  const remaining=audio.loop?CD_AUDIO_TICK:Math.min(CD_AUDIO_TICK,track.frames-audio.position);
  if(!audio.emitting){
   if(servicingData)this.cdHoldFrames++;
   if(this.audioQueued>=CD_AUDIO_PRIME||!audio.loop&&this.audioQueued>=track.frames-audio.position)
    audio.resume();
   audio.tick(false);
  }else if(this.audioQueued>=remaining){
   this.audioQueued-=remaining;
   audio.tick();
  }else{
   this.cdBufferUnderruns++;
   if(servicingData)this.cdHoldFrames++;
   audio.hold();
   audio.tick(false);
  }
  return bytes;
 }
 transfer(queued){
  const [sourceBank,from,destinationBank,to,length]=this.r.slice(4,9);
  check(this.format==='PTS1'||sourceBank!==4&&destinationBank!==4,'The SNES owns PPU memory');
  const src=this.banks[sourceBank],dst=this.banks[destinationBank];
  check(src&&dst&&from+length<=src.length&&to+length<=dst.length,'DMA range');
  check(!this.dma,'H.A.N.D.S. DMA busy');
  if(!queued){
   dst.set(src.subarray(from,from+length),to);
   this.cost+=length;
   if(destinationBank===3&&length)this.dirty=true;
   return;
  }
  check(length>0,'Empty queued DMA');
  const reverse=src===dst&&to>from&&to<from+length;
  this.dma={src,dst,from,to,remaining:length,length,reverse,save:destinationBank===3};
 }
 tickDMA(discBytes){
  const dma=this.dma;
  if(!dma)return;
  // CD takes the first slots on the shared bus. The cartridge then gets
  // up to 16 KiB total per frame, including any slots the drive just used.
  const count=Math.min(dma.remaining,16384-discBytes);
  const offset=dma.reverse?dma.remaining-count:dma.length-dma.remaining;
  dma.dst.set(dma.src.subarray(dma.from+offset,dma.from+offset+count),dma.to+offset);
  this.cost+=count;
  dma.remaining-=count;
  if(!dma.remaining){
   this.dma=null;
   if(dma.save)this.dirty=true;
   this.bridge.signal(HANDS_DMA);
  }
 }
 blit(){
  const r=this.r,src=r[4],sw=r[5],sh=r[6],x=r[7]|0,y=r[8]|0,w=r[9],h=r[10],flags=r[11];
  check(sw&&sh&&src+sw*sh*2<=this.mem.length&&w&&h,'Blitter range');
  const out=this.video,base=(1-this.front)*this.width*H;
  let c=1,s=0;
  if(flags&4){let ang=(r[12]&255)*Math.PI/128;c=Math.cos(ang);s=Math.sin(ang)}
  const expand=(flags&12)===12,cx=x+w/2,cy=y+h/2;
  const dx=expand?(Math.abs(c)*w+Math.abs(s)*h)/2:w/2;
  const dy=expand?(Math.abs(s)*w+Math.abs(c)*h)/2:h/2;
  const left=Math.max(0,Math.floor(cx-dx)),right=Math.min(this.width,Math.ceil(cx+dx));
  const top=Math.max(0,Math.floor(cy-dy)),bottom=Math.min(H,Math.ceil(cy+dy));
  for(let j=top;j<bottom;j++){
   for(let i=left;i<right;i++){
    const u=i+.5-cx,v=j+.5-cy;
    const aUV=expand?(u*c+v*s)/w:u*c/w+v*s/h;
    const bUV=expand?(v*c-u*s)/h:v*c/h-u*s/w;
    let a=Math.floor((aUV+.5)*sw),b=Math.floor((bUV+.5)*sh);
    if(a<0||a>=sw||b<0||b>=sh)continue;
    if(flags&2)a=sw-1-a;
    let p=this.dv.getUint16(src+2*(b*sw+a),true);
    if(!(flags&1)||p!==32768)out[base+j*this.width+i]=p&32767;
   }
  }
  this.cost+=expand?Math.max(0,right-left)*Math.max(0,bottom-top)*2:Math.min(w,this.width)*Math.min(h,H)*2;
 }
 triangle(){
  const [a,b,c,d,e,f,color]=new Int32Array(this.r.buffer,16,7);
  const edge=(x,y,i,j,u,v)=>(u-x)*(j-y)-(v-y)*(i-x);
  let sign=Math.sign(edge(a,b,c,d,e,f));if(!sign)return;
  for(let y=Math.max(0,Math.min(b,d,f));y<=Math.min(H-1,Math.max(b,d,f));y++)
   for(let x=Math.max(0,Math.min(a,c,e));x<=Math.min(this.width-1,Math.max(a,c,e));x++){
    if(edge(a,b,c,d,x,y)*sign>=0&&edge(c,d,e,f,x,y)*sign>=0&&edge(e,f,a,b,x,y)*sign>=0)
     this.video[(1-this.front)*this.width*H+y*this.width+x]=color&32767;
    this.cost+=2;
   }
 }
 indexedBatch(){
  const [list,count]=this.r.slice(4,6);
  const descriptorSize=9*4;
  check(this.format==='PTS2'&&list%4===0&&count>0&&count<=128&&
   list+count*descriptorSize<=this.mem.length,'Invalid indexed raster batch');
  const jobs=[];
  for(let entry=0;entry<count;entry++){
   const offset=list+entry*descriptorSize;
   const [word,dst,source,palette,length,u,v,du,dv]=
    Array.from({length:9},(_,w)=>this.dv.getUint32(offset+4*w,true));
   const mode=word&255,logU=(word>>>8)&15,logV=(word>>>12)&15;
   check(mode<=1&&(word>>>16)===0&&logU<=10&&logV<=10&&(mode===1||logV===0),'Indexed raster operand range: mode');
   const uBits=logU||(mode===0?7:6),vBits=mode===0?0:(logV||6);
   const stride=mode===0?this.rasterStride:1;
   const textureSize=1<<(uBits+vBits);
   check(length>0&&length<=(mode===0?this.rasterHeight:this.rasterWidth)&&
    dst+(length-1)*stride<this.mem.length&&source+textureSize<=this.mem.length&&
    palette+256<=this.mem.length,'Indexed raster operand range');
   jobs.push({mode,dst,source,palette,length,u,v,du,dv,stride,uMask:(1<<uBits)-1,vMask:(1<<vBits)-1,uBits});
  }
  for(const job of jobs){
   let {dst,u,v}=job;
   for(let pixel=0;pixel<job.length;pixel++){
    const texel=job.mode===0?(u>>>16)&job.uMask:(((v>>>16)&job.vMask)<<job.uBits)|((u>>>16)&job.uMask);
    this.mem[dst]=this.mem[job.palette+this.mem[job.source+texel]];
    dst+=job.stride;
    u=(u+job.du)>>>0;
    v=(v+job.dv)>>>0;
   }
   this.cost+=12+job.length*4;
  }
 }
 indexedFrame(){
  const [source,palette,width,height]=this.r.slice(4,8);
  check(this.format==='PTS2' && width && height && source+width*height<=this.mem.length &&
   palette+768<=this.mem.length,'Indexed video source range');
  const lookup=new Uint16Array(256);
  for(let i=0;i<256;i++){
   const at=palette+3*i;
   lookup[i]=(this.mem[at]>>3)|((this.mem[at+1]>>3)<<5)|((this.mem[at+2]>>3)<<10);
  }
  const base=(1-this.front)*this.width*H;
  for(let y=0;y<H;y++){
   const row=source+Math.floor(y*height/H)*width;
   for(let x=0;x<this.width;x++)this.video[base+y*this.width+x]=lookup[this.mem[row+Math.floor(x*width/this.width)]];
  }
  this.cost+=2*this.width*H+768;
 }
 texturedTriangle(){
  const [descriptor,texture,width,height,flags]=this.r.slice(4,9);
  check(descriptor%4===0&&descriptor+60<=this.mem.length,'Triangle descriptor range');
  check(texture%2===0&&width&&height&&texture+width*height*2<=this.mem.length,'Triangle texture range');
  const perspective=!!(flags&2),colorKey=!!(flags&1);
  const vertices=Array.from({length:3},(_,index)=>{
   const addr=descriptor+index*20;
   const read=n=>this.dv.getInt32(addr+n*4,true)/65536;
   const x=read(0),y=read(1),u=read(2),v=read(3),q=perspective?read(4):1;
   check(q>0,'Triangle reciprocal depth must be positive');
   return {x,y,u:u*q,v:v*q,q};
  });
  const [a,b,c]=vertices;
  const edge=(p,q,x,y)=>(q.x-p.x)*(y-p.y)-(q.y-p.y)*(x-p.x);
  const area=edge(b,c,a.x,a.y);
  if(!area)return;
  // Normalize the winding of each edge for a top-left fill convention.
  const sign=Math.sign(area);
  const includesEdge=(p,q)=>sign*(q.y-p.y)<0||(p.y===q.y&&sign*(q.x-p.x)>0);
  const includeA=includesEdge(b,c),includeB=includesEdge(c,a),includeC=includesEdge(a,b);
  const left=Math.max(0,Math.floor(Math.min(a.x,b.x,c.x)));
  const right=Math.min(this.width,Math.ceil(Math.max(a.x,b.x,c.x)));
  const top=Math.max(0,Math.floor(Math.min(a.y,b.y,c.y)));
  const bottom=Math.min(H,Math.ceil(Math.max(a.y,b.y,c.y)));
  const base=(1-this.front)*this.width*H;
  for(let y=top;y<bottom;y++){
   for(let x=left;x<right;x++){
    const wa=sign*edge(b,c,x+.5,y+.5),wb=sign*edge(c,a,x+.5,y+.5),wc=sign*edge(a,b,x+.5,y+.5);
    if(wa<0||(wa===0&&!includeA)||wb<0||(wb===0&&!includeB)||wc<0||(wc===0&&!includeC))continue;
    const depth=wa*a.q+wb*b.q+wc*c.q;
    const u=Math.floor((wa*a.u+wb*b.u+wc*c.u)/depth);
    const v=Math.floor((wa*a.v+wb*b.v+wc*c.v)/depth);
    const sx=Math.max(0,Math.min(width-1,u)),sy=Math.max(0,Math.min(height-1,v));
    const color=this.dv.getUint16(texture+2*(sy*width+sx),true);
    if(!colorKey||color!==0x8000)this.video[base+y*this.width+x]=color&32767;
   }
  }
  this.cost+=Math.max(0,right-left)*Math.max(0,bottom-top)*(perspective?6:4);
 }
 scan(out){
  if(this.format==='PTS2'){
   const frame=this.host.video?.();
   const ppu=frame?.width&&frame?.height
    ?new Uint32Array(frame.pixels.buffer,frame.pixels.byteOffset,frame.width*frame.height):null;
   for(let y=0;y<H;y++){
    const ppuRow=ppu?(y*frame.height/H|0)*frame.width:0;
    for(let x=0;x<this.width;x++){
     const i=y*this.width+x;
     let p=rgb[this.video[this.front*this.width*H+i]];
     if(ppu&&y<this.ppuLines){
      const pixel=ppu[ppuRow+(x*frame.width/this.width|0)];
      const color=((pixel>>3)&31)|((pixel>>6)&992)|((pixel>>9)&31744);
      if(color!==this.ppuKey)p=pixel;
     }
     out[i]=p;
    }
   }
   return;
  }
  const v=this.host.vram;
  for(let i=0;i<W*H;i++){
   let x=i%W,y=i>>8,t=v[(y>>3)*32+(x>>3)],p=this.video[this.front*W*H+i];
   if(t){
    let idx=v[1024+t*64+(y&7)*8+(x&7)];
    if(idx)p=(v[18000+idx*2]|v[18001+idx*2]<<8)&32767;
   }
   out[i]=rgb[p];
  }
 }
 tickData(){
  let j=this.job;
  let discBytes=0;
  if(j){
   if(j.delay)j.delay--;
   else{
    j.phase+=150;
    while(j.phase>=60&&j.n){
     const bytes=j.left===undefined?S:Math.min(j.left,S);
     this.mem.set(this.disc.subarray(j.lba*S,j.lba*S+bytes),j.dst);
     if(j.left!==undefined)j.left-=bytes;
     discBytes+=S;
     this.head=++j.lba;j.dst+=S;j.phase-=60;j.n--;
    }
    if(!j.n){
     this.job=null;
     if(j.left===0)this.bootReadyFrame=this.frame;
     if(this.mediaRevision)this.readResult=READ_COMPLETE;
     this.bridge.signal(HANDS_CD);
    }
   }
  }
  return discBytes;
 }
 tick(pads=[0,0,0,0]){
  let discBytes;
  if(this.mediaRevision)discBytes=this.tickSharedDrive();
  else{
   this.cdAudio?.tick();
   discBytes=this.tickData();
  }
  this.tickDMA(discBytes);
  this.host.tick(pads);
  const budget=clock/60;
  this.words=0;
  if(this.bootFailed)throw Error('Resident boot was interrupted. Reset to boot again.');
  while(this.bootReadyFrame!==null&&this.cost<budget){
   this.state=this.cpu.run(budget-this.cost);
   this.words+=this.cpu.used;
   this.cost+=this.cpu.used;
   if(this.state!=='device')break;
  }
  this.cost=Math.max(0,this.cost-budget);
  this.frame++;
 }
}
if(typeof module!=='undefined')module.exports={Deck,HandsBridge};

