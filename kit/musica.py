import numpy as np, wave, os

SR = 48000
import sys
TOTAL = float(sys.argv[1])
CLOSE = float(sys.argv[2])
CLIMAX = CLOSE * 12 / 15
BAR = CLOSE / 15       # 3.733 s, ~64 bpm; CLIMAX = bar 12 exactly
BEAT = BAR / 4
EIGHTH = BAR / 8
rng = np.random.default_rng(int(sys.argv[3]))

N = int((TOTAL + 4) * SR)
L = np.zeros(N); R = np.zeros(N)

def hz(m): return 440.0 * 2 ** ((m - 69) / 12)

def add(sig, t0, pan=0.0, gain=1.0):
    i = int(t0 * SR)
    if i < 0: sig = sig[-i:]; i = 0
    j = min(i + len(sig), N); s = sig[: j - i] * gain
    gl, gr = np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)
    L[i:j] += s * gl; R[i:j] += s * gr

def piano(m, dur=3.0, vel=0.5):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m); out = np.zeros(n)
    for k in range(1, 8):
        fk = f * k * (1 + 0.0004 * k * k)
        if fk > 12000: break
        out += (1 / k ** 1.6) * (0.6 + 0.4 * vel) * np.sin(2 * np.pi * fk * t + rng.uniform(0, 6.28)) * np.exp(-t * (1.1 + 0.55 * k + f / 900))
    att = np.minimum(1, t / 0.006)
    rel = np.ones(n); rl = int(0.25 * SR); rel[-rl:] = np.linspace(1, 0, rl)
    return (out * att + rng.normal(0, 1, n) * np.exp(-t * 90) * 0.02) * vel * rel * 0.32

def strings(notes, dur, amp, attack=1.2, release=1.4):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for m in notes:
        for det in (-0.08, 0.0, 0.09):
            f0 = hz(m) * 2 ** (det / 12)
            vib = 1 + 0.0025 * np.sin(2 * np.pi * 5.2 * t + rng.uniform(0, 6.28))
            ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
            for k in range(1, 11):
                if f0 * k > 9000: break
                out += (1 / k) * np.exp(-k / 3.5) * np.sin(k * ph + rng.uniform(0, 6.28))
    env = np.minimum(1, t / attack) * np.clip((dur - t) / release, 0, 1)
    return out * env * amp / (len(notes) * 3)

def pad(notes, dur, amp=0.05):
    n = int(dur * SR); t = np.arange(n) / SR; out = np.zeros(n)
    for m in notes:
        for det in (-0.06, 0.0, 0.07):
            f = hz(m) * 2 ** (det / 12)
            out += np.sin(2 * np.pi * f * t + rng.uniform(0, 6.28)) + 0.25 * np.sin(4 * np.pi * f * t)
    env = np.minimum(1, t / 1.4) * np.clip((dur - t) / 1.6, 0, 1)
    return out * env * amp / len(notes)

def bass(m, dur, amp=0.13):
    n = int(dur * SR); t = np.arange(n) / SR; f = hz(m)
    s = np.sin(2 * np.pi * f * t) + 0.18 * np.sin(4 * np.pi * f * t)
    return s * np.minimum(1, t / 0.05) * np.exp(-t * 0.3) * np.clip((dur - t) / 0.4, 0, 1) * amp

def lowpass(x, a):
    y = np.zeros_like(x)
    for i in range(1, len(x)): y[i] = a * y[i - 1] + (1 - a) * x[i]
    return y

def boom(amp=0.5, length=1.6):
    n = int(length * SR); t = np.arange(n) / SR
    f = 48 + 70 * np.exp(-t * 16)
    body = np.sin(2 * np.pi * np.cumsum(f) / SR) * np.exp(-t * 3.2)
    skin = lowpass(rng.normal(0, 1, n), 0.9) * np.exp(-t * 28) * 0.6
    return (body + skin) * np.minimum(1, t / 0.002) * amp

def crash(amp=0.12, length=4.0):
    n = int(length * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n); x = x - lowpass(x, 0.6)
    return x * np.exp(-t * 1.1) * np.minimum(1, t / 0.003) * amp

def riser(target, length=2.2, amp=0.09):
    n = int(length * SR); t = np.arange(n) / SR
    x = rng.normal(0, 1, n); x = x - lowpass(x, 0.7)
    env = (t / length) ** 2.4
    add(x * env * amp, target - length, -0.2); add(x[::-1][::-1] * env * amp * 0.9, target - length, 0.2)

# D major
D, A_, Bm, G, Asus = (
    dict(pad=[50, 57, 61, 66], bass=38, arp=[62, 66, 69, 73, 74, 73, 69, 66], str=[50, 57, 62, 66]),
    dict(pad=[49, 57, 64, 71], bass=37, arp=[61, 64, 69, 71, 73, 71, 69, 64], str=[49, 57, 61, 64]),
    dict(pad=[47, 54, 57, 62], bass=35, arp=[59, 62, 66, 69, 71, 69, 66, 62], str=[47, 54, 59, 62]),
    dict(pad=[43, 55, 59, 66, 69], bass=31, arp=[62, 67, 71, 69, 74, 71, 67, 66], str=[43, 55, 59, 62]),
    dict(pad=[45, 57, 62, 64, 69], bass=33, arp=[61, 64, 69, 71, 73, 71, 69, 64], str=[45, 57, 61, 64]),
)
PROG = [D, A_, Bm, G] * 3 + [Bm, G, Asus]
MEL3 = [[78], [76], [74], [74]]                 # bars 8-11, whole notes
MEL4 = [[78, 76], [79], [76, 73]]               # bars 12-14

for b, c in enumerate(PROG):
    t0 = b * BAR; sec = 0 if b < 4 else 1 if b < 8 else 2 if b < 12 else 3
    add(pad(c["pad"], BAR + 1.4, [0.045, 0.05, 0.045, 0.04][sec]), t0)
    if sec >= 1:
        add(bass(c["bass"] + 12, BAR + 0.3, [0, 0.12, 0.14, 0.17][sec]), t0)
    if sec >= 2:
        add(strings(c["str"], BAR + 0.9, 0.16 if sec == 2 else 0.26, attack=0.9 if sec == 2 else 0.5), t0 - 0.05, 0.0)
        add(strings([c["bass"]], BAR + 0.6, 0.12 if sec == 2 else 0.2, attack=0.4), t0, 0.0)
    steps = [0, 2, 4, 6] if sec == 0 else range(8)
    for k in steps:
        vel = (0.55 if k % 2 == 0 else 0.4) * [0.85, 1.0, 1.0, 1.05][sec] * rng.uniform(0.9, 1.05)
        add(piano(c["arp"][k], 2.6, vel), t0 + k * EIGHTH + abs(rng.normal(0, 0.005)), pan=-0.35 + 0.1 * k)
    # melody
    if sec == 2:
        add(piano(MEL3[b - 8][0], 3.8, 0.62), t0 + 0.01, 0.15)
        add(strings([MEL3[b - 8][0]], BAR, 0.07, attack=0.8), t0, 0.15)
    if sec == 3:
        notes = MEL4[b - 12]; d = BAR / len(notes)
        for i, m in enumerate(notes):
            add(piano(m, 3.5, 0.68), t0 + i * d + 0.01, 0.15)
            add(piano(m + 12, 3.0, 0.32), t0 + i * d + 0.012, -0.1)
            add(strings([m, m - 12], d + 0.5, 0.12, attack=0.35, release=0.6), t0 + i * d, 0.1)
    # percussion
    if sec == 1:
        add(boom(0.28), t0)
    if sec == 2:
        add(boom(0.36), t0); add(boom(0.24), t0 + 2 * BEAT)
    if sec == 3:
        for bt, a in ((0, 0.5), (1, 0.22), (2, 0.38), (3, 0.24)):
            add(boom(a), t0 + bt * BEAT)
        add(boom(0.18, 0.8), t0 + 3.5 * BEAT)
        if b == 14:   # building roll into the final chord
            for i in range(8):
                add(boom(0.12 + 0.05 * i, 0.6), t0 + 2 * BEAT + i * BEAT / 4)

# transitions
add(crash(0.07), CLIMAX); riser(CLIMAX, 2.0, 0.06)
riser(CLOSE, 2.6, 0.08)

# final chord
add(boom(0.75, 2.4), CLOSE); add(crash(0.12, 5.0), CLOSE)
fin = [38, 50, 57, 61, 64, 66, 69, 73, 76]
for i, m in enumerate(fin):
    add(piano(m, 6.5, 0.55 if m > 45 else 0.5), CLOSE + i * 0.05, pan=-0.4 + 0.1 * i)
add(piano(86, 6.0, 0.4), CLOSE + 0.5, 0.2)
add(strings([38, 50, 57, 62, 66, 69], TOTAL - CLOSE + 0.5, 0.3, attack=0.25, release=3.5), CLOSE)
add(pad([50, 57, 61, 64, 66], TOTAL - CLOSE + 1.0, 0.05), CLOSE)

# reverb
def ir(seed, secs=3.2):
    r = np.random.default_rng(seed); n = int(secs * SR); t = np.arange(n) / SR
    y = lowpass(r.normal(0, 1, n) * np.exp(-t * 2.0), 0.55); y[: int(0.015 * SR)] = 0
    return y / np.sqrt((y ** 2).sum())

def conv(x, h):
    m = len(x) + len(h); nfft = 1 << (m - 1).bit_length()
    return np.fft.irfft(np.fft.rfft(x, nfft) * np.fft.rfft(h, nfft), nfft)[: len(x)]

outL = L * 0.76 + conv(L, ir(1)) * 0.45
outR = R * 0.76 + conv(R, ir(2)) * 0.45
n = int(TOTAL * SR); outL, outR = outL[:n], outR[:n]
t = np.arange(n) / SR
env = np.minimum(1, t / 1.0) * np.clip((TOTAL - t) / 3.0, 0, 1)
outL *= env; outR *= env
# gentle bus compression (soft clip) then normalize
g = 1.0 / max(np.abs(outL).max(), np.abs(outR).max())
outL, outR = np.tanh(outL * g * 1.4) / np.tanh(1.4), np.tanh(outR * g * 1.4) / np.tanh(1.4)
outL *= 10 ** (-1 / 20); outR *= 10 ** (-1 / 20)
pcm = (np.clip(np.stack([outL, outR], 1), -1, 1) * 32767).astype("<i2")
path = sys.argv[4]
with wave.open(path, "wb") as w:
    w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes(pcm.tobytes())
print("wrote", path)
