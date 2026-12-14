'use strict';
const assert = require('node:assert/strict');
const {readFileSync} = require('node:fs');
const path = require('node:path');
require('./r3000');
const {createR3000} = require('./r3000-bus');

const monitor = [];
const regs = new Uint32Array(32);
const deck = {
  read(address) { return address === 0xffff0070 ? 2 : regs[(address & 0x7f) >> 2]; },
  write(address, value) {
    const index = (address & 0x7f) >> 2;
    regs[index] = value;
    if (index === 0) monitor.push([value, ...regs.slice(4, 12)]);
  }
};
const cpu = createR3000(readFileSync(path.join(__dirname, 'sdk', 'diagnostic.n32')), deck);
cpu.breakAt = cpu.pc;
assert.equal(cpu.run(10), 'break');
assert.equal(cpu.used, 0);
assert.equal(cpu.stepInstruction(), 'budget');
assert.equal(cpu.pc, 0x08000024);
assert.equal(cpu.used, 1);
cpu.breakAt = null;

function frame(pads, heartbeat) {
  monitor.length = 0;
  cpu.data.setUint16(0, pads, true);
  cpu.ram[8] = heartbeat;
  let spent = 0;
  while (spent < 300000) {
    const state = cpu.run(40);
    spent += cpu.used;
    if (state === 'wait') return;
    assert.ok(['device', 'budget'].includes(state), state);
  }
  assert.fail('C code did not yield to the next frame');
}
frame(0, 0);
assert.equal(cpu.ram[0x100] & 31, 6);
assert.equal(monitor[0][0], 3);
assert.equal(monitor.filter(([cmd]) => cmd === 8).length, 9);
assert.equal(monitor.filter(([cmd]) => cmd === 10).length, 2);
assert.equal(monitor.at(-1)[0], 4);

frame(8, 64);
assert.deepEqual(monitor[0].slice(0, 4), [11, 2, 0, 1]);
assert.equal(cpu.ram[0x100] & 31, 20);
frame(8, 96);
assert.ok(monitor.every(([cmd]) => cmd !== 11 && cmd !== 12));
frame(256, 128);
assert.equal(monitor[0][0], 12);
assert.deepEqual(monitor[1].slice(0, 4), [11, 3, 0, 1]);
console.log('PASS • linked C boot, breakpoint, step, live backdrop word, blitter, triangles, CD commands');
