"""Second-generation cartoon SFX: layered, filtered, punchier.

Each hit is built like a sound designer would: sub thump + body + click + tail,
with resonant (FFT) filters and a little saturation. These replace the first
generation versions of the same name and add new ones (animals, footsteps,
transitions). Imported at the bottom of audio.py.
"""
from __future__ import annotations

import numpy as np

from .audio import SR, TAU, _band, _env, _exp, _noise, _norm, _phase, _t


# ------------------------------------------------------------------ tools
def _reso(x, peaks):
    """Frequency-domain resonances: peaks = [(freq, width_hz, gain), ...]."""
    if len(x) < 16:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.zeros_like(f)
    for fc, w, g in peaks:
        m += g * np.exp(-0.5 * ((f - fc) / w) ** 2)
    return np.fft.irfft(X * m, len(x))


def _sweep(x, f_from, f_to, width=0.6, frame=1024):
    """Time-varying band-pass (STFT) whose centre glides f_from -> f_to (log)."""
    hop = frame // 4
    n = len(x)
    pad = np.pad(x, (frame, frame))
    win = np.hanning(frame)
    out = np.zeros_like(pad)
    norm = np.zeros_like(pad)
    f = np.fft.rfftfreq(frame, 1 / SR)
    steps = max(1, (len(pad) - frame) // hop)
    for i in range(steps):
        a = i * hop
        k = min(1.0, max(0.0, (a - frame) / max(n, 1)))
        fc = f_from * (f_to / f_from) ** k
        m = np.exp(-0.5 * (np.log2(np.maximum(f, 20) / fc) / width) ** 2)
        seg = np.fft.irfft(np.fft.rfft(pad[a:a + frame] * win) * m, frame)
        out[a:a + frame] += seg * win
        norm[a:a + frame] += win ** 2
    out /= np.maximum(norm, 1e-6)
    return out[frame:frame + n]


def _sat(x, drive=1.6):
    return np.tanh(x * drive) / np.tanh(drive)


def _thump(f0, f1, dur, rate):
    t = _t(dur)
    f = f1 + (f0 - f1) * np.exp(-t * 30)
    return np.sin(_phase(f)) * _exp(len(t), rate)


def _click(rng, dur=0.012, lo=2500, hi=9000):
    n = int(dur * SR)
    return _band(_noise(n, rng), lo, hi) * _exp(n, 1 / dur * 4)


def _mix(n, *parts):
    y = np.zeros(n)
    for p, off in parts:
        i = int(off * SR)
        if i < n:
            m = min(len(p), n - i)
            y[i:i + m] += p[:m]
    return y


def _saw(f, n):
    ph = np.cumsum(f) / SR
    return 2 * (ph % 1.0) - 1


# ------------------------------------------------------------------ hits
def punch(rng):
    n = int(0.32 * SR)
    body = _reso(_noise(n, rng), [(420, 160, 1.0), (1100, 300, 0.6), (2300, 500, 0.25)]) * _exp(n, 32)
    y = _mix(n, (_thump(160, 55, 0.3, 16) * 1.1, 0), (body * 1.4, 0), (_click(rng) * 0.9, 0))
    return _norm(_sat(_norm(y, 1.0), 2.2), 0.95)


def impact(rng):
    n = int(0.75 * SR)
    tail = _band(_noise(n, rng), 60, 700) * _exp(n, 5.5) * 0.5
    crack = _reso(_noise(n, rng), [(1800, 600, 1.0), (3500, 900, 0.5)]) * _exp(n, 40)
    y = _mix(n, (punch(rng), 0), (_thump(110, 38, 0.7, 6) * 0.9, 0), (tail, 0.01), (crack * 0.6, 0))
    return _norm(_sat(_norm(y, 1.0), 1.8), 0.98)


def thud(rng):
    n = int(0.5 * SR)
    body = _band(_noise(n, rng), 70, 650) * _exp(n, 16)
    dust = _band(_noise(n, rng), 1200, 5000) * (np.minimum(1, np.arange(n) / (0.03 * SR)) * _exp(n, 9)) * 0.18
    y = _mix(n, (_thump(120, 42, 0.45, 9) * 1.2, 0), (body * 0.9, 0), (_click(rng, 0.008, 800, 3000) * 0.5, 0),
             (dust, 0.02))
    return _norm(_sat(_norm(y, 1.0), 1.6), 0.95)


def thud_soft(rng):
    return thud(rng)[: int(0.35 * SR)] * np.linspace(1, 0.2, int(0.35 * SR)) * 0.6


def splat(rng):
    n = int(0.55 * SR)
    wet = np.zeros(n)
    for i in range(6):
        m = int(rng.uniform(0.02, 0.07) * SR)
        b = _reso(_noise(m, rng), [(rng.uniform(500, 1400), 220, 1.0), (rng.uniform(1800, 3200), 400, 0.5)])
        b *= _exp(m, rng.uniform(40, 80))
        j = int((0.0 if i == 0 else rng.uniform(0.0, 0.12)) * SR)
        wet[j:j + m] += b[: n - j] * (1.0 if i == 0 else rng.uniform(0.3, 0.6))
    squish = np.sin(_phase(240 * np.exp(-_t(0.55) * 5) + 70)) * _exp(n, 10) * 0.6
    drops = np.zeros(n)
    for _ in range(5):
        f = rng.uniform(1300, 2600)
        d = np.sin(_phase(np.linspace(f, f * 1.6, int(0.03 * SR)))) * _exp(int(0.03 * SR), 90) * 0.25
        j = int(rng.uniform(0.12, 0.42) * SR)
        drops[j:j + len(d)] += d[: n - j]
    return _norm(_sat(wet * 1.3 + squish + drops, 1.5), 0.92)


def slap(rng):
    n = int(0.25 * SR)
    y = _reso(_noise(n, rng), [(1500, 500, 1.0), (3800, 1200, 0.7)]) * _exp(n, 55)
    y += _thump(220, 120, 0.25, 30)[:n] * 0.3
    return _norm(_sat(y, 2.0), 0.95)


def bonk(rng):
    n = int(0.45 * SR)
    t = _t(0.45)
    wood = sum(np.sin(TAU * f * t) * a for f, a in ((520, 1.0), (1370, 0.45), (2510, 0.2))) * _exp(n, 16)
    return _norm(_mix(n, (wood, 0), (_click(rng, 0.006, 1500, 6000) * 0.6, 0), (_thump(200, 90, 0.45, 20) * 0.4, 0)), 0.9)


def pan_hit(rng):
    n = int(1.4 * SR)
    t = _t(1.4)
    ring = sum(np.sin(TAU * f * t + rng.uniform(0, 6)) * a * np.exp(-t * d)
               for f, a, d in ((410, 1.0, 3.0), (1013, 0.7, 4.0), (1650, 0.5, 5.0), (2840, 0.35, 7.0), (4100, 0.2, 9)))
    return _norm(ring * (1 + 0.15 * np.sin(TAU * 6 * t)) + np.pad(_click(rng), (0, n - int(0.012 * SR))) * 0.8, 0.9)


# ------------------------------------------------------------------ air
def whoosh(rng, dur=0.42, f0=280, f1=2600):
    n = int(dur * SR)
    x = _noise(n, rng)
    k = np.linspace(0, 1, n)
    y = _sweep(x, f0, f1, 0.7) * (np.sin(np.pi * k ** 0.8) ** 1.6)
    y += _sweep(_noise(n, rng), f0 * 2, f1 * 1.5, 0.35) * (np.sin(np.pi * k) ** 3) * 0.4
    return _norm(y, 0.75)


def whoosh_short(rng):
    return whoosh(rng, 0.22, 500, 3500) * 0.85


def swish(rng):
    """Soft camera-cut swoosh."""
    return whoosh(rng, 0.18, 1200, 5200) * 0.55


def zip_(rng):
    t = _t(0.22)
    f = 350 + 3800 * (t / 0.22) ** 2.2
    tone = np.sin(_phase(f)) * 0.35 + np.sin(_phase(f * 2)) * 0.1
    return _norm((tone + whoosh(rng, 0.22, 800, 6000) * 0.6) * _env(len(t), 0.003, 0.04), 0.7)


# ------------------------------------------------------------------ toons
def boing(rng):
    t = _t(0.62)
    f = (170 + 120 * (t / 0.62) ** 0.6) * (1 + 0.18 * np.sin(TAU * 16 * t) * np.exp(-t * 4))
    ph = _phase(f)
    y = np.sin(ph) + 0.35 * np.sin(2 * ph) + 0.12 * np.sin(3 * ph)
    return _norm(y * _exp(len(t), 4.5) * _env(len(t), 0.004, 0.05), 0.85)


def pop(rng):
    n = int(0.09 * SR)
    t = _t(0.09)
    y = np.sin(_phase(380 + 900 * np.exp(-t * 60))) * _exp(n, 45)
    return _norm(_mix(n, (y, 0), (_click(rng, 0.004, 1500, 5000) * 0.4, 0)), 0.85)


def blip(rng):
    """Speech-bubble appear."""
    t = _t(0.07)
    return np.sin(_phase(650 + 500 * t / 0.07)) * _exp(len(t), 50) * 0.6


def slip(rng):
    t = _t(0.38)
    f = 700 + 2600 * (t / 0.38) ** 0.6
    f = f * (1 + 0.03 * np.sin(TAU * 28 * t))
    ph = _phase(f)
    y = np.sin(ph) + 0.25 * np.sin(2 * ph) + _band(_noise(len(t), rng), 2000, 7000) * 0.08
    return _norm(y * _env(len(t), 0.005, 0.1), 0.65)


def shock(rng):
    """Cartoon 'bwip!' + tiny spring: the moment someone notices."""
    t = _t(0.16)
    up = np.sin(_phase(500 + 1900 * (t / 0.16) ** 1.5)) * _env(len(t), 0.003, 0.03)
    b = boing(rng)[: int(0.3 * SR)] * 0.35
    return _norm(np.concatenate([up * 0.7, b]), 0.7)


def boom(rng):
    """Low cinematic hit for extreme close-ups."""
    n = int(1.0 * SR)
    y = _thump(90, 30, 1.0, 3.5)[:n] + _band(_noise(n, rng), 30, 220) * _exp(n, 4) * 0.5
    return _norm(_sat(y, 1.3), 0.9)


def chomp(rng):
    n = int(0.18 * SR)
    y = _reso(_noise(n, rng), [(900, 300, 1.0), (2600, 700, 0.6)]) * _exp(n, 35)
    y += _thump(260, 140, 0.18, 30)[:n] * 0.4
    return _norm(y, 0.8)


# ------------------------------------------------------------------ feet
def step(rng):
    n = int(0.12 * SR)
    y = _band(_noise(n, rng), 90, 900) * _exp(n, 45) + _thump(140, 80, 0.12, 40)[:n] * 0.5
    y += _band(_noise(n, rng), 1500, 5000) * _exp(n, 70) * 0.12
    return _norm(y, 0.6)


def tip(rng, f=880):
    t = _t(0.1)
    return np.sin(TAU * f * t) * _exp(len(t), 35) * 0.35 + np.sin(TAU * f * 2 * t) * _exp(len(t), 60) * 0.1


def paw(rng):
    return step(rng)[: int(0.06 * SR)] * 0.6


# ------------------------------------------------------------------ animals
def bark(rng, n_barks=2):
    out = []
    for k in range(n_barks):
        d = 0.14
        t = _t(d)
        f0 = (520 - 220 * t / d) * rng.uniform(0.95, 1.05)
        src = _saw(f0, len(t)) + _noise(len(t), rng) * 0.35
        y = _reso(src, [(900, 220, 1.0), (1700, 300, 0.6), (2900, 500, 0.25)])
        y *= np.minimum(1, np.arange(len(t)) / (0.006 * SR)) * _exp(len(t), 14)
        out.append(_norm(y, 0.9))
        out.append(np.zeros(int(0.1 * SR)))
    return _norm(np.concatenate(out), 0.85)


def meow(rng):
    d = 0.6
    t = _t(d)
    f0 = 560 + 340 * np.sin(np.pi * (t / d) ** 0.8)
    src = _saw(f0, len(t))
    k = t / d
    y = np.zeros_like(t)
    for i in range(0, len(t), 512):
        seg = src[i:i + 512]
        kk = k[min(i, len(k) - 1)]
        f1 = 400 + 600 * np.sin(np.pi * kk)
        y[i:i + 512] = _reso(seg, [(f1, 180, 1.0), (f1 * 2.4, 300, 0.5)])[: len(seg)]
    return _norm(y * _env(len(t), 0.03, 0.12), 0.7)


def flap(rng, dur=0.6):
    n = int(dur * SR)
    y = np.zeros(n)
    for j in range(0, n, int(SR / 9)):
        m = int(0.06 * SR)
        b = _band(_noise(m, rng), 250, 1400) * np.sin(np.linspace(0, np.pi, m)) ** 2
        y[j:j + m] += b[: n - j]
    return _norm(y, 0.5)


def tweet(rng):
    out = np.zeros(int(0.9 * SR))
    for i in range(4):
        d = rng.uniform(0.06, 0.1)
        t = _t(d)
        f = rng.uniform(3200, 4200) - 1500 * (t / d) + 300 * np.sin(TAU * 40 * t)
        b = np.sin(_phase(f)) * np.sin(np.pi * t / d) ** 2 * 0.35
        j = int((i * 0.17 + rng.uniform(0, 0.04)) * SR)
        out[j:j + len(b)] += b
    return out


def cluck(rng):
    out = np.zeros(int(0.6 * SR))
    for i in range(3):
        t = _t(0.09)
        src = _saw(420 + 200 * np.exp(-t * 30), len(t))
        b = _reso(src, [(1100, 300, 1.0), (2400, 500, 0.4)]) * _exp(len(t), 25)
        j = int(i * 0.16 * SR)
        out[j:j + len(b)] += _norm(b, 0.6)
    return out


# ------------------------------------------------------------------ space
def room(stereo, wet=0.12, decay=0.32, seed=7, lp=6000):
    """Small-room reverb by FFT convolution with a decaying noise IR (stereo)."""
    if wet <= 0 or stereo.shape[1] < 16:
        return stereo
    rng = np.random.default_rng(seed)
    n_ir = int(decay * 1.6 * SR)
    t = np.arange(n_ir) / SR
    out = stereo.copy()
    for ch in range(stereo.shape[0]):
        ir = _band(rng.standard_normal(n_ir), 200, lp) * np.exp(-t * 6.9 / decay)
        ir[: int(0.012 * SR)] *= np.linspace(0, 1, int(0.012 * SR))
        ir /= np.sqrt((ir ** 2).sum()) + 1e-9
        L = stereo.shape[1] + n_ir
        nfft = 1 << (L - 1).bit_length()
        y = np.fft.irfft(np.fft.rfft(stereo[ch], nfft) * np.fft.rfft(ir, nfft), nfft)[: stereo.shape[1]]
        out[ch] = stereo[ch] + y * wet
    return out


UPGRADES = {
    "punch": punch, "impact": impact, "thud": thud, "thud_soft": thud_soft, "splat": splat, "slap": slap,
    "bonk": bonk, "pan_hit": pan_hit, "whoosh": whoosh, "whoosh_short": whoosh_short, "swish": swish,
    "zip": zip_, "boing": boing, "pop": pop, "blip": blip, "slip": slip, "shock": shock, "boom": boom,
    "chomp": chomp, "step": step, "tip": tip, "paw": paw, "bark": bark, "meow": meow, "flap": flap,
    "tweet": tweet, "cluck": cluck,
}
