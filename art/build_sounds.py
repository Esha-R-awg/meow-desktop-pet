"""Make Meow's ambient loops from scratch (original, so there is nothing to license).

Needs numpy and scipy (not needed by the app itself):
    pip install numpy scipy
Run from the project folder:
    python art/build_sounds.py
"""

import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, lfilter

SR = 22050
OUT = Path(__file__).resolve().parent.parent / "assets" / "sounds"
OUT.mkdir(parents=True, exist_ok=True)
rng = np.random.default_rng(11)


def lowpass(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2))
    return lfilter(b, a, x)


def highpass(x, hz, order=2):
    b, a = butter(order, hz / (SR / 2), btype="high")
    return lfilter(b, a, x)


def loop(x, seconds, fade=1.5):
    """Cut a clip that joins up with itself: the tail fades into the head."""
    n, f = int(seconds * SR), int(fade * SR)
    x = x[: n + f]
    out = x[:n].copy()
    w = np.linspace(0, 1, f)
    out[:f] = x[:f] * w + x[n:n + f] * (1 - w)
    return out


def save(name, x, peak=0.8):
    x = x / (np.max(np.abs(x)) + 1e-9) * peak
    with wave.open(str(OUT / f"{name}.wav"), "wb") as f:
        f.setnchannels(1)
        f.setsampwidth(2)
        f.setframerate(SR)
        f.writeframes((x * 32767).astype("<i2").tobytes())
    print(name, f"{len(x) / SR:.1f}s")


# ---- rain: soft hiss with slow gusts and tiny drops ---------------------------------
def rain(seconds=20):
    n = int((seconds + 1.5) * SR)
    hiss = lowpass(highpass(rng.normal(size=n), 400), 5500)
    gust = 0.75 + 0.25 * lowpass(rng.normal(size=n), 0.4) / 0.2
    drops = np.zeros(n)
    for i in rng.integers(0, n - 400, size=int(seconds * 26)):
        k = np.arange(300)
        drops[i:i + 300] += rng.uniform(0.3, 1.0) * np.sin(2 * np.pi * rng.uniform(1800, 3800) * k / SR) * np.exp(-k / 45)
    return loop(hiss * np.clip(gust, 0.4, 1.2) * 0.6 + drops * 0.35, seconds)


# ---- purr: breathing, low rumble pulsing about 25 times a second -------------------------
def purr(seconds=12):
    n = int((seconds + 1.5) * SR)
    t = np.arange(n) / SR
    rumble = lowpass(rng.normal(size=n), 220, 3) + 0.5 * np.sin(2 * np.pi * 52 * t)
    pulse = 0.55 + 0.45 * np.sin(2 * np.pi * 25 * t)
    breath = 0.65 + 0.35 * np.sin(2 * np.pi * 0.25 * t - 1.2)       # in and out every 4 s
    return loop(rumble * pulse * breath, seconds)


# ---- cozy chords: a slow electric-piano loop with a little vinyl crackle -----------------
def midi(m):
    return 440.0 * 2 ** ((m - 69) / 12)


def epiano(freq, dur):
    n = int(dur * SR)
    t = np.arange(n) / SR
    env = np.exp(-t * 1.5) * (1 - np.exp(-t * 60))
    tone = (np.sin(2 * np.pi * freq * t) + 0.35 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t * 3)
            + 0.12 * np.sin(2 * np.pi * 4 * freq * t) * np.exp(-t * 6))
    tone *= 1 + 0.06 * np.sin(2 * np.pi * 4.5 * t)                  # gentle tremolo
    return tone * env


def chords(bpm=68, bars=8):
    beat = 60.0 / bpm
    bar = 4 * beat
    prog = [(53, (57, 60, 64, 67)), (52, (55, 59, 62, 67)), (50, (53, 57, 60, 65)), (48, (52, 55, 59, 64))]  # Fmaj7 Em7 Dm7 Cmaj7
    total = int((bars * bar + 2.0) * SR)
    mix = np.zeros(total)
    for b in range(bars):
        bass, notes = prog[b % 4]
        start = int(b * bar * SR)
        for i, m in enumerate((bass - 12,)):
            tone = epiano(midi(m), bar) * 0.9
            mix[start:start + len(tone)] += tone[: total - start]
        for i, m in enumerate(notes):
            off = int(i * 0.045 * SR)                              # lightly rolled chord
            tone = epiano(midi(m), bar + 0.8) * 0.45
            mix[start + off:start + off + len(tone)] += tone[: max(0, total - start - off)]
        for k in (1, 3):                                           # soft off-beat tap
            p = start + int(k * beat * SR)
            tick = lowpass(rng.normal(size=int(0.05 * SR)), 1800) * np.exp(-np.arange(int(0.05 * SR)) / (0.01 * SR)) * 0.25
            mix[p:p + len(tick)] += tick
    crackle = np.zeros(total)
    for i in rng.integers(0, total - 40, size=int(total / SR * 14)):
        crackle[i:i + 30] += rng.uniform(0.02, 0.07) * rng.normal(size=30)
    out = lowpass(mix, 3200) + crackle                              # a warm, tape-like top end
    return loop(out, bars * bar, fade=2.0)


save("rain", rain())
save("purr", purr(), 0.9)
save("cozy", chords(), 0.75)
