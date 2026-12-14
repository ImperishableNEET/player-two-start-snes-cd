'use strict';

const PTS_ACCEL_ROM = 0x08000000;
const PTS_ACCEL_RAM_BOOT = 0x2000;
const PTS_ACCEL_MMIO = 0x1f800000;
const PTS_FRAME_WAIT = PTS_ACCEL_MMIO + 0x100;
const PTS_PROGRAM_HALT = PTS_ACCEL_MMIO + 0x104;
const PTS_EXCEPTION_TRAP = PTS_ACCEL_MMIO + 0x108;

class PtsR3000 {
  constructor(image, deck) {
    const imageView = new DataView(image.buffer, image.byteOffset, image.byteLength);
    if (imageView.byteLength < 36 || imageView.getUint32(0, true) !== 0x4332334e
        || imageView.getUint32(4, true) !== 1 || imageView.getUint32(8, true) !== image.length) {
      throw new Error('Expected an N32C revision 1 accelerator program');
    }
    const entry = imageView.getUint32(12, true);
    if (entry < 32 || entry + 4 > image.length || (entry & 3)) {
      throw new Error('Invalid R3000 entry point');
    }
    this.ram = new Uint8Array(0x200000);
    this.data = new DataView(this.ram.buffer);
    this.used = 0;
    this.frameWait = false;
    this.halted = false;
    this.device = false;
    this.breakAt = null;
    const mmioLimit = PTS_ACCEL_MMIO + (deck.mediaRevision ? 0xb8 : 0x98);

    const decode = (view, address, width) => {
      if (width === 4) return view.getUint32(address, true);
      if (width === 2) return view.getUint16(address, true);
      return view.getUint8(address);
    };
    const bus = {
      readPrimary: (address, width) => {
        if (address + width <= this.ram.length) return decode(this.data, address, width);
        const offset = address - PTS_ACCEL_ROM;
        if (!deck.residentBoot && offset >= 0 && offset + width <= image.length) return decode(imageView, offset, width);
        return undefined;
      },
      read: (address, width, context) => {
        if (context.fetch || width !== 4 || address < PTS_ACCEL_MMIO || address > mmioLimit) {
          return undefined;
        }
        return deck.read((0xffff0000 + address - PTS_ACCEL_MMIO) >>> 0);
      },
      write: (address, width, value) => {
        if (address + width <= this.ram.length) {
          if (width === 4) this.data.setUint32(address, value, true);
          else if (width === 2) this.data.setUint16(address, value, true);
          else this.data.setUint8(address, value);
          return true;
        }
        if (width !== 4) return false;
        switch (address) {
          case PTS_FRAME_WAIT: this.frameWait = true; return true;
          case PTS_PROGRAM_HALT: this.halted = true; return true;
          case PTS_EXCEPTION_TRAP: this.trap = value >>> 0; return true;
        }
        if (address < PTS_ACCEL_MMIO || address > mmioLimit) return false;
        deck.write((0xffff0000 + address - PTS_ACCEL_MMIO) >>> 0, value);
        if (address === PTS_ACCEL_MMIO) this.device = true;
        return true;
      },
      writeMaskedWord: (address, value, mask) => {
        if (address + 4 > this.ram.length) return false;
        for (let lane = 0; lane < 4; lane++) {
          if (mask & (1 << lane)) this.ram[address + lane] = value >>> (lane * 8);
        }
        return true;
      },
      diagnostic: context => { this.busFault = context; },
    };

    this.core = new globalThis.N32CPU(bus);
    this.core.pc = (deck.residentBoot ? PTS_ACCEL_RAM_BOOT : PTS_ACCEL_ROM) + entry;
    // Start with interrupts disabled and the RAM exception vector selected.
    this.core.cop0[12] = 0;
    this.deck = deck;
  }

  get pc() { return this.core.pc; }
  get r() { return this.core.regs; }

  prepare() {
    this.used = 0;
    this.device = false;
    this.frameWait = false;
  }

  outcome() {
    if (this.trap !== undefined) {
      throw new Error('R3000 exception $' + this.trap.toString(16));
    }
    if (this.busFault) {
      const fault = this.busFault;
      throw new Error('R3000 bus fault at $' + fault.virtualAddress.toString(16) +
        (fault.message ? ' • ' + fault.message : ''));
    }
    if (this.halted) return 'halt';
    if (this.frameWait) return 'wait';
    if (this.device) return 'device';
    return 'budget';
  }

  run(budget) {
    this.prepare();
    if (!Number.isSafeInteger(budget) || budget < 0) throw new RangeError('Invalid R3000 cycle budget');
    if (this.halted) return 'halt';
    while (this.used < budget) {
      if (!this.core.inFlight && this.breakAt === this.pc) return 'break';
      this.core.setIRQ(2, !!this.deck.bridge?.accelIRQ);
      this.used += this.core.advance(budget - this.used);
      const state = this.outcome();
      if (state !== 'budget') return state;
    }
    return 'budget';
  }

  stepInstruction() {
    this.prepare();
    if (this.deck.bootReadyFrame === null) return 'wait';
    if (this.halted) return 'halt';
    this.core.setIRQ(2, !!this.deck.bridge?.accelIRQ);
    this.used = this.core.step();
    return this.outcome();
  }
}

function createR3000(image, deck) {
  return new PtsR3000(image, deck);
}

if (typeof module !== 'undefined') module.exports = {createR3000};
