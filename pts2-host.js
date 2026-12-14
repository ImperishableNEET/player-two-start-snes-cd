'use strict';

const SHARED_PAGE_BYTES = 8192;
const SHARED_CONTROL_BYTES = 512;
const HANDS_MAILBOX = 0x1e0;
const HANDS_PAGE_REQUEST = 0x1f0;
const HANDS_PAGE_ACTIVE = 0x1f1;

function handsPage(memory, page) {
 const start = page * SHARED_PAGE_BYTES;
 return memory.subarray(start + SHARED_CONTROL_BYTES, start + SHARED_PAGE_BYTES);
}

function openHandsWindow(sram, memory, bridge) {
 sram.set(memory.subarray(0, SHARED_CONTROL_BYTES));
 sram.set(handsPage(memory, bridge.page), SHARED_CONTROL_BYTES);
 for (let offset = 0; offset < 4; offset++) {
  sram[HANDS_MAILBOX + offset] = bridge.hostRead(0x5ff0 + offset);
 }
 sram[0x1e8] = bridge.hostRead(0x5ff9);
 sram[0x1e9] = 0;
 sram[0x1ea] = bridge.hostRead(0x5ffa);
 sram[0x1eb] = 0;
 sram[HANDS_PAGE_REQUEST] = bridge.page;
 sram[HANDS_PAGE_ACTIVE] = bridge.page;
}

function closeHandsWindow(sram, memory, bridge) {
 // Writes in this SNES frame belong to the page which was exposed on entry.
 handsPage(memory, bridge.page).set(sram.subarray(SHARED_CONTROL_BYTES));
 memory.set(sram.subarray(0, SHARED_CONTROL_BYTES));
 for (let offset = 0; offset < 4; offset++) {
  bridge.hostWrite(0x5ff4 + offset, sram[0x1e4 + offset]);
 }
 bridge.hostWrite(0x5ffa, sram[0x1ea]);
 bridge.hostWrite(0x5ffb, sram[0x1e9]);
 bridge.hostWrite(0x5ffc, sram[0x1eb]);
 bridge.hostWrite(0x5ff8, sram[HANDS_PAGE_REQUEST]);
 memory[HANDS_PAGE_REQUEST] = memory[HANDS_PAGE_ACTIVE] = bridge.page;
}

const VECTOR_START = 0x80, VECTOR_END = 0x100;
function keepVector(memory, saved) { memory.set(saved, VECTOR_START); }

function createLatchedHost(base, banked = false) {
 if (base.sram().length !== SHARED_PAGE_BYTES) throw Error('The supervisor ROM must provide an 8 KiB work window');
 base.setMultitap(true);
 return (_rom, memory, bridge) => ({
  vram: new Uint8Array(65536),
  sampleRate: base.sampleRate,
  tick(pads) {
   const shared = memory.subarray(0, SHARED_PAGE_BYTES);
   const vector = memory.slice(VECTOR_START, VECTOR_END);
   if (banked) openHandsWindow(base.sram(), memory, bridge);
   else base.sram().set(shared);
   base.tick(pads);
   if (banked) closeHandsWindow(base.sram(), memory, bridge);
   else shared.set(base.sram());
   keepVector(memory, vector);
  },
  video: () => base.video(),
  audio: () => base.audio()
 });
}

async function mountPts2(bytes, sound) {
 if (bytes.length < 2048) throw Error('Short disc');
 const header = new DataView(bytes.buffer, bytes.byteOffset, 2048);
 const start = 2048 + header.getUint32(4, true);
 const hostBytes = header.getUint32(8, true);
 const end = start + hostBytes;
 if (!hostBytes && start === 2048) throw Error('Insert this continuation disc into its running disc set');
 if (end > bytes.length) throw Error('Truncated supervisor ROM');
 const base = await SnesBase.load(bytes.subarray(start, end));
 return new Deck(bytes, sound, createLatchedHost(base, header.getUint32(28, true) === 1), createR3000);
}
if(typeof module!=='undefined')module.exports={createLatchedHost};
