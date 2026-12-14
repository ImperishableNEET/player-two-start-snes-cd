'use strict';

function makeSampleVoiceBuffer(context, pcm, start, count, hz, loop) {
 const data = new Int8Array(pcm.buffer, pcm.byteOffset + start, count);
 const rate = context.sampleRate;
 const step = hz / rate;
 const buffer = context.createBuffer(1, Math.ceil(count / step), rate);
 const samples = buffer.getChannelData(0);
 // Render the hardware voice at the host rate so the browser plays it at 1×.
 for (let i = 0; i < samples.length; i++) {
  const offset = i * step;
  const index = Math.min(Math.floor(offset), count - 1);
  const current = data[index];
  const next = data[index + 1] ?? (loop ? data[0] : current);
  samples[i] = (current + (next - current) * (offset - index)) / 128;
 }
 return buffer;
}
