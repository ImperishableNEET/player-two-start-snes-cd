'use strict';
// SNES-CD Rev 4 hardware contract, version 1.
// Usage: node test-contract.cjs <path to "SNES-CD Developer Kit">
// FROZEN checks must pass on every build. CHANGE A/B/C checks define the three
// contract changes and fail until they are implemented.
const assert = require('node:assert/strict');
const path = require('node:path');
const { spawnSync } = require('node:child_process');

const kit = path.resolve(process.argv[2] || process.env.PTS_KIT || '.');
process.chdir(kit);
process.env.RELAY_OUT = process.env.RELAY_OUT || 'doom-check/rev4';
const { HandsBridge } = require(path.join(kit, 'machine.js'));
const { createLatchedHost } = require(path.join(kit, 'pts2-host.js'));
const { machine } = require(path.join(kit, 'doom-check', 'replay.cjs'));

const REG = 0xffff0000;
const results = [];
function check(group, name, fn) {
  try { fn(); results.push({ group, name, ok: true }); }
  catch (error) { results.push({ group, name, ok: false, why: String(error.message).split('\n')[0] }); }
}
function deck() { return machine('Relay Service').deck; }
function command(d, number, args) {
  args.forEach((value, i) => d.write(REG + 16 + 4 * i, value >>> 0));
  d.write(REG, number);
}
function descriptors(d, at, list) {
  list.flat().forEach((v, i) => d.dv.setUint32(at + 4 * i, v >>> 0, true));
}
function fillTexture(d, at, n) { for (let i = 0; i < n; i++) d.mem[at + i] = i & 255; }
function fillLookup(d, at) { for (let i = 0; i < 256; i++) d.mem[at + i] = 255 - i; }
const rgb555 = (r, g, b) => (r >> 3) | ((g >> 3) << 5) | ((b >> 3) << 10);

// ---------------------------------------------------------------- FROZEN
const suites = [['test.cjs'], ['test-devices.cjs'], ['test-r3000.cjs'], ['test-cd-audio.cjs'],
  ['test-banked-host.cjs'], ['test-drive.cjs'], ['doom-check/test-rev4.cjs'], ['doom-check/replay.cjs']];
for (const [file] of suites) {
  check('FROZEN', 'existing suite ' + file, () => {
    const run = spawnSync(process.execPath, [file], { cwd: kit, encoding: 'utf8', env: process.env, timeout: 600000 });
    assert.equal(run.status, 0, (run.stderr || run.stdout).trim().split('\n').pop());
  });
}

check('FROZEN', 'command 18 legacy column: 320-byte rows, 128-texel wrap, 12 + 4 cycles per pixel', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  descriptors(d, list, [[0, dst, tex, lut, 3, 127 << 16, 0, 65536, 0]]);
  const before = d.cost;
  command(d, 18, [list, 1]);
  assert.deepEqual([d.mem[dst], d.mem[dst + 320], d.mem[dst + 640]], [255 - 127, 255 - 0, 255 - 1]);
  assert.equal(d.cost - before, 12 + 3 * 4);
});

check('FROZEN', 'command 18 legacy span: 64 x 64 flat', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  descriptors(d, list, [[1, dst, tex, lut, 3, 63 << 16, 1 << 16, 65536, 0]]);
  command(d, 18, [list, 1]);
  assert.deepEqual([...d.mem.subarray(dst, dst + 3)], [255 - (64 + 63 & 255), 255 - 64, 255 - 65]);
});

check('FROZEN', 'command 17 at the default width: 320 x 200 source scaled to 256 x 224, 115,456 cycles', () => {
  const d = deck(), src = 0x50000, pal = 0x70000;
  for (let y = 0; y < 200; y++) for (let x = 0; x < 320; x++) d.mem[src + y * 320 + x] = x & 255;
  for (let i = 0; i < 256; i++) d.mem.set([i, 255 - i, (i * 7) & 255], pal + 3 * i);
  const before = d.cost;
  command(d, 17, [src, pal, 320, 200]);
  assert.equal(d.cost - before, 2 * 256 * 224 + 768);
  const back = (1 - d.front) * 256 * 224;
  const sx = Math.floor(255 * 320 / 256) & 255;
  assert.equal(d.video[back + 255], rgb555(sx, 255 - sx, (sx * 7) & 255));
});

// ------------------------------------------------- CHANGE A: vector page
const VECTOR_START = 0x80, VECTOR_END = 0x100;
function latchedVectorCheck(banked) {
  const memory = new Uint8Array(2 * 1024 * 1024);
  for (let i = VECTOR_START; i < VECTOR_END; i++) memory[i] = i ^ 0x5a;
  memory[0] = 0x11; memory[0x100] = 0x22;
  const sram = new Uint8Array(8192);
  const bridge = new HandsBridge(memory);
  const base = {
    sram: () => sram, setMultitap() {},
    tick() {
      for (let i = VECTOR_START; i < VECTOR_END; i++) {
        assert.equal(sram[i], i ^ 0x5a, 'the SNES must still read the vector page');
        sram[i] = 0xaa;
      }
      sram[0] = 0x33; sram[0x100] = 0x44;
    }
  };
  createLatchedHost(base, banked)(null, memory, bridge).tick([]);
  for (let i = VECTOR_START; i < VECTOR_END; i++) assert.equal(memory[i], i ^ 0x5a, `SNES write reached accelerator RAM $${i.toString(16)}`);
  assert.equal(memory[0], 0x33, 'offsets below $80 stay SNES-writable');
  assert.equal(memory[0x100], 0x44, 'offsets from $100 stay SNES-writable');
}
check('CHANGE A', 'Rev 3 banked window: SNES writes to $0080-$00FF never reach accelerator RAM', () => latchedVectorCheck(true));
check('CHANGE A', 'Rev 2 unbanked window: same protection', () => latchedVectorCheck(false));
check('CHANGE A', 'direct H.A.N.D.S. bus (PTS1 supervisor): same protection on page 0', () => {
  const memory = new Uint8Array(2 * 1024 * 1024);
  memory[0x80] = 0x5a;
  const bridge = new HandsBridge(memory);
  bridge.hostWrite(0x5ff8, 0);
  bridge.hostWrite(0x6080, 0xaa);
  assert.equal(memory[0x80], 0x5a);
  assert.equal(bridge.hostRead(0x6080), 0x5a);
  bridge.hostWrite(0x5ff8, 1);
  bridge.hostWrite(0x6080, 0xaa);
  assert.equal(memory[0x2080], 0xaa, 'other pages are unaffected');
});

// --------------------------------------------- CHANGE B: general raster
check('CHANGE B', 'command 19 sets the raster target; columns step by its stride', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  command(d, 19, [256, 256, 224]);
  descriptors(d, list, [[0, dst, tex, lut, 3, 0, 0, 65536, 0]]);
  command(d, 18, [list, 1]);
  assert.deepEqual([d.mem[dst], d.mem[dst + 256], d.mem[dst + 512]], [255, 254, 253]);
  assert.equal(d.mem[dst + 320], 0, 'nothing written at the legacy 320-byte pitch');
});
check('CHANGE B', 'column texture length from mode bits 8-11 (64 texels wraps at 64)', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  descriptors(d, list, [[0 | (6 << 8), dst, tex, lut, 3, 63 << 16, 0, 65536, 0]]);
  command(d, 18, [list, 1]);
  assert.deepEqual([d.mem[dst], d.mem[dst + 320], d.mem[dst + 640]], [255 - 63, 255, 254]);
});
check('CHANGE B', 'span texture size from mode bits 8-15 (32 x 32 flat)', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  descriptors(d, list, [[1 | (5 << 8) | (5 << 12), dst, tex, lut, 3, 31 << 16, 1 << 16, 65536, 0]]);
  const before = d.cost;
  command(d, 18, [list, 1]);
  assert.deepEqual([...d.mem.subarray(dst, dst + 3)], [255 - 63, 255 - 32, 255 - 33]);
  assert.equal(d.cost - before, 12 + 3 * 4, 'cost stays 12 per descriptor plus 4 per pixel');
});
check('CHANGE B', 'reserved mode bits, bad sizes and over-long runs fault and draw nothing', () => {
  const d = deck(), dst = 0x40000, tex = 0x41000, lut = 0x43000, list = 0x44000;
  fillTexture(d, tex, 4096); fillLookup(d, lut);
  command(d, 19, [320, 320, 200]);
  for (const mode of [1 << 16, 1 | (11 << 8), 0 | (5 << 12), 2]) {
    descriptors(d, list, [[mode, dst, tex, lut, 3, 0, 0, 65536, 0]]);
    assert.throws(() => command(d, 18, [list, 1]), /raster|range|mode/i, 'mode ' + mode.toString(16));
  }
  descriptors(d, list, [[0, dst, tex, lut, 201, 0, 0, 65536, 0]]);
  assert.throws(() => command(d, 18, [list, 1]), /raster|range/i, 'column longer than target height');
  assert.equal(d.mem[dst], 0);
  for (const args of [[0, 320, 200], [4097, 320, 200], [256, 320, 200], [320, 641, 200], [320, 320, 481]])
    assert.throws(() => command(d, 19, args), /raster|target/i, 'target ' + args);
});

// ----------------------------------------------- CHANGE C: 320-wide mode
function indexedSource(d, src, pal, width, height) {
  for (let y = 0; y < height; y++) for (let x = 0; x < width; x++) d.mem[src + y * width + x] = x & 255;
  for (let i = 0; i < 256; i++) d.mem.set([i, 255 - i, (i * 7) & 255], pal + 3 * i);
}
check('CHANGE C', 'command 20 selects 320 x 224; deck.width reports it; other widths fault', () => {
  const d = deck();
  assert.equal(d.width, 256, 'deck.width defaults to 256');
  command(d, 20, [320]);
  assert.equal(d.width, 320);
  assert.throws(() => command(d, 20, [300]), /display|width|mode/i);
  command(d, 20, [256]);
  assert.equal(d.width, 256);
});
check('CHANGE C', 'command 17 presents every column of a 320-wide source 1:1, at 2 x 320 x 224 + 768 cycles', () => {
  const d = deck(), src = 0x50000, pal = 0x70000;
  command(d, 20, [320]);
  indexedSource(d, src, pal, 320, 200);
  const before = d.cost;
  command(d, 17, [src, pal, 320, 200]);
  assert.equal(d.cost - before, 2 * 320 * 224 + 768);
  const back = (1 - d.front) * 320 * 224;
  for (const y of [0, 223]) for (let x = 0; x < 320; x++) {
    const i = x & 255;
    assert.equal(d.video[back + y * 320 + x], rgb555(i, 255 - i, (i * 7) & 255), `column ${x} row ${y}`);
  }
});
check('CHANGE C', 'drawing commands clip to the current width (flat triangle reaches x = 310)', () => {
  const d = deck();
  command(d, 20, [320]);
  command(d, 8, [250, 10, 319, 10, 319, 40, 0x1234]);
  assert.equal(d.video[(1 - d.front) * 320 * 224 + 20 * 320 + 310], 0x1234);
});
check('CHANGE C', 'scan writes 320 x 224 and maps the 256-wide SNES overlay by nearest column', () => {
  const d = deck();
  command(d, 20, [320]);
  command(d, 15, [224, 65535]);
  const pixels = new Uint32Array(256 * 224);
  for (let y = 0; y < 224; y++) for (let x = 0; x < 256; x++) pixels[y * 256 + x] = (0xff000000 | (x << 8) | 1) >>> 0;
  d.host.video = () => ({ width: 256, height: 224, pixels });
  const out = new Uint32Array(320 * 224);
  d.scan(out);
  for (const x of [0, 5, 160, 319]) assert.equal(out[100 * 320 + x], (0xff000000 | (Math.floor(x * 256 / 320) << 8) | 1) >>> 0, 'column ' + x);
});

// ------------------------------------------------------------- report
let failed = 0;
for (const r of results) {
  if (!r.ok) failed++;
  console.log(`${r.ok ? 'PASS' : 'FAIL'}  ${r.group.padEnd(8)}  ${r.name}${r.ok ? '' : '\n        ' + r.why}`);
}
const frozenFailed = results.filter(r => !r.ok && r.group === 'FROZEN').length;
console.log(`\n${results.length - failed}/${results.length} pass. Frozen failures: ${frozenFailed}.`);
process.exit(failed ? 1 : 0);
