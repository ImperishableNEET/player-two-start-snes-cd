'use strict';

const CD_FRAMES_PER_TICK = 735;

class DiscAudio {
 static decodeTracks(header, modern, samples, dataSectors) {
  const tracks = [];
  let lba = dataSectors;
  if (modern) {
   const count = header.getUint32(24, true);
   if (count > 99) throw Error('Invalid CD audio directory');
   let offset = 0;
   for (let i = 0; i < count; i++) {
    const frames = header.getUint32(80 + 4 * i, true);
    if (!frames) throw Error('Empty CD audio track');
    tracks.push(lba===undefined?{ offset, frames }:{ offset, frames, lba });
    offset += frames;
    if(lba!==undefined)lba+=Math.ceil(frames/588);
   }
   if (offset !== samples) throw Error('CD audio directory length mismatch');
  } else if (samples) {
   tracks.push({ offset: 0, frames: samples });
  }
  return tracks;
 }

 constructor(deck, header, modern) {
  this.deck = deck;
  this.tracks=DiscAudio.decodeTracks(header,modern,deck.samples,deck.mediaRevision?deck.end/2048:undefined);
  this.number = 0;
  this.position = 0;
  this.startPosition = 0;
  this.loop = false;
  this.done = false;
  this.emitting = false;
  this.voices = Array(16).fill(null);
 }

 play(number, position, repeat) {
  const track = this.tracks[number - 2];
  if (!track || position >= track.frames) throw Error('Invalid CD audio track or offset');
  this.number = number;
  this.position = this.startPosition = position;
  this.loop = repeat;
  this.done = false;
  if (this.deck.mediaRevision) this.deck.scheduleAudio();
  else this.resume();
 }

 stop() {
  this.number = this.position = this.startPosition = 0;
  this.done = false;
  if (this.deck.mediaRevision) this.loop = false;
  this.emitting = false;
  if(this.deck.bufferedAudio)this.deck.clearAudioBuffer();
  this.deck.sound('cdstop', this.deck);
 }

 hold() {
  if (!this.emitting) return;
  this.emitting = false;
  this.deck.sound('cdstop', this.deck);
 }

 resume() {
  this.emitting = true;
  this.deck.sound('cdda', this.deck, this);
 }

 get active() { return !!this.number && !this.done; }
 get sector() { return this.tracks[this.number - 2].lba + Math.floor(this.position / 588); }

 tick(playAudio = true) {
  let wrapped = false;
  if (playAudio && this.active) {
   const { frames } = this.tracks[this.number - 2];
   this.position += CD_FRAMES_PER_TICK;
   if (this.position >= frames) {
    if (this.loop) {
     const duration = frames - this.startPosition;
     this.position = this.startPosition + (this.position - this.startPosition) % duration;
     wrapped = true;
    } else {
     this.position = frames;
     this.hold();
     this.done = true;
    }
   }
  }
  for (let slot = 0; slot < this.voices.length; slot++) {
   const voice = this.voices[slot];
   if (!voice || voice.loop) continue;
   voice.position += voice.hz / 60;
   if (voice.position >= voice.n) this.voices[slot] = null;
  }
  return wrapped;
 }

 trigger(config) {
  this.voices[config.slot] = { ...config, position: 0 };
  this.deck.sound('voice', this.deck, config);
 }

 mix(slot, gain, pan) {
  if (slot >= this.voices.length || gain > 255 || pan > 255) throw Error('Invalid voice mix');
  if (this.voices[slot]) Object.assign(this.voices[slot], { vol: gain, pan });
  this.deck.sound('voiceMix', this.deck, { slot, gain, pan });
 }

 stopVoice(slot) {
  if (slot >= this.voices.length) throw Error('Invalid voice slot');
  this.voices[slot] = null;
  this.deck.sound('voiceStop', this.deck, slot);
 }

 stopAll() {
  this.stop();
  this.voices.fill(null);
  this.deck.sound('stop', this.deck);
 }
}
if(typeof module!=='undefined' && module.exports) module.exports={ DiscAudio };
