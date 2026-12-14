"""Original soundtrack for the SNES-CD demo: 120 BPM, 64 seconds, rendered offline as Red Book PCM.

Sections (bar = 2 s): intro 0-3, flight 4-11, corridor 12-19, polygons 20-25, outro 26-29, ring-out to 64 s.
Writes raw little-endian signed 16-bit stereo at 44.1 kHz, plus a WAV for listening.
"""
import sys, wave
import numpy as np
from scipy import signal

SR2 = 88200            # synthesize at 2x, decimate to 44.1 kHz
SR = 44100
BPM = 120
S16 = 60 / BPM / 4     # one sixteenth note in seconds
LENGTH = 64.0
N = int(LENGTH * SR2)
rng = np.random.default_rng(1992)

def mtof(m): return 440.0 * 2 ** ((m - 69) / 12)

class Bus:
    def __init__(self): self.l = np.zeros(N); self.r = np.zeros(N)
    def add(self, x, at, pan=0.0, gain=1.0):
        i = int(at * SR2)
        if i >= N: return
        x = x[: N - i] * gain
        self.l[i:i + len(x)] += x * np.sqrt(0.5 * (1 - pan))
        self.r[i:i + len(x)] += x * np.sqrt(0.5 * (1 + pan))

def env_adsr(n, a, d, s, r, hold):
    t = np.arange(n) / SR2
    e = np.where(t < a, t / max(a, 1e-6), 1.0)
    dec = np.exp(-np.maximum(t - a, 0) / max(d, 1e-6)) * (1 - s) + s
    e = np.minimum(e, dec)
    rel = np.where(t > hold, np.exp(-(t - hold) / max(r, 1e-6)), 1.0)
    return e * rel

def saw(f, n, detune_cents=(0,), phase0=None):
    t = np.arange(n) / SR2
    out = np.zeros(n)
    for c in detune_cents:
        ff = f * 2 ** (c / 1200)
        ph = (t * ff + (rng.random() if phase0 is None else phase0)) % 1.0
        out += 2 * ph - 1
    return out / len(detune_cents)

def pulse(f, n, width=0.5, vib=0.0, vib_rate=5.5):
    t = np.arange(n) / SR2
    ph = np.cumsum(f * (1 + vib * np.sin(2 * np.pi * vib_rate * t) * np.clip(t / 0.25 - 0.4, 0, 1)) / SR2)
    return np.where((ph % 1.0) < width, 1.0, -1.0)

def lowpass(x, cutoff, order=2):
    b, a = signal.butter(order, min(cutoff, SR2 * 0.45) / (SR2 / 2))
    return signal.lfilter(b, a, x)

def bandpass(x, lo, hi):
    b, a = signal.butter(2, [lo / (SR2 / 2), min(hi, SR2 * 0.45) / (SR2 / 2)], btype='band')
    return signal.lfilter(b, a, x)

def highpass(x, cutoff):
    b, a = signal.butter(2, cutoff / (SR2 / 2), btype='high')
    return signal.lfilter(b, a, x)

dry, verb, echo = Bus(), Bus(), Bus()
duck = np.ones(N)

# ---------------------------------------------------------------- harmony
A, F, C, G, D, Bb, E = 57, 53, 48, 55, 50, 46, 52
MINOR, MAJOR = (0, 3, 7), (0, 4, 7)
def chord(root, q): return [root + i for i in q]
prog_flight = [chord(A, MINOR), chord(F, MAJOR), chord(C + 12, MAJOR), chord(G, MAJOR)] * 2
prog_corr = [chord(D, MINOR), chord(D, MINOR), chord(Bb, MAJOR), chord(A, MAJOR)] * 2
prog_poly = [chord(F, MAJOR), chord(G, MAJOR), chord(A, MINOR), chord(A, MINOR),
             chord(F, MAJOR), chord(G, MAJOR), chord(C + 12, MAJOR), chord(E, MAJOR)][:6]
prog_intro = [chord(A, MINOR), chord(F, MAJOR), chord(C + 12, MAJOR), chord(G, MAJOR)]
prog_outro = [chord(F, MAJOR), chord(G, MAJOR), chord(A, MINOR) + [71], chord(A, MINOR) + [71]]
bars = prog_intro + prog_flight + prog_corr + prog_poly + prog_outro   # 30 bars
SECTION = ['intro'] * 4 + ['flight'] * 8 + ['corr'] * 8 + ['poly'] * 6 + ['outro'] * 4
BAR = 16 * S16

# ---------------------------------------------------------------- instruments
def pad_note(notes, start, dur, gain, bright):
    n = int((dur + 1.4) * SR2)
    x = sum(saw(mtof(m), n, (-9, 0, 7)) for m in notes) / len(notes)
    x = lowpass(x, bright, 2) * env_adsr(n, 0.35, 1.0, 0.85, 0.7, dur)
    dry.add(x, start, -0.25, gain); dry.add(x, start, 0.25, gain * 0.9)
    verb.add(x, start, 0, gain * 0.9)

def arp_note(m, start, gain, cutoff, pan):
    n = int(0.28 * SR2)
    x = pulse(mtof(m), n, 0.25) * 0.6 + saw(mtof(m + 12), n, (0,)) * 0.25
    x = lowpass(x, cutoff, 2) * env_adsr(n, 0.003, 0.09, 0.0, 0.05, 0.12)
    dry.add(x, start, pan, gain); echo.add(x, start, -pan, gain * 0.5); verb.add(x, start, 0, gain * 0.25)

def bass_note(m, start, dur, gain, cutoff=900):
    n = int((dur + 0.08) * SR2)
    f = mtof(m)
    x = saw(f, n, (-4, 4)) * 0.7 + pulse(f / 2, n, 0.5) * 0.3
    t = np.arange(n) / SR2
    x = lowpass(x, cutoff * 0.3, 2) * 0.4 + lowpass(x * (0.4 + 0.6 * np.exp(-t / 0.09)), cutoff, 2)
    x *= env_adsr(n, 0.004, 0.25, 0.6, 0.04, dur)
    dry.add(x, start, 0, gain)

def lead_note(m, start, dur, gain):
    n = int((dur + 0.3) * SR2)
    x = pulse(mtof(m), n, 0.5, vib=0.006) * 0.55 + saw(mtof(m), n, (-6, 6)) * 0.45
    x = lowpass(x, 3200, 2) * env_adsr(n, 0.01, 0.3, 0.75, 0.18, dur)
    dry.add(x, start, 0.1, gain); echo.add(x, start, 0, gain * 0.45); verb.add(x, start, 0, gain * 0.5)

def kick(start, gain=1.0):
    n = int(0.45 * SR2); t = np.arange(n) / SR2
    f = 45 + 85 * np.exp(-t / 0.03)
    x = np.sin(2 * np.pi * np.cumsum(f) / SR2) * np.exp(-t / 0.22)
    x[: int(0.004 * SR2)] += rng.standard_normal(int(0.004 * SR2)) * 0.3
    dry.add(np.tanh(x * 1.6), start, 0, gain * 0.9)
    i = int(start * SR2); k = min(N - i, int(0.25 * SR2))
    if k > 0: duck[i:i + k] = np.minimum(duck[i:i + k], 1 - 0.45 * np.exp(-np.arange(k) / SR2 / 0.09))

def snare(start, gain=1.0):
    n = int(0.3 * SR2); t = np.arange(n) / SR2
    x = bandpass(rng.standard_normal(n), 1200, 9000) * np.exp(-t / 0.09) * 0.8
    x += np.sin(2 * np.pi * 185 * t) * np.exp(-t / 0.05) * 0.6
    dry.add(x, start, 0.05, gain * 0.55); verb.add(x, start, 0, gain * 0.3)

def hat(start, gain=1.0, open_=False):
    n = int((0.25 if open_ else 0.05) * SR2); t = np.arange(n) / SR2
    x = highpass(rng.standard_normal(n), 7500) * np.exp(-t / (0.08 if open_ else 0.015))
    dry.add(x, start, 0.3, gain * 0.22)

def crash(start, gain=1.0):
    n = int(2.2 * SR2); t = np.arange(n) / SR2
    x = highpass(rng.standard_normal(n), 4000) * np.exp(-t / 0.6)
    dry.add(x, start, -0.2, gain * 0.18); verb.add(x, start, 0, gain * 0.12)

def riser(start, dur, gain=1.0):
    n = int(dur * SR2); t = np.arange(n) / SR2
    x = rng.standard_normal(n)
    x = np.concatenate([lowpass(seg, 300 + 9000 * (j / 16) ** 2, 1) for j, seg in enumerate(np.array_split(x, 16))])
    dry.add(x * (t / dur) ** 2, start, 0, gain * 0.25); verb.add(x * (t / dur) ** 2, start, 0, gain * 0.15)

# ---------------------------------------------------------------- arrangement
lead_flight = [  # (sixteenth within 8-bar phrase, length in sixteenths, midi)
    (0, 2, 76), (2, 2, 81), (4, 3, 79), (7, 1, 76), (8, 4, 74), (12, 4, 76),
    (16, 3, 72), (19, 1, 74), (20, 4, 76), (24, 6, 77), (30, 2, 76),
    (32, 2, 79), (34, 2, 76), (36, 3, 74), (39, 1, 72), (40, 4, 74), (44, 4, 72),
    (48, 6, 71), (54, 2, 74), (56, 8, 79),
    (64, 2, 76), (66, 2, 81), (68, 3, 79), (71, 1, 76), (72, 4, 84), (76, 4, 83),
    (80, 3, 81), (83, 1, 79), (84, 4, 77), (88, 6, 76), (94, 2, 74),
    (96, 2, 76), (98, 2, 79), (100, 3, 84), (103, 1, 83), (104, 4, 81), (108, 4, 79),
    (112, 4, 83), (116, 4, 86), (120, 8, 81),
]
for bar, (notes, sec) in enumerate(zip(bars, SECTION)):
    t0 = bar * BAR
    root = notes[0]
    if sec == 'intro':
        pad_note(notes, t0, BAR, 0.32, 900 + 500 * bar)
        for s in range(16):
            m = notes[[0, 1, 2, 1][s % 4]] + 12 + (12 if s % 8 >= 4 else 0)
            arp_note(m, t0 + s * S16, 0.10 + 0.03 * bar, 1200 + 700 * bar + 60 * s, 0.35 if s % 2 else -0.35)
        if bar == 3: riser(t0, BAR, 1.0)
    elif sec in ('flight', 'poly'):
        hard = sec == 'poly'
        pad_note(notes, t0, BAR, 0.20, 2400)
        for s in range(16):
            m = notes[[0, 1, 2, 1, 2, 0, 1, 2][s % 8]] + 12 + (12 if s // 8 else 0)
            arp_note(m, t0 + s * S16, 0.11, 3600, 0.4 if s % 2 else -0.4)
        for s in (0, 3, 6, 8, 10, 11, 14):
            bass_note(root - 12 + (12 if s in (6, 14) else 0), t0 + s * S16, S16 * (1.6 if s in (0, 8) else 0.9), 0.55)
        for s in (0, 8) + ((10,) if bar % 2 else (6,)):
            kick(t0 + s * S16)
        for s in (4, 12): snare(t0 + s * S16)
        for s in range(0, 16, 2): hat(t0 + s * S16, 0.9 if s % 4 else 0.6, open_=(s == 14 and bar % 2 == 1))
        if hard:
            for s in (1, 5, 9, 13): hat(t0 + s * S16, 0.5)
        phrase = (bar - (4 if sec == 'flight' else 20)) % 8
        for st, ln, m in lead_flight:
            if st // 16 == phrase:
                if sec == 'flight' and bar < 6: continue      # melody enters at bar 6
                lead_note(m - (0 if sec == 'flight' else 0), t0 + (st % 16) * S16, ln * S16 * 0.95, 0.16)
        if bar in (4, 20): crash(t0)
    elif sec == 'corr':
        pad_note(notes, t0, BAR, 0.26, 1300)
        for s in range(0, 16, 2):
            m = notes[[0, 2, 1, 2][(s // 2) % 4]] + (12 if (s // 2) % 3 == 0 else 0)
            arp_note(m, t0 + s * S16, 0.09, 1600, 0.5 if s % 4 else -0.5)
        for s in range(0, 16, 2):
            bass_note(root - 12, t0 + s * S16, S16 * 0.8, 0.5, cutoff=600)
        kick(t0); kick(t0 + 10 * S16, 0.8)
        snare(t0 + 8 * S16, 0.9)
        for s in (2, 6, 10, 14): hat(t0 + s * S16, 0.6)
        if bar == 12: crash(t0, 0.8)
        if bar == 19: riser(t0, BAR, 0.8)
    else:  # outro
        pad_note(notes, t0, BAR if bar < 28 else BAR * 2.5, 0.30, 2000 - 250 * (bar - 26))
        for s in range(16):
            m = notes[[0, 1, 2, 3 if len(notes) > 3 else 1][s % 4]] + 12
            arp_note(m, t0 + s * S16, 0.09 * (1 - (bar - 26) / 5), 2600, 0.35 if s % 2 else -0.35)
        if bar == 26:
            crash(t0); kick(t0)
            bass_note(notes[0] - 12, t0, BAR * 0.9, 0.5)
        if bar == 27: bass_note(notes[0] - 12, t0, BAR * 0.9, 0.5)
        if bar == 28:
            kick(t0); crash(t0, 0.7)
            bass_note(notes[0] - 12, t0, BAR * 2.0, 0.5)
            lead_note(81, t0, BAR * 1.8, 0.12)

# ---------------------------------------------------------------- effects and master
def reverb(bus, seconds=1.8):
    n = int(seconds * SR2); t = np.arange(n) / SR2
    outs = []
    for side in (0, 1):
        ir = rng.standard_normal(n) * np.exp(-t / (seconds / 6.9 * 1.0))
        ir = lowpass(ir, 5000, 1); ir[: int(0.012 * SR2)] = 0
        ir /= np.sqrt(np.sum(ir ** 2))
        src = bus.l if side == 0 else bus.r
        outs.append(signal.fftconvolve(src, ir)[:N] * 0.6)
    return outs

def delay(bus, d=3 * 2 * S16, fb=0.38, taps=5):
    l = np.zeros(N); r = np.zeros(N)
    for k in range(1, taps + 1):
        i = int(d * k * SR2); g = fb ** (k - 1)
        src = (bus.l, bus.r) if k % 2 else (bus.r, bus.l)   # ping-pong
        l[i:] += src[0][: N - i] * g; r[i:] += src[1][: N - i] * g
    return lowpass(l, 4500, 1), lowpass(r, 4500, 1)

rl, rr = reverb(verb)
el, er = delay(echo)
L = dry.l * duck + rl + el
R = dry.r * duck + rr + er
fade = np.ones(N); tt = np.arange(N) / SR2
fade *= np.clip(tt / 0.05, 0, 1)
fade *= np.clip((LENGTH - tt) / 3.0, 0, 1)
L *= fade; R *= fade
L = signal.resample_poly(L, 1, 2); R = signal.resample_poly(R, 1, 2)
peak = max(np.max(np.abs(L)), np.max(np.abs(R)))
L = np.tanh(L / peak * 1.25) / np.tanh(1.25) * 0.89
R = np.tanh(R / peak * 1.25) / np.tanh(1.25) * 0.89
pcm = (np.stack([L, R], 1) * 32767).astype('<i2')
out = sys.argv[1]
pcm.tofile(out)
with wave.open(out.replace('.pcm', '.wav'), 'wb') as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print('frames', len(pcm), 'seconds', len(pcm) / SR, 'rms', float(np.sqrt(np.mean((pcm / 32768.0) ** 2))))
