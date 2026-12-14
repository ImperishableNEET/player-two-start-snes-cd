const assert = require('node:assert/strict');
const {Deck} = require('./machine');

const base = 0xffff0000;
const command = (deck, id, args = []) => {
  args.forEach((word, index) => deck.write(base + 16 + 4 * index, word));
  deck.write(base, id);
};
function image({id = 123, set = 543, boot = false, frames = 14700, buffered = false, sectors = 8} = {}) {
  const bytes = Buffer.alloc(sectors * 2048 + frames * 4);
  bytes.write('PTS2');
  bytes.writeUInt32LE(boot ? 4 : 0, 4);
  bytes.writeUInt32LE(boot ? 1 : 0, 8);
  bytes.writeUInt32LE(sectors, 12);
  bytes.writeUInt32LE(frames, 16);
  bytes.writeUInt32LE(id, 20);
  bytes.writeUInt32LE(frames ? 1 : 0, 24);
  bytes.writeUInt32LE(1, 28);
  bytes.write('Test Drive ' + id, 32);
  bytes.writeUInt32LE(frames, 80);
  bytes.writeUInt32LE(set, 476);
  bytes.writeUInt32LE(Number(buffered), 484);
  bytes.fill(id & 255, 4096, 6144);
  return bytes;
}

const sounds = [];
const hostFactory = () => ({tick() {}, vram: new Uint8Array(65536)});
const cpuFactory = () => {
  const ram = new Uint8Array(0x200000);
  return {ram, data: new DataView(ram.buffer), used: 1, run() { return 'wait'; }};
};
const sound = (name, deck, data) => sounds.push([name, data?.position, deck.mediaId]);
const makeDeck = bytes => new Deck(bytes, sound, hostFactory, cpuFactory);
const bootDisc = image({boot: true});
const deck = makeDeck(bootDisc);
const tick = count => { for (let f = 0; f < count; f++) deck.tick(); };
const register = offset => deck.read(base + offset);
assert.equal(register(0x9c), 123);
assert.equal(register(0xb0), 1);

command(deck, 11, [2, 100, 1]);
assert.equal(register(0xa4), 5);
assert.equal(register(0xac), 6);
assert.equal(register(0x68), 13);
tick(6);
assert.equal(register(0x64), 100);
assert.equal(sounds.length, 0);
tick(1);
assert.deepEqual(sounds.at(-1), ['cdda', 100, 123]);
assert.equal(register(0xa4), 6);
assert.equal(register(0xa8), 8);
assert.equal(register(0x68), 21);
tick(3);
const cursor = 100 + 735 * 3;
assert.equal(register(0x64), cursor);
assert.equal(register(0xa8), 11);

command(deck, 1, [2, 1, 8192]);
assert.equal(register(0xa4), 3);
assert.deepEqual(sounds.at(-1), ['cdstop', undefined, 123]);
tick(7);
assert.equal(deck.mem[8192], 123);
assert.equal(register(0xb4), 1);
assert.equal(register(0x64), cursor);
assert.equal(register(0xb8), 7);
assert.equal(register(0xa4), 5);
assert.equal(register(0xa8), 3);
tick(6);
assert.equal(register(0x64), cursor);
tick(1);
assert.deepEqual(sounds.at(-1), ['cdda', cursor, 123]);
tick(1);
assert.equal(register(0x64), cursor + 735);

command(deck, 6, [0, 0, 1024, 4000, 255, 1, 128]);
command(deck, 1, [0, 8, 16384]);
const oldCPU = deck.cpu;
const oldHost = deck.host;
const oldRAM = deck.mem;
const oldSave = deck.save;
deck.save[0] = 88;
command(deck, 16, [124]);
assert.equal(register(0x9c), 0);
assert.equal(register(0xa0), 124);
assert.equal(register(0xa4), 1);
assert.equal(register(0xb0), 2);
assert.equal(register(0xb4), 2);
assert.equal(register(0x74), 1);
assert.throws(() => deck.swapDisc(image({id: 124, set: 600})), /different set/);
assert.throws(() => deck.swapDisc(image({id: 125})), /requested disc/);
assert.equal(register(0xb0), 2);
assert.equal(register(0xa0), 124);
assert.equal(register(0xa4), 1);
const bad = image({id: 124});
bad.writeUInt32LE(0, 80);
assert.throws(() => deck.swapDisc(bad), /Empty CD/);
assert.throws(() => makeDeck(image({id: 124})), /Invalid track directory/);

deck.bridge.accelWrite(16, 15);
deck.swapDisc(image({id: 124, frames: 8000}));
assert.equal(deck.id, 123);
assert.equal(deck.mediaTitle, 'Test Drive 124');
assert.equal(deck.cpu, oldCPU);
assert.equal(deck.host, oldHost);
assert.equal(deck.mem, oldRAM);
assert.equal(deck.save, oldSave);
assert.equal(deck.save[0], 88);
assert.equal(register(0xa4), 2);
assert.equal(register(0xb0), 3);
command(deck, 1, [2, 1, 8192]);
assert.equal(register(0xb4), 3);
tick(29);
assert.equal(register(0xa0), 124);
assert.equal(register(0xac), 1);
assert.equal(deck.bridge.accelEvent & 8, 0);
tick(1);
assert.equal(register(0xa0), 0);
assert.equal(register(0xa4), 0);
assert.equal(deck.bridge.accelEvent & 8, 8);
command(deck, 1, [2, 1, 8192]);
tick(7);
assert.equal(deck.mem[8192], 124);
assert.equal(register(0x74), 1);
assert.equal(register(0xb4), 1);
const inserted = deck.disc;
const generation = deck.mediaGeneration;
assert.throws(() => deck.swapDisc(image({id: 124, set: 999})), /different set/);
assert.equal(deck.disc, inserted);
assert.equal(deck.mediaGeneration, generation);

// A loop seeks back after the final output slice. It starts from the exact
// logical remainder after the wrap, even when a slice crosses the boundary.
command(deck, 11, [2, 6500, 1]);
tick(7);
assert.equal(register(0x64), 6500);
assert.equal(register(0xa4), 6);
tick(3);
assert.equal(register(0x64), 7205);
assert.equal(register(0xa4), 5);
tick(6);
assert.equal(register(0x64), 7205);
tick(1);
assert.deepEqual(sounds.at(-1), ['cdda', 7205, 124]);

command(deck, 12);
command(deck, 1, [7, 2, 8192]);
assert.equal(register(0xb4), 4);
assert.equal(register(0xa4), 0);
command(deck, 1, [2, 1, 8192]);
command(deck, 1, [0, 1, 8192]);
assert.equal(register(0xb4), 5);
tick(7);
assert.equal(register(0xb4), 1);
console.log('PASS • cold boot, CD-DA clock, shared head contention, transactional in-game media swaps');

function tickUntil(deck, condition, limit) {
  for (let frame=0;frame<limit&&!condition();frame++) deck.tick();
  assert(condition(),'Buffered drive did not reach expected state in '+limit+' frames');
}
const buffered=makeDeck(image({boot:true,buffered:true,frames:44100*5+23,sectors:1024}));
command(buffered,11,[2,100,1]);
tickUntil(buffered,()=>buffered.cdAudio.emitting,120);
const audioEvents=sounds.length;
const track=buffered.cdAudio.tracks[0],start=buffered.frame;
for(let burst=0;burst<4;burst++){
  command(buffered,1,[2+burst*40,16,8192]);
  tickUntil(buffered,()=>!buffered.job,200);
  assert.equal(buffered.read(base+0xb4),1);
  for(let f=0;f<27;f++)buffered.tick();
}
assert.equal(sounds.length,audioEvents,'CD source restarted during read-ahead or a loop');
assert.equal(buffered.cdAudio.position,100+((buffered.frame-start)*735)%(track.frames-100));
assert.equal(buffered.cdBufferUnderruns,0);
command(buffered,12);
assert.equal(buffered.audioQueued,0);
assert.equal(buffered.audioReadPosition,0);

// A very short looping track cannot maintain a growing reserve once audible.
// The deadline still lets data finish, with underrun allowed if necessary.
const short=makeDeck(image({boot:true,buffered:true,frames:8820,sectors:1024}));
command(short,11,[2,0,1]);
tickUntil(short,()=>short.cdAudio.emitting,300);
command(short,1,[0,320,8192]);
assert(short.job.audioReserve,'The test must exercise audio reserve deferral');
tickUntil(short,()=>!short.job,160);
assert.equal(short.read(base+0xb4),1);
assert(short.audioQueued<=240*735);
console.log('PASS • buffered CD-DA survives repeated seeks, wraps without restarting and bounds data deferral');
