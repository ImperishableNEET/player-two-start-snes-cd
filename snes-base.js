'use strict';

let snesModule;

class SnesBase {
  static async load(rom, sampleRate = 48000) {
    if (!(rom instanceof Uint8Array) || rom.byteLength < 32768 || rom.byteLength > 0x1000200) {
      throw new Error('Choose an uncompressed Super Nintendo cartridge image from 32 KiB to 16 MiB.');
    }
    if (!snesModule) snesModule = WebAssembly.compile(getSnesVendorBytes());
    const wasm = await snesModule;
    const core = await createSnes9xModule({
      instantiateWasm(imports, receive) {
        receive(new WebAssembly.Instance(wasm, imports));
      },
      print: () => {},
      printErr: () => {},
    });
    if (!core._s9xwasm_setup(sampleRate, 0, 0)) throw new Error('Could not initialize the SNES core.');
    const buffer = core._malloc(rom.byteLength);
    if (!buffer) throw new Error('Could not allocate cartridge memory.');
    try {
      core.HEAPU8.set(rom, buffer);
      if (!core._s9xwasm_load_rom(buffer, rom.byteLength)) throw new Error('Could not read this SNES cartridge.');
    } finally {
      core._free(buffer);
    }
    return new SnesBase(core, sampleRate);
  }

  constructor(core, sampleRate) {
    this.core = core;
    this.sampleRate = sampleRate;
    this.fps = core._s9xwasm_framerate_micro() / 1e6;
    this.title = core.UTF8ToString(core._s9xwasm_rom_name()).trim() || 'SNES cartridge';
    this.multitap = false;
  }

  setMultitap(enabled) {
    this.multitap = !!enabled;
    this.core._s9xwasm_set_multitap(this.multitap ? 1 : 0);
  }

  tick(pads = []) {
    const core = this.core;
    for (let pad = 0; pad < 5; ++pad) core._s9xwasm_input(pad, (pads[pad] || 0) & 0xfff);
    core._s9xwasm_exec();
  }

  video() {
    const core = this.core;
    const width = core._s9xwasm_frame_width();
    const height = core._s9xwasm_frame_height();
    const offset = core._s9xwasm_frame_rgba();
    return {width, height, pixels: new Uint8ClampedArray(core.HEAPU8.buffer, offset, width * height * 4)};
  }

  audio() {
    const core = this.core;
    const index = core._s9xwasm_audio_ptr() >> 1;
    return core.HEAP16.subarray(index, index + core._s9xwasm_audio_len());
  }

  reset() {
    this.core._s9xwasm_reset();
    this.setMultitap(this.multitap);
  }

  sram() {
    const core = this.core;
    const size = core._s9xwasm_sram_size();
    const offset = core._s9xwasm_sram_ptr();
    return core.HEAPU8.subarray(offset, offset + size);
  }

  readSave() {
    return this.sram().slice();
  }

  writeSave(bytes) {
    const ram = this.sram();
    if (!(bytes instanceof Uint8Array) || bytes.length !== ram.length) return false;
    ram.set(bytes);
    return true;
  }
}

if (typeof module !== 'undefined') module.exports = {SnesBase};
