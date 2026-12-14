'use strict';
const assert = require('node:assert/strict');
const {HandsBridge} = require('./machine');
const {createLatchedHost} = require('./pts2-host');

const memory = new Uint8Array(2 * 1024 * 1024);
const sram = new Uint8Array(8192);
const bridge = new HandsBridge(memory);
memory[0x111] = 7;
memory[0x200] = 0x10;
memory[0x10200] = 0x80;
memory[0x1fe200] = 0xfe;
bridge.accelWrite(4, 0x44332211);
bridge.accelWrite(20, 1);

let calls = 0;
const base = {
 sram: () => sram,
 setMultitap: value => assert.equal(value,true),
 tick() {
  assert.equal(sram[0x111],7);
  if(calls === 0){
   assert.equal(sram[0x200],0x10);
   assert.equal(sram[0x1e0],0x11);
   assert.equal(sram[0x1e8],1);
   sram[0x1e9]=1;
   sram.set([0x78,0x56,0x34,0x12],0x1e4);
   sram[0x1eb]=1;
   sram[0x1f0]=8;
   sram[0x200]=0x19;
  }else if(calls === 1){
   assert.equal(sram[0x1f1],8);
   assert.equal(sram[0x1e8],0);
   assert.equal(sram[0x200],0x80);
   sram[0x200]=0x89;
   sram[0x1f0]=255;
  }else{
   assert.equal(sram[0x1f1],255);
   assert.equal(sram[0x200],0xfe);
  }
  calls++;
 }
};

const host=createLatchedHost(base,true)(null,memory,bridge);
host.tick([]);
assert.equal(bridge.accelRead(0),0x12345678);
assert.equal(bridge.accelRead(8),1);
bridge.accelWrite(16,1);
assert.equal(bridge.hostRead(0x5ff9),0);
assert.equal(memory[0x1f1],8);
assert.equal(memory[0x200],0x19);
assert.equal(memory[0x10200],0x80);
host.tick([]);
assert.equal(bridge.accelRead(8),0);
assert.equal(memory[0x10200],0x89);
host.tick([]);
assert.equal(calls,3);
console.log('PASS • bank selection, fixed control window, bidirectional mailbox and one-shot strobes');
