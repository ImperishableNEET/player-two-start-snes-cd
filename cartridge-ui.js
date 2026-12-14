// The cartridge player shares the screen and controls with the disc drive.
let cartridge, mountVersion = 0, cartAudioTime = 0, lastCartSave;
const CART = 5, DIAGNOSTIC = 4, FILE = 2;

function paintCartridge() {
 const frame = cartridge.video();
 if (!frame.width || !frame.height) return;
 if (can.width !== frame.width || can.height !== frame.height) {
  can.width = frame.width;
  can.height = frame.height;
 }
 const pixels = new Uint8ClampedArray(frame.pixels);
 ctx.putImageData(new ImageData(pixels, frame.width, frame.height), 0, 0);
}

function playCoreAudio(samples, sampleRate) {
 if (!ac || ac.state !== 'running' || !samples.length || paused) {
  cartAudioTime = 0;
  return;
 }
 const frames = samples.length / 2;
 const buffer = ac.createBuffer(2, frames, sampleRate);
 for (let channel = 0; channel < 2; channel++) {
  const out = buffer.getChannelData(channel);
  for (let i = 0; i < frames; i++) out[i] = samples[2 * i + channel] / 32768;
 }
 if (cartAudioTime < ac.currentTime || cartAudioTime > ac.currentTime + .12) {
  cartAudioTime = ac.currentTime + .025;
 }
 const node = ac.createBufferSource();
 node.buffer = buffer;
 node.connect(output);
 node.start(cartAudioTime);
 cartAudioTime += buffer.duration;
}

function saveCartridge() {
 if (!cartridge) return;
 const bytes = cartridge.readSave();
 if (!bytes?.length) return;
 try {
  let raw = '';
  for (let i = 0; i < bytes.length; i += 8192) {
   raw += String.fromCharCode(...bytes.subarray(i, i + 8192));
  }
  const encoded = btoa(raw);
  if (encoded === lastCartSave) return;
  localStorage.setItem(cartridge.storageKey, encoded);
  lastCartSave = encoded;
 } catch {
  saveError = ' • Save unavailable';
 }
}

function crc32(bytes) {
 let crc = -1;
 for (const byte of bytes) {
  crc ^= byte;
  for (let bit = 0; bit < 8; bit++) crc = (crc >>> 1) ^ (0xedb88320 & -(crc & 1));
 }
 return (~crc >>> 0).toString(16).padStart(8, '0');
}

async function mountCartridge(bytes, name) {
 const version = ++mountVersion;
 const wasPaused = paused;
 pause(true);
 playingLoad = true;
 $('msg').hidden = false;
 $('msg').textContent = 'Loading cartridge…';
 try {
  const next = await SnesBase.load(bytes);
  if (version !== mountVersion) {
   next.dispose?.();
   return;
  }
  playingLoad = false;
  save();
  saveCartridge();
  cartridge?.dispose?.();
  audio('stop');
  deck = null;
  media = null;
  cartridge = next;
  cartridge.displayName = name.replace(/\.(sfc|smc)$/i, '');
  cartridge.storageKey = 'snes-sram-' + crc32(bytes);
  lastCartSave = null;
  error = saveError = '';
  try {
   const saved = localStorage.getItem(cartridge.storageKey);
   if (saved) {
    cartridge.writeSave(decode(saved));
    lastCartSave = saved;
   }
  } catch {
   saveError = ' • Save unavailable';
  }
  index = CART;
  $('tray').selectedIndex = CART;
  $('title').textContent = cartridge.displayName;
  $('help').textContent = 'Arrows steer. X / Z / C / V for B / Y / A / X. A / D for L / R. Enter starts and right Shift selects.';
  pulse = 0;
  frameCount = 0;
  cartAudioTime = 0;
  keys.clear();
  lag = 0;
  pause(false);
 } catch (e) {
  if (version !== mountVersion) return;
  playingLoad = false;
  $('tray').selectedIndex = index;
  pause(wasPaused);
  alert('Cartridge could not start. ' + e.message);
 }
}
