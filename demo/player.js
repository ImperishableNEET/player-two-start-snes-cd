'use strict';

const canvas = document.querySelector('canvas');
const context = canvas.getContext('2d');
const play = document.getElementById('play');
const pause = document.getElementById('pause');
const status = document.getElementById('status');
const poster = document.getElementById('poster');
const audio = makePlayerAudio();
let deck, image, pixels, stopped = true, last = 0, elapsed = 0;

play.onclick = async () => {
  play.disabled = true;
  poster.hidden = false;
  try {
    audio.stopAll();
    await audio.unlock();
    const raw = Uint8Array.fromBase64 ? Uint8Array.fromBase64(demoDisc) :
      Uint8Array.from(atob(demoDisc), ch => ch.charCodeAt(0));
    deck = await mountPts2(raw, audio.sound);
    image = null;
    stopped = false;
    elapsed = 0;
    pause.disabled = false;
    pause.textContent = 'Pause';
    play.textContent = 'Restart';
    status.textContent = '';
  } catch (error) {
    status.textContent = error.message;
  }
  play.disabled = false;
};

pause.onclick = async () => {
  stopped = !stopped;
  pause.textContent = stopped ? 'Resume' : 'Pause';
  if (stopped) audio.pause();
  else await audio.unlock();
};

function frame(now) {
  if (!stopped && deck) {
    elapsed += last ? Math.min(now - last, 66) : 0;
    try {
      while (elapsed >= 1000 / 60) {
        deck.tick([0, 0, 0, 0]);
        elapsed -= 1000 / 60;
      }
      if (!image || image.width !== deck.width) {
        canvas.width = deck.width;
        image = context.createImageData(deck.width, 224);
        pixels = new Uint32Array(image.data.buffer);
      }
      deck.scan(pixels);
      context.putImageData(image, 0, 0);
      if (deck.flips) poster.hidden = true;
    } catch (error) {
      stopped = true;
      audio.stopAll();
      status.textContent = error.message;
    }
  }
  last = now;
  requestAnimationFrame(frame);
}
requestAnimationFrame(frame);
