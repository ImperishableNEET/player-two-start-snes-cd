const assert = require('node:assert/strict');
const fs = require('node:fs');
global.FieldCPU = require('./cpu.js').FieldCPU;
const { Deck } = require('./machine.js');

const base = 0xffff0000;
const bridgeRegisters = base + 0x80;
const command = (deck, number, args) => {
  args.forEach((value, index) => deck.write(base + 16 + 4 * index, value));
  deck.write(base, number);
};

// Make a real guest execute CLI, WAI, then take the cartridge IRQ vector.
const supervisor = Buffer.alloc(32768);
supervisor.set([0x58, 0xcb, 0x4c, 0x01, 0x80]);
supervisor.set([0xad, 0xf0, 0x5f, 0x8d, 0x40, 0x60,
  0xa9, 1, 0x8d, 0xfb, 0x5f, 0x40], 0x100);
supervisor.writeUInt16LE(0x8100, 0x7ffe);
const image = Buffer.alloc(18 * 2048);
image.write('PTS1', 0);
image.writeUInt32LE(4, 4);
image.writeUInt32LE(supervisor.length, 8);
image.writeUInt32LE(18, 12);
image.set(supervisor, 2052);
const deck = new Deck(image);
const host = deck.bridge;
host.hostWrite(0x5ff8, 255);
host.hostWrite(0x7fff, 0xab);
assert.equal(deck.mem.at(-1), 0xab);
assert.equal(host.hostRead(0x7fff), 0xab);
host.hostWrite(0x5ff8, 0);
assert.equal(host.hostRead(0x7fff), 0);
host.hostWrite(0x5ffa, 1);
deck.tick();
deck.write(bridgeRegisters + 4, 0xf4f3f253);
assert(!host.hostIRQ);
deck.write(bridgeRegisters + 20, 1);
assert(host.hostIRQ);
assert.equal(host.hostRead(0x5ff3), 0xf4);
deck.tick();
assert.equal(deck.mem[0x40], 0x53);
assert(!host.hostIRQ);
assert.equal(deck.host.sp, 255);

for (let i = 0; i < 4; i++) host.hostWrite(0x5ff4 + i, i);
host.hostWrite(0x5ffc, 1);
assert.equal(deck.read(bridgeRegisters), 0x03020100);
assert.equal(deck.read(bridgeRegisters + 8) & 1, 1);
assert(!host.accelIRQ);
deck.write(bridgeRegisters + 12, 7);
assert(host.accelIRQ);
deck.write(bridgeRegisters + 16, 1);
assert(!host.accelIRQ);

// A streaming CD burst gets first use of the bus. An overlapping copy
// walks backward across the transfer boundary and raises a latched event.
const data = new Deck(fs.readFileSync('Port Check.ptscd'));
for (let i = 0; i < 22000; i++) data.mem[500000 + i] = i % 251;
const expected = data.mem.slice(500000, 522000);
data.cpu.halted = true;
command(data, 1, [0, 5, 800000]);
command(data, 9, [0, 500000, 0, 500010, 22000]);
assert.throws(() => command(data, 2, [0, 500000, 0, 500010, 1]), /busy/);
data.tick();
assert.equal(data.read(bridgeRegisters + 24), 22000 - 16384 + 4096);
assert.equal(data.bridge.hostEvent, 0);
data.tick();
assert.equal(data.read(bridgeRegisters + 24), 0);
assert.equal(data.bridge.hostEvent, 6);
assert.deepEqual(data.mem.slice(500010, 522010), expected);

const descriptor = 0x100;
const texture = 0x180;
[0x001f, 0x03e0, 0x7c00, 0x8000].forEach((color, index) =>
  deck.dv.setUint16(texture + index * 2, color, true));
const vertices = [
  [0, 0, 0, 0, 4],
  [8, 0, 2, 0, 1],
  [0, 8, 0, 2, 1]
];
const writeVertices = points => points.flat().forEach((value, index) =>
  deck.dv.setInt32(descriptor + index * 4, value * 65536, true));
writeVertices(vertices);
const pixel = (x, y) => deck.video[256 * 224 + y * 256 + x];
command(deck, 10, [descriptor, texture, 2, 2, 1]);
assert.equal(pixel(4, 1), 0x03e0);
deck.video.fill(0);
writeVertices([vertices[0], vertices[2], vertices[1]]);
command(deck, 10, [descriptor, texture, 2, 2, 3]);
assert.equal(pixel(4, 1), 0x001f);
assert.equal(pixel(7, 7), 0);

// Shift the triangle to negative coordinates and put every UV over
// the transparent texel to exercise clipping and color-key behavior.
writeVertices(vertices.map(([x, y]) => [x - 2, y - 2, 500, 500, 1]));
deck.video.fill(0x1234);
command(deck, 10, [descriptor, texture, 2, 2, 1]);
assert.equal(pixel(0, 0), 0x1234);
command(deck, 10, [descriptor, texture, 2, 2, 0]);
assert.equal(pixel(0, 0), 0);
assert.throws(() => command(deck, 10, [deck.mem.length - 16, texture, 2, 2, 0]), /descriptor/);

// Use test doubles here to exercise Deck's PTS2 wiring independently of
// the cartridge core's WASM build and of any particular MIPS instruction.
const modern = Buffer.from(image);
modern.write('PTS2', 0);
assert.throws(() => new Deck(modern), /full SNES core/);
const events = [];
const hostFactory = (rom, ram, bridge) => {
  assert.equal(rom[0], 0x58);
  assert.equal(rom.length, 32768);
  return {
    vram: new Uint8Array(65536),
    tick(pads) {
      events.push('host');
      bridge.hostWrite(0x6000, pads[0]);
      assert.equal(ram[0], pads[0]);
    }
  };
};
assert.throws(() => new Deck(modern, undefined, hostFactory), /R3000/);
const cpuFactory = (program, bus) => {
  assert.deepEqual(Array.from(program), [0, 0, 0, 0]);
  const ram = new Uint8Array(0x200000);
  return {
    ram,
    data: new DataView(ram.buffer),
    used: 1,
    run() {
      events.push('accelerator');
      bus.write(bridgeRegisters + 4, ram[0]);
      bus.write(bridgeRegisters + 20, 1);
      return 'wait';
    }
  };
};
const adapted = new Deck(modern, undefined, hostFactory, cpuFactory);
adapted.tick([8, 0, 0, 0]);
assert.deepEqual(events, ['host', 'accelerator']);
assert.equal(adapted.bridge.hostRead(0x5ff0), 8);
assert.equal(adapted.bridge.hostEvent & 1, 1);
console.log('PASS • H.A.N.D.S. banking, hardware IRQ, mail, DMA contention, and textured triangles');
