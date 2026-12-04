"""Procedural audio: music beds, cartoon SFX and gibberish character voices.

Everything is synthesised with numpy (no samples, no licences needed).
Gibberish speech follows the Vietnamese tone marks of the line it "says", so a
bubble saying "Trời ơi!" sounds like a garbled cartoon voice with the right
melody. Real voice-over files can be dropped in instead via ``voice_file``.
"""
from __future__ import annotations

import math
import os
import subprocess
import unicodedata
import wave

import numpy as np

SR = 44100
TAU = 2 * np.pi


# =================================================================== basics
def _t(dur):
    return np.arange(int(max(dur, 0.001) * SR)) / SR


def _phase(f):
    return TAU * np.cumsum(f) / SR


def _env(n, a=0.005, r=0.05, hold=None):
    e = np.ones(n)
    na, nr = int(a * SR), int(r * SR)
    if na > 0:
        e[:na] = np.linspace(0, 1, min(na, n))[: min(na, n)]
    if nr > 0 and nr < n:
        e[-nr:] *= np.linspace(1, 0, nr)
    return e


def _exp(n, rate):
    return np.exp(-np.arange(n) / SR * rate)


def _noise(n, rng):
    return rng.uniform(-1, 1, n)


def _band(x, lo=0, hi=SR / 2):
    """Brick-ish FFT band-pass with soft edges."""
    if len(x) < 8:
        return x
    X = np.fft.rfft(x)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    m = np.ones_like(f)
    if lo > 0:
        m *= 1 / (1 + (lo / np.maximum(f, 1)) ** 4)
    if hi < SR / 2:
        m *= 1 / (1 + (f / hi) ** 4)
    return np.fft.irfft(X * m, len(x))


def _norm(x, peak=0.9):
    m = np.max(np.abs(x)) if len(x) else 0
    return x * (peak / m) if m > 1e-9 else x


def _sine_sweep(f0, f1, dur, curve=1.0):
    t = _t(dur)
    k = (t / max(dur, 1e-6)) ** curve
    return np.sin(_phase(f0 + (f1 - f0) * k))


def _cat(*xs):
    return np.concatenate(xs)


def _place(buf, x, t0, gain=1.0, pan=0.0):
    i = int(t0 * SR)
    if i >= buf.shape[1] or len(x) == 0:
        return
    if i < 0:
        x = x[-i:]
        i = 0
    n = min(len(x), buf.shape[1] - i)
    l = math.cos((pan + 1) * math.pi / 4) * math.sqrt(2)
    r = math.sin((pan + 1) * math.pi / 4) * math.sqrt(2)
    buf[0, i:i + n] += x[:n] * gain * l
    buf[1, i:i + n] += x[:n] * gain * r


# ==================================================================== SFX
def sfx_pop(rng):
    return _sine_sweep(500, 1400, 0.07, 0.5) * _exp(int(0.07 * SR), 40) * 0.9


def sfx_boing(rng):
    t = _t(0.55)
    f = 160 + 140 * (t / 0.55) + 40 * np.sin(TAU * 14 * t) * np.exp(-t * 3)
    return np.sin(_phase(f)) * _exp(len(t), 5) * 0.9


def sfx_whoosh(rng, dur=0.38):
    n = int(dur * SR)
    x = _noise(n, rng)
    lo = _band(x, 200, 900)
    hi = _band(x, 900, 5000)
    k = np.linspace(0, 1, n)
    y = lo * (1 - k) + hi * k
    return _norm(y * np.sin(np.pi * k) ** 1.5, 0.7)


def sfx_whoosh_short(rng):
    return sfx_whoosh(rng, 0.2) * 0.8


def sfx_thud(rng):
    n = int(0.32 * SR)
    body = _sine_sweep(110, 42, 0.32, 0.4) * _exp(n, 11)
    click = _band(_noise(n, rng), 60, 1200) * _exp(n, 45)
    return _norm(body + click * 0.8, 1.0)


def sfx_punch(rng):
    n = int(0.25 * SR)
    return _norm(_band(_noise(n, rng), 80, 3000) * _exp(n, 30) + _sine_sweep(150, 60, 0.25) * _exp(n, 18), 1.0)


def sfx_impact(rng):
    n = int(0.6 * SR)
    p = sfx_punch(rng)
    y = np.zeros(n)
    y[: len(p)] += p
    y += _band(_noise(n, rng), 40, 400) * _exp(n, 6) * 0.6
    return _norm(y, 1.0)


def sfx_splat(rng):
    n = int(0.4 * SR)
    nz = _band(_noise(n, rng), 100, 1500) * _exp(n, 12)
    sq = _sine_sweep(380, 90, 0.4, 0.6) * _exp(n, 9) * 0.5
    return _norm(nz + sq, 0.95)


def sfx_slip(rng):
    t = _t(0.32)
    f = 900 + 2200 * (t / 0.32) ** 0.7 + 60 * np.sin(TAU * 30 * t)
    return np.sin(_phase(f)) * _env(len(t), 0.005, 0.08) * 0.6


def sfx_slide_up(rng):
    t = _t(0.5)
    f = 400 * 2 ** (2.2 * t / 0.5) * (1 + 0.02 * np.sin(TAU * 6 * t))
    return np.sin(_phase(f)) * _env(len(t), 0.02, 0.06) * 0.55


def sfx_slide_down(rng):
    t = _t(0.7)
    f = 1500 * 2 ** (-2.3 * t / 0.7) * (1 + 0.02 * np.sin(TAU * 6 * t))
    return np.sin(_phase(f)) * _env(len(t), 0.02, 0.08) * 0.55


def sfx_zip(rng):
    t = _t(0.18)
    f = 300 + 3200 * (t / 0.18) ** 2
    return np.sin(_phase(f)) * _env(len(t), 0.003, 0.03) * 0.5


def _bell(f, dur, partials=((1, 1.0), (2.76, 0.5), (5.4, 0.25), (8.9, 0.12)), rate=3.5):
    t = _t(dur)
    y = sum(a * np.sin(TAU * f * p * t) * np.exp(-t * rate * (1 + p * 0.3)) for p, a in partials)
    return y


def sfx_ding(rng):
    return _norm(_bell(1320, 1.1), 0.6)


def sfx_sparkle(rng):
    out = np.zeros(int(0.8 * SR))
    for i, f in enumerate((1568, 1976, 2349, 2637, 3136)):
        b = _bell(f, 0.4, rate=9) * 0.35
        i0 = int(i * 0.07 * SR)
        out[i0:i0 + len(b)] += b[: len(out) - i0]
    return _norm(out, 0.5)


def sfx_bonk(rng):
    t = _t(0.25)
    return _norm(np.sin(TAU * 820 * t) * np.exp(-t * 30) + 0.5 * np.sin(TAU * 1730 * t) * np.exp(-t * 45), 0.9)


def sfx_pan_hit(rng):
    t = _t(1.0)
    y = sum(a * np.sin(TAU * f * t) * np.exp(-t * r) for f, a, r in ((420, 1, 5), (1130, 0.6, 7), (2210, 0.4, 9), (3170, 0.25, 12)))
    return _norm(y + _band(_noise(len(t), rng), 1000, 8000) * np.exp(-t * 40), 0.95)


def sfx_fart(rng):
    t = _t(0.7)
    f = 85 + 25 * np.sin(TAU * 3 * t) + rng.normal(0, 8, len(t)).cumsum() * 0.02
    ph = _phase(f)
    saw = sum(np.sin(k * ph) / k for k in range(1, 14))
    am = 0.6 + 0.4 * np.sin(TAU * 31 * t + rng.uniform(0, 6))
    y = _band(saw * am, 40, 900) * _env(len(t), 0.02, 0.15)
    return _norm(y, 0.9)


def sfx_record_scratch(rng):
    n = int(0.45 * SR)
    t = _t(0.45)
    x = _band(_noise(n, rng), 300, 4000)
    mod = np.sin(TAU * (6 + 10 * t) * t) ** 2
    tone = np.sin(_phase(600 + 900 * np.sin(TAU * 5 * t)))
    return _norm((x * 0.7 + tone * 0.4) * mod * _env(n, 0.005, 0.05), 0.8)


def _kick(rng, dur=0.3):
    n = int(dur * SR)
    return _sine_sweep(140, 45, dur, 0.35) * _exp(n, 12)


def _snare(rng, dur=0.2):
    n = int(dur * SR)
    return _band(_noise(n, rng), 1200, 9000) * _exp(n, 22) * 0.7 + np.sin(TAU * 190 * _t(dur)) * _exp(n, 30) * 0.4


def _hat(rng, dur=0.05):
    n = int(dur * SR)
    return _band(_noise(n, rng), 6000, 16000) * _exp(n, 80) * 0.5


def _tom(f, rng, dur=0.25):
    n = int(dur * SR)
    return _sine_sweep(f * 1.4, f, dur, 0.4) * _exp(n, 10)


def sfx_rimshot(rng):
    out = np.zeros(int(1.3 * SR))
    m = int(0.9 * SR)
    cym = _band(_noise(m, rng), 4000, 15000) * _exp(m, 4) * 0.5
    k = _kick(rng, 0.3) * 0.6
    cym[: len(k)] += k
    for t0, x in ((0.0, _tom(180, rng) * 0.8), (0.18, _tom(130, rng) * 0.8), (0.42, cym)):
        i = int(t0 * SR)
        out[i:i + len(x)] += x[: len(out) - i]
    return _norm(out, 0.9)


def sfx_drumroll(rng):
    out = np.zeros(int(1.4 * SR))
    for i in range(48):
        s = _snare(rng, 0.08) * (0.4 + 0.6 * i / 48)
        j = int(i * 0.027 * SR)
        out[j:j + len(s)] += s[: len(out) - j]
    return _norm(out, 0.7)


def _pluck(f, dur, bright=1.0, decay=4.0):
    t = _t(dur)
    y = np.zeros_like(t)
    for k in range(1, 9):
        if f * k > 12000:
            break
        y += np.sin(TAU * f * k * t) / k ** (1.6 - 0.5 * bright) * np.exp(-t * (decay + k * 1.8))
    return y * _env(len(t), 0.002, 0.03)


def sfx_tiptoe(rng):
    out = np.zeros(int(0.6 * SR))
    for i, f in enumerate((784, 659, 784, 659)):
        p = _pluck(f, 0.12, decay=25) * 0.5
        j = int(i * 0.14 * SR)
        out[j:j + len(p)] += p[: len(out) - j]
    return out


def sfx_steps(rng):
    out = np.zeros(int(0.6 * SR))
    for i in range(8):
        s = sfx_bonk(rng)[: int(0.05 * SR)] * (0.35 if i % 2 else 0.25)
        j = int(i * 0.07 * SR)
        out[j:j + len(s)] += s
    return out


def sfx_poof(rng):
    n = int(0.6 * SR)
    x = _band(_noise(n, rng), 150, 2500)
    e = np.minimum(1, np.arange(n) / (0.04 * SR)) * _exp(n, 7)
    return _norm(x * e, 0.7)


def sfx_glass(rng):
    n = int(0.9 * SR)
    out = _band(_noise(n, rng), 3000, 14000) * _exp(n, 18) * 0.7
    for i in range(7):
        b = _bell(rng.uniform(2500, 5000), 0.4, rate=14) * 0.2
        j = int(rng.uniform(0.02, 0.45) * SR)
        out[j:j + len(b)] += b[: n - j]
    return _norm(out, 0.8)


def sfx_water_splash(rng):
    n = int(0.7 * SR)
    out = _band(_noise(n, rng), 300, 5000) * _exp(n, 8)
    for i in range(6):
        d = _sine_sweep(900, 1800, 0.05) * _exp(int(0.05 * SR), 40) * 0.3
        j = int(rng.uniform(0.05, 0.5) * SR)
        out[j:j + len(d)] += d[: n - j]
    return _norm(out, 0.8)


def sfx_crunch(rng):
    n = int(0.35 * SR)
    g = np.zeros(n)
    for i in range(14):
        j = int(rng.uniform(0, 0.3) * SR)
        m = int(0.012 * SR)
        g[j:j + m] += _noise(m, rng)[: n - j] * rng.uniform(0.4, 1)
    return _norm(_band(g, 500, 7000), 0.8)


def sfx_cash(rng):
    out = np.zeros(int(1.0 * SR))
    c = _band(_noise(int(0.04 * SR), rng), 2000, 9000) * 0.6
    out[: len(c)] += c
    b = _bell(2093, 0.9) * 0.5 + _bell(2637, 0.9) * 0.35
    j = int(0.08 * SR)
    out[j:j + len(b)] += b[: len(out) - j]
    return _norm(out, 0.7)


def sfx_heartbeat(rng):
    out = np.zeros(int(0.8 * SR))
    for t0, a in ((0, 1), (0.22, 0.7)):
        k = _kick(rng, 0.25) * a
        j = int(t0 * SR)
        out[j:j + len(k)] += k
    return _norm(_band(out, 20, 300), 0.9)


def sfx_gulp(rng):
    n = int(0.3 * SR)
    return _norm(_sine_sweep(420, 140, 0.3, 0.5) * _exp(n, 9) + _band(_noise(n, rng), 200, 900) * _exp(n, 25) * 0.3, 0.8)


def sfx_squeak(rng):
    t = _t(0.25)
    return np.sin(_phase(1300 + 250 * np.sin(TAU * 18 * t))) * _env(len(t), 0.01, 0.05) * 0.45


def _brass(f, dur, vib=0.0):
    t = _t(dur)
    ph = _phase(f * (1 + vib * np.sin(TAU * 5.5 * t)))
    y = sum(np.sin(k * ph) / k ** 0.9 for k in range(1, 12))
    return _band(y, 60, 2500) * _env(len(t), 0.03, 0.1)


def sfx_sad_trombone(rng):
    notes = [(311, 0.32), (294, 0.32), (277, 0.32), (262, 1.0)]
    out = []
    for i, (f, d) in enumerate(notes):
        b = _brass(f / 2, d, vib=0.012 if i == 3 else 0.0)
        if i == 3:
            b *= 1 + 0.25 * np.sin(TAU * 6 * _t(d))
        out.append(b)
    return _norm(_cat(*out), 0.8)


def sfx_tada(rng):
    out = np.zeros(int(1.3 * SR))
    a = _brass(523, 0.14) + _brass(659, 0.14)
    out[: len(a)] += a
    b = _brass(523, 1.0) + _brass(659, 1.0) * 0.8 + _brass(784, 1.0) * 0.7
    j = int(0.16 * SR)
    out[j:j + len(b)] += b[: len(out) - j]
    return _norm(out, 0.8)


def sfx_suspense(rng):
    t = _t(1.6)
    y = sum(np.sin(TAU * f * t) for f in (65.4, 77.8, 98.0)) * (0.6 + 0.4 * np.sin(TAU * 9 * t))
    return _norm(y * _env(len(t), 0.2, 0.3), 0.6)


def sfx_alert(rng):
    out = np.zeros(int(0.3 * SR))
    for i, f in enumerate((1760, 2349)):
        b = np.sin(TAU * f * _t(0.09)) * _env(int(0.09 * SR), 0.003, 0.03) * 0.5
        j = int(i * 0.1 * SR)
        out[j:j + len(b)] += b
    return out


def sfx_tweet(rng):
    out = np.zeros(int(1.2 * SR))
    for i in range(5):
        t = _t(0.12)
        b = np.sin(_phase(2800 + 1200 * np.sin(TAU * 16 * t))) * _env(len(t), 0.005, 0.04) * 0.3
        j = int(i * 0.22 * SR)
        out[j:j + len(b)] += b
    return out


def sfx_phone_ring(rng):
    out = []
    for _ in range(2):
        t = _t(0.4)
        out.append((np.sin(TAU * 1400 * t) + np.sin(TAU * 1700 * t)) * (np.sin(TAU * 20 * t) > 0) * 0.25)
        out.append(np.zeros(int(0.2 * SR)))
    return _cat(*out)


def sfx_knock(rng):
    out = np.zeros(int(0.6 * SR))
    for i in range(3):
        k = _band(_noise(int(0.06 * SR), rng), 100, 1500) * _exp(int(0.06 * SR), 60) + _tom(160, rng, 0.06)
        j = int(i * 0.16 * SR)
        out[j:j + len(k)] += k
    return _norm(out, 0.8)


def sfx_bubble(rng):
    return sfx_pop(rng) * 0.4


def sfx_explosion(rng):
    n = int(1.6 * SR)
    y = _band(_noise(n, rng), 30, 1500) * _exp(n, 3.5)
    k = _kick(rng, 0.5) * 0.8
    y[: len(k)] += k
    return _norm(y, 1.0)


def sfx_magic(rng):
    out = np.zeros(int(1.0 * SR))
    for i in range(10):
        b = _bell(1000 * 2 ** (i / 7), 0.4, rate=10) * 0.2
        j = int(i * 0.05 * SR)
        out[j:j + len(b)] += b[: len(out) - j]
    p = sfx_poof(rng)
    out[: len(p)] += p * 0.4
    return _norm(out, 0.6)


def sfx_clap(rng):
    out = np.zeros(int(1.4 * SR))
    for i in range(40):
        c = _band(_noise(int(0.03 * SR), rng), 800, 6000) * _exp(int(0.03 * SR), 90) * rng.uniform(0.3, 0.8)
        j = int(rng.uniform(0, 1.3) * SR)
        out[j:j + len(c)] += c[: len(out) - j]
    return _norm(out, 0.7)


def sfx_crickets(rng):
    out = np.zeros(int(1.5 * SR))
    for i in range(3):
        t = _t(0.25)
        c = np.sin(TAU * 4500 * t) * (np.sin(TAU * 40 * t) > 0.3) * _env(len(t), 0.01, 0.05) * 0.18
        j = int((0.1 + i * 0.5) * SR)
        out[j:j + len(c)] += c
    return out


def sfx_snore(rng):
    n = int(1.4 * SR)
    t = _t(1.4)
    y = _band(_noise(n, rng), 80, 600) * (0.5 + 0.5 * np.sin(TAU * 35 * t)) * np.sin(np.pi * t / 1.4)
    return _norm(y, 0.6)


def sfx_cartoon_run(rng):
    t = _t(0.6)
    y = np.sin(_phase(500 + 2500 * (t / 0.6) ** 1.5)) * 0.4
    st = sfx_steps(rng)
    y[: len(st)] += st[: len(y)]
    return _norm(y * _env(len(t), 0.01, 0.1), 0.7)


SFX = {
    "pop": sfx_pop, "boing": sfx_boing, "whoosh": sfx_whoosh, "whoosh_short": sfx_whoosh_short,
    "thud": sfx_thud, "punch": sfx_punch, "impact": sfx_impact, "splat": sfx_splat, "slip": sfx_slip,
    "slide_up": sfx_slide_up, "slide_down": sfx_slide_down, "zip": sfx_zip, "ding": sfx_ding,
    "sparkle": sfx_sparkle, "bonk": sfx_bonk, "pan_hit": sfx_pan_hit, "fart": sfx_fart,
    "record_scratch": sfx_record_scratch, "rimshot": sfx_rimshot, "drumroll": sfx_drumroll,
    "tiptoe": sfx_tiptoe, "steps": sfx_steps, "poof": sfx_poof, "glass": sfx_glass,
    "water_splash": sfx_water_splash, "crunch": sfx_crunch, "cash": sfx_cash, "heartbeat": sfx_heartbeat,
    "gulp": sfx_gulp, "squeak": sfx_squeak, "sad_trombone": sfx_sad_trombone, "tada": sfx_tada,
    "suspense": sfx_suspense, "alert": sfx_alert, "tweet": sfx_tweet, "phone_ring": sfx_phone_ring,
    "knock": sfx_knock, "bubble": sfx_bubble, "explosion": sfx_explosion, "magic": sfx_magic,
    "clap": sfx_clap, "crickets": sfx_crickets, "snore": sfx_snore, "cartoon_run": sfx_cartoon_run,
}

from .sfxpro import UPGRADES as _UPGRADES  # noqa: E402  (layered v2 sounds)

SFX.update(_UPGRADES)

# ================================================================= voices
FORMANTS = {
    "a": ((800, 1.0, 80), (1200, 0.5, 90), (2500, 0.25, 120)),
    "e": ((480, 1.0, 70), (1850, 0.45, 100), (2600, 0.25, 120)),
    "i": ((300, 1.0, 60), (2300, 0.4, 100), (3000, 0.3, 140)),
    "o": ((520, 1.0, 70), (860, 0.55, 80), (2500, 0.2, 120)),
    "u": ((330, 1.0, 60), (780, 0.4, 80), (2300, 0.15, 120)),
    "y": ((420, 1.0, 70), (1300, 0.4, 90), (2400, 0.2, 120)),  # schwa-ish (ơ, ư)
    "m": ((260, 1.0, 50), (1100, 0.08, 100), (2400, 0.04, 120)),
}


def _formant_voice(f0, vowel_track, amp, scale=1.0, rough=0.0, rng=None):
    """Additive formant synthesis. f0/amp: per-sample arrays.
    vowel_track: list of (sample_index, vowel) keyframes."""
    n = len(f0)
    if n == 0:
        return np.zeros(0)
    # formant tracks
    F = np.zeros((3, 3, n))  # formant j, (freq, amp, bw), samples
    keys = sorted(vowel_track)
    idx = np.array([k[0] for k in keys], dtype=float)
    for j in range(3):
        for q in range(3):
            vals = np.array([FORMANTS[v][j][q] * (scale if q != 1 else 1.0) for _, v in keys], dtype=float)
            F[j, q] = np.interp(np.arange(n), idx, vals)
    if rough and rng is not None:
        f0 = f0 * (1 + rng.normal(0, rough, n).cumsum() * 0.0 + rough * np.sin(TAU * 30 * np.arange(n) / SR + rng.uniform(0, 6)))
    ph = _phase(f0)
    out = np.zeros(n)
    kmax = int(min(5500 / max(np.min(f0), 60), 60))
    for k in range(1, kmax + 1):
        fk = k * f0
        a = np.zeros(n)
        for j in range(3):
            a += F[j, 1] / (1 + ((fk - F[j, 0]) / (F[j, 2] * 1.6)) ** 2)
        a *= (fk < 7000) / k ** 0.6
        out += a * np.sin(k * ph)
    return _norm(out, 1.0) * amp


TONE_MARKS = {"́": "sac", "̀": "huyen", "̉": "hoi", "̃": "nga", "̣": "nang"}
VOWEL_MAP = {"a": "a", "ă": "a", "â": "y", "e": "e", "ê": "e", "i": "i", "y": "i", "o": "o", "ô": "o",
             "ơ": "y", "u": "u", "ư": "y"}


def _syllables_from_text(text, rng):
    sylls = []
    for w in str(text).replace("\n", " ").split():
        nf = unicodedata.normalize("NFD", w.lower())
        tone = "ngang"
        for ch in nf:
            if ch in TONE_MARKS:
                tone = TONE_MARKS[ch]
        base = unicodedata.normalize("NFC", "".join(c for c in nf if c not in TONE_MARKS))
        letters = [c for c in base if c.isalpha()]
        if not letters:
            continue
        vowel = next((VOWEL_MAP[c] for c in letters if c in VOWEL_MAP), "a")
        onset = letters[0] if letters[0] not in VOWEL_MAP else ""
        sylls.append((onset, vowel, tone, w[-1] in "!?.,"))
    return sylls


def _random_syllables(dur, rng):
    n = max(1, int(dur / 0.17))
    vows = "aeiouy"
    cons = "bdghklmnstv"
    tones = ["ngang", "ngang", "sac", "huyen", "hoi", "nang"]
    return [(rng.choice(list(cons)) if rng.random() < 0.8 else "", rng.choice(list(vows)), rng.choice(tones), False)
            for _ in range(n)]


def gibberish(text, dur, voice=1.0, rng=None, excited=False):
    rng = rng or np.random.default_rng(0)
    sylls = _syllables_from_text(text, rng) if text else _random_syllables(dur, rng)
    if not sylls:
        sylls = _random_syllables(dur, rng)
    base = 150 * voice
    fscale = voice ** 0.35
    per = min(0.2, max(0.11, dur / max(1, len(sylls)))) if dur else 0.16
    out = []
    for i, (on, v, tone, punct) in enumerate(sylls):
        d = per * (1.5 if punct else 1.0) * rng.uniform(0.9, 1.1)
        n = int(d * SR)
        t = np.linspace(0, 1, n)
        lvl = 1.0 + (0.15 if excited else 0) + rng.uniform(-0.04, 0.04)
        if tone == "sac":
            c = 1.0 + 0.28 * t
        elif tone == "huyen":
            c = 0.92 - 0.12 * t
        elif tone == "hoi":
            c = 0.95 - 0.18 * np.sin(np.pi * t) + 0.12 * t
        elif tone == "nga":
            c = 1.0 + 0.3 * t ** 2 - 0.15 * np.exp(-((t - 0.45) / 0.08) ** 2)
        elif tone == "nang":
            c = 0.88 - 0.18 * t
        else:
            c = np.ones(n) * 1.02
        if punct and str(text).strip().endswith("?") and i == len(sylls) - 1:
            c = c + 0.35 * t ** 2
        f0 = base * lvl * c * (1 + 0.012 * np.sin(TAU * 5.5 * t * d))
        amp = np.minimum(1, t / 0.12) * np.minimum(1, (1 - t) / 0.25)
        if tone == "nang":
            amp *= np.where(t > 0.6, np.maximum(0, 1 - (t - 0.6) / 0.25), 1)
        vt = [(0, "m" if on in ("m", "n") else v), (int(n * 0.25), v), (n - 1, v)]
        y = _formant_voice(f0, vt, amp, fscale)
        # consonant burst
        if on in ("s", "x", "c", "t", "k", "p", "h", "g", "d", "đ", "b", "v", "l", "r", "q"):
            m = int(0.035 * SR)
            lo, hi = {"s": (4000, 9000), "x": (4000, 9000), "h": (800, 3000), "v": (200, 2500)}.get(on, (1500, 6000))
            burst = _band(rng.uniform(-1, 1, m), lo, hi) * np.linspace(1, 0, m) * (0.35 if on in "sx" else 0.25)
            y[:m] += burst[: len(y)]
        out.append(y)
        out.append(np.zeros(int(0.018 * SR)))
    return _norm(_cat(*out), 0.85)


def _vox(dur, f0c, vowels, voice, rng, amp_env=None, rough=0.0, breath=0.0):
    n = int(dur * SR)
    t = np.linspace(0, 1, n)
    f0 = 150 * voice * f0c(t)
    amp = amp_env(t) if amp_env else np.minimum(1, t / 0.08) * np.minimum(1, (1 - t) / 0.2)
    vt = [(int(fr * (n - 1)), v) for fr, v in vowels]
    y = _formant_voice(f0, vt, amp, voice ** 0.35, rough, rng)
    if breath:
        y += _band(rng.uniform(-1, 1, n), 800, 5000) * amp * breath
    return y


def vocal(name, voice=1.0, rng=None):
    rng = rng or np.random.default_rng(1)
    v = voice
    if name == "scream":
        return _norm(_vox(0.9, lambda t: 2.0 + 0.6 * t + 0.08 * np.sin(TAU * 7 * t), [(0, "a"), (1, "a")], v, rng,
                          rough=0.03, breath=0.15), 1.0)
    if name == "gasp":
        n = int(0.4 * SR)
        t = np.linspace(0, 1, n)
        return _norm(_band(rng.uniform(-1, 1, n), 600, 4000) * np.sin(np.pi * t) ** 0.7
                     + _vox(0.4, lambda t: 1.6 + 0.5 * t, [(0, "a"), (1, "a")], v, rng) * 0.4, 0.7)
    if name in ("laugh", "giggle"):
        parts = []
        k = 5 if name == "laugh" else 6
        for i in range(k):
            d = 0.13 if name == "laugh" else 0.09
            hi = (1.5 if name == "laugh" else 2.1) - i * 0.06
            y = _vox(d, lambda t, hi=hi: hi - 0.15 * t, [(0, "a" if name == "laugh" else "i"), (1, "a" if name == "laugh" else "i")],
                     v, rng, breath=0.25)
            n = len(y)
            y[: int(0.02 * SR)] += _band(rng.uniform(-1, 1, int(0.02 * SR)), 800, 3000)[: n] * 0.4
            parts += [y, np.zeros(int(0.04 * SR))]
        return _norm(_cat(*parts), 0.85)
    if name == "cry":
        return _norm(_vox(1.3, lambda t: 1.4 + 0.25 * np.sin(TAU * 3 * t) - 0.2 * t, [(0, "u"), (0.15, "a"), (1, "a")], v, rng,
                          rough=0.02, breath=0.1), 0.85)
    if name == "eww":
        return _norm(_vox(0.75, lambda t: 1.35 - 0.35 * t, [(0, "i"), (0.4, "e"), (1, "u")], v, rng, breath=0.05), 0.85)
    if name == "huh":
        return _norm(_vox(0.35, lambda t: 1.0 + 0.6 * t ** 2, [(0, "y"), (1, "y")], v, rng, breath=0.1), 0.8)
    if name == "hmm":
        return _norm(_vox(0.7, lambda t: 0.95 + 0.08 * np.sin(TAU * 1.5 * t), [(0, "m"), (1, "m")], v, rng), 0.6)
    if name == "yay":
        return _norm(_vox(0.6, lambda t: 1.3 + 0.6 * t, [(0, "i"), (0.25, "a"), (1, "e")], v, rng, breath=0.05), 0.9)
    if name == "ugh":
        return _norm(_vox(0.35, lambda t: 0.85 - 0.15 * t, [(0, "y"), (1, "y")], v, rng, rough=0.05, breath=0.2), 0.8)
    if name == "ow":
        return _norm(_vox(0.45, lambda t: 2.0 - 0.8 * t, [(0, "a"), (0.6, "o"), (1, "u")], v, rng, breath=0.1), 0.9)
    if name == "oh_no":
        a = _vox(0.25, lambda t: 1.4 + 0 * t, [(0, "o"), (1, "o")], v, rng)
        b = _vox(0.45, lambda t: 1.15 - 0.15 * t, [(0, "o"), (1, "u")], v, rng)
        return _norm(_cat(a, np.zeros(int(0.05 * SR)), b), 0.85)
    if name == "wow":
        return _norm(_vox(0.6, lambda t: 1.1 + 0.5 * np.sin(np.pi * t), [(0, "u"), (0.3, "a"), (1, "u")], v, rng), 0.85)
    if name == "angry":
        return _norm(_vox(0.6, lambda t: 0.8 + 0 * t, [(0, "y"), (1, "y")], v, rng, rough=0.12, breath=0.3), 0.85)
    if name == "yell":
        return _norm(_vox(0.4, lambda t: 1.8 - 0.3 * t, [(0, "e"), (1, "e")], v, rng, breath=0.15), 1.0)
    if name == "burp":
        return _norm(_vox(0.5, lambda t: 0.45 + 0 * t, [(0, "o"), (1, "a")], v, rng, rough=0.2, breath=0.1), 0.8)
    if name == "sneeze":
        a = _vox(0.18, lambda t: 1.6 + 0.2 * t, [(0, "a"), (1, "a")], v, rng)
        b = _vox(0.22, lambda t: 1.9 + 0.2 * t, [(0, "a"), (1, "a")], v, rng)
        n = int(0.3 * SR)
        c = _band(rng.uniform(-1, 1, n), 2500, 9000) * np.exp(-np.arange(n) / SR * 12)
        return _norm(_cat(a, np.zeros(int(0.1 * SR)), b, np.zeros(int(0.05 * SR)), c), 0.9)
    if name == "whimper":
        return _norm(_vox(0.8, lambda t: 1.8 + 0.2 * np.sin(TAU * 4 * t), [(0, "i"), (1, "u")], v, rng, breath=0.2), 0.6)
    if name.startswith("crowd_"):
        base = name[6:]
        if base == "cheer":
            out = np.zeros(int(1.5 * SR))
            for i in range(6):
                y = vocal("yay", rng.uniform(0.8, 1.8), np.random.default_rng(i + 7))
                j = int(rng.uniform(0, 0.25) * SR)
                out[j:j + len(y)] += y[: len(out) - j] * 0.5
            c = sfx_clap(rng)
            out[: len(c)] += c[: len(out)] * 0.7
            return _norm(out, 0.9)
        out = np.zeros(int(1.6 * SR))
        for i in range(5):
            y = vocal(base, rng.uniform(0.75, 1.9), np.random.default_rng(i + 11))
            j = int(rng.uniform(0, 0.2) * SR)
            out[j:j + len(y)] += y[: len(out) - j] * 0.55
        return _norm(out, 0.9)
    raise ValueError(f"unknown vocal {name}")


VOCALS = {"scream", "gasp", "laugh", "giggle", "cry", "eww", "huh", "hmm", "yay", "ugh", "ow", "oh_no", "wow",
          "angry", "yell", "burp", "sneeze", "whimper", "crowd_laugh", "crowd_eww", "crowd_gasp", "crowd_cheer",
          "crowd_scream"}
SFX_NAMES = set(SFX) | VOCALS

# ================================================================== music
NOTE = lambda midi: 440.0 * 2 ** ((midi - 69) / 12)

MOODS = {
    "bouncy": dict(bpm=124, scale="major", prog=[0, 5, 3, 4], inst="pluck", drums="light", bass="bounce"),
    "happy": dict(bpm=112, scale="major", prog=[0, 3, 4, 0], inst="uke", drums="light", bass="bounce"),
    "silly": dict(bpm=138, scale="major", prog=[0, 4, 0, 4], inst="square", drums="oompah", bass="oompah"),
    "sneaky": dict(bpm=100, scale="minor", prog=[0, 0, 5, 4], inst="pizz", drums="none", bass="walk"),
    "dramatic": dict(bpm=70, scale="minor", prog=[0, 5, 3, 4], inst="strings", drums="timpani", bass="drone"),
    "suspense": dict(bpm=60, scale="minor", prog=[0, 0, 1, 0], inst="tremolo", drums="heart", bass="drone"),
    "sad": dict(bpm=68, scale="minor", prog=[0, 5, 3, 4], inst="piano", drums="none", bass="soft"),
    "chase": dict(bpm=164, scale="minor", prog=[0, 5, 6, 4], inst="pluck", drums="drive", bass="eighths"),
    "epic": dict(bpm=90, scale="minor", prog=[0, 5, 2, 6], inst="brass", drums="timpani", bass="drone"),
    "lofi": dict(bpm=82, scale="major", prog=[1, 4, 0, 5], inst="piano", drums="lofi", bass="soft"),
    "none": None,
}
SCALES = {"major": [0, 2, 4, 5, 7, 9, 11], "minor": [0, 2, 3, 5, 7, 8, 10]}


def _chord(root_deg, scale, key):
    s = SCALES[scale]
    return [key + s[(root_deg + i) % 7] + 12 * ((root_deg + i) // 7) for i in (0, 2, 4)]


def _inst(name, f, dur, rng):
    t = _t(dur)
    if name in ("pluck", "pizz"):
        return _pluck(f, dur, bright=1.0 if name == "pluck" else 0.6, decay=6 if name == "pluck" else 14)
    if name == "uke":
        return _pluck(f, dur, bright=1.2, decay=5) * 0.9
    if name == "square":
        ph = _phase(f * (1 + 0.006 * np.sin(TAU * 5 * t)))
        y = sum(np.sin(k * ph) / k for k in range(1, 12, 2))
        return y * 0.5 * _env(len(t), 0.01, 0.05)
    if name == "piano":
        y = sum(np.sin(TAU * f * k * (1 + 0.0004 * k * k) * t) / k ** 1.3 * np.exp(-t * (2 + k)) for k in range(1, 7))
        return y * _env(len(t), 0.003, 0.08)
    if name in ("strings", "tremolo"):
        ph = _phase(f * (1 + 0.004 * np.sin(TAU * 5 * t)))
        y = sum(np.sin(k * ph) / k for k in range(1, 10))
        if name == "tremolo":
            y *= 0.6 + 0.4 * np.sin(TAU * 11 * t)
        return _band(y, 60, 3000) * _env(len(t), 0.12, 0.2) * 0.5
    if name == "brass":
        return _brass(f, dur) * 0.5
    return _pluck(f, dur)


def music_segment(mood, dur, seed=0):
    m = MOODS.get(mood)
    n = int(dur * SR)
    if not m or n <= 0:
        return np.zeros(n)
    rng = np.random.default_rng(seed)
    out = np.zeros(n + SR * 2)
    beat = 60.0 / m["bpm"]
    key = 60 + int(rng.integers(-3, 4))
    scale = m["scale"]
    prog = m["prog"]
    nbeats = int(dur / beat) + 2
    mel_deg = 4
    for b in range(nbeats):
        t0 = b * beat
        bar, bi = divmod(b, 4)
        root = prog[bar % len(prog)]
        ch = _chord(root, scale, key)
        # bass
        bt = m["bass"]
        if bt in ("bounce", "oompah") and bi in (0, 2):
            f = NOTE(ch[0] - 24 + (7 if bi == 2 and bt == "bounce" else 0))
            _addm(out, _pluck(f, beat * 0.9, 0.4, 5) * 0.9, t0)
        elif bt == "walk":
            f = NOTE(ch[[0, 1, 2, 1][bi]] - 24)
            _addm(out, _pluck(f, beat * 0.6, 0.3, 9) * 0.9, t0)
        elif bt == "eighths":
            for e in range(2):
                _addm(out, _pluck(NOTE(ch[0] - 24), beat * 0.45, 0.5, 9) * 0.8, t0 + e * beat / 2)
        elif bt == "drone" and bi == 0:
            _addm(out, _inst("strings", NOTE(ch[0] - 24), beat * 4, rng) * 1.2, t0)
        elif bt == "soft" and bi == 0:
            _addm(out, _inst("piano", NOTE(ch[0] - 24), beat * 4, rng) * 0.8, t0)
        # chords
        inst = m["inst"]
        if inst in ("strings", "tremolo", "brass"):
            if bi == 0:
                for nn in ch:
                    _addm(out, _inst(inst, NOTE(nn - 12), beat * 4, rng) * 0.35, t0)
        elif inst == "piano":
            if bi in (0, 2):
                for nn in ch:
                    _addm(out, _inst("piano", NOTE(nn), beat * 2, rng) * 0.25, t0)
        elif m["bass"] == "oompah":
            if bi in (1, 3):
                for nn in ch:
                    _addm(out, _pluck(NOTE(nn), beat * 0.4, 0.8, 10) * 0.22, t0)
        else:
            for e in (0.5,):
                for nn in ch:
                    _addm(out, _inst("pluck" if inst != "uke" else "uke", NOTE(nn), beat * 0.45, rng) * 0.2, t0 + e * beat)
        # melody (simple motif-based random walk on chord/scale tones)
        if inst in ("pluck", "uke", "square", "pizz", "piano", "brass"):
            pattern = [1, 0, 1, 1] if inst != "piano" else [1, 0, 0, 0]
            if mood == "sneaky":
                pattern = [1, 1, 0, 1]
            for e, on in enumerate(pattern[:2] if inst == "piano" else [1, 0]):
                if not on or rng.random() < 0.18:
                    continue
                step = int(rng.choice([-2, -1, -1, 1, 1, 2, 0]))
                mel_deg = int(np.clip(mel_deg + step, 0, 11))
                s = SCALES[scale]
                midi = key + 12 + s[mel_deg % 7] + 12 * (mel_deg // 7)
                d = beat * (0.45 if mood in ("sneaky", "chase") else 0.9)
                _addm(out, _inst(inst if inst != "brass" else "square", NOTE(midi), d, rng) * 0.32, t0 + e * beat / 2)
        # drums
        dr = m["drums"]
        if dr in ("light", "drive", "lofi"):
            if bi in (0, 2):
                _addm(out, _kick(rng) * (0.7 if dr != "lofi" else 0.5), t0)
            if bi in (1, 3):
                _addm(out, _snare(rng) * (0.35 if dr == "light" else 0.5), t0)
            for e in range(2 if dr != "drive" else 4):
                _addm(out, _hat(rng) * 0.35, t0 + e * beat / (2 if dr != "drive" else 4))
        elif dr == "oompah":
            if bi in (0, 2):
                _addm(out, _kick(rng) * 0.6, t0)
            if bi in (1, 3):
                _addm(out, _hat(rng, 0.08) * 0.6, t0)
        elif dr == "timpani" and bi == 0:
            _addm(out, _tom(NOTE(key - 24), rng, 0.8) * 0.8, t0)
        elif dr == "heart" and bi in (0, 2):
            _addm(out, sfx_heartbeat(rng) * 0.6, t0)
    out = out[:n]
    out *= _env(n, 0.02, 0.06)
    return out


def _addm(buf, x, t0):
    i = int(t0 * SR)
    if i >= len(buf):
        return
    n = min(len(x), len(buf) - i)
    buf[i:i + n] += x[:n]


# =================================================================== mixing
def load_audio_file(path):
    """Decode any audio file to mono float via ffmpeg."""
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True, check=True)
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


from .autosfx import FX_SFX as AUTO_FX_SFX  # noqa: E402  (kept for backwards compatibility)


def _load_mono_wav(path):
    import wave
    with wave.open(path, "rb") as w:
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32767
        if w.getnchannels() == 2:
            x = x.reshape(-1, 2).mean(axis=1)
    return x


def build_mix(story, starts, total, base_dir=".", seed=0):
    """Music + auto/explicit SFX + character voices -> stereo float array."""
    from .autosfx import auto_events
    from .character import Character
    from .sfxpro import room
    n = int((total + 0.05) * SR)
    music = np.zeros((2, n))
    fxbus = np.zeros((2, n))
    vox = np.zeros((2, n))
    rng = np.random.default_rng(seed)
    cast = {cid: Character(cid, spec) for cid, spec in story["cast"].items()}
    has_real_voice = False
    # ---- music
    segs = story.get("music") or []
    segs = sorted(segs, key=lambda s: s.get("from", 0))
    for i, sg in enumerate(segs):
        a = sg.get("from", 0.0)
        b = sg.get("to", segs[i + 1]["from"] if i + 1 < len(segs) else total)
        mood = sg.get("mood", "bouncy")
        if mood == "none" or b <= a:
            continue
        y = music_segment(mood, b - a, seed=seed + i * 7 + len(story.get("title", "")))
        _place(music, y * sg.get("vol", 1.0), a, gain=1.0)
    # ---- explicit sfx + vocals + voices
    for si, sh in enumerate(story["shots"]):
        T0 = starts[si]
        for s in sh.get("sfx") or []:
            name = s["name"]
            r = np.random.default_rng(seed + si * 101 + int(s.get("t", 0) * 1000))
            if name in VOCALS:
                y = vocal(name, s.get("voice", 1.0), r)
                _place(vox, y, T0 + s.get("t", 0), s.get("vol", 0.8), s.get("pan", 0.0))
            else:
                y = SFX[name](r)
                _place(fxbus, y, T0 + s.get("t", 0), s.get("vol", 0.8), s.get("pan", 0.0))
        for cid, beats in (sh.get("chars") or {}).items():
            ch = cast[cid]
            voice = ch.s.get("voice", 1.0)
            xpos = 500.0
            for b in sorted(beats, key=lambda b: b.get("t", 0)):
                xpos = b.get("x", xpos)
                pan = max(-0.45, min(0.45, (xpos - 500) / 900))
                tt = T0 + b.get("t", 0)
                r = np.random.default_rng(seed + si * 31 + int(b.get("t", 0) * 997) + len(cid))
                if b.get("vocal"):
                    vv = b.get("vocal_vol", 0.85)
                    if b.get("_voice_src") in ("file", "edge"):
                        vv *= 0.6  # don't fight a real line said at the same time
                    _place(vox, vocal(b["vocal"], voice, r), tt, vv, pan)
                if b.get("_voice"):
                    y = _load_mono_wav(b["_voice"])
                    gain = b.get("voice_vol", 1.0) * (1.0 if b.get("_voice_src") != "gibberish" else 0.75)
                    _place(vox, y, tt, gain, pan * 0.5)
                    has_real_voice |= b.get("_voice_src") in ("file", "edge")
                elif b.get("voice_file"):
                    pth = b["voice_file"] if os.path.isabs(b["voice_file"]) else os.path.join(base_dir, b["voice_file"])
                    _place(vox, load_audio_file(pth), tt, b.get("voice_vol", 1.0), pan * 0.5)
                    has_real_voice = True
                elif ("say" in b or isinstance(b.get("talk"), (int, float))) and not b.get("mute"):
                    text = b.get("say", "")
                    d = b.get("talk") if isinstance(b.get("talk"), (int, float)) else b.get("say_dur", max(0.5, len(text) * 0.06))
                    y = gibberish(text, d, voice, r, excited=b.get("expr") in ("rage", "scream", "panic", "angry", "laugh"))
                    _place(vox, y, tt, 0.7, pan)
    # ---- automatic sfx derived from the action
    for e in auto_events(story, starts):
        fn = SFX.get(e["name"])
        if fn is None:
            continue
        r = np.random.default_rng(seed + int(e["t"] * 1000) + len(e["name"]))
        kw = {k: e[k] for k in ("f", "dur") if k in e}
        try:
            y = fn(r, **kw)
        except TypeError:
            y = fn(r)
        _place(fxbus, y, e["t"], e["vol"] * story.get("auto_sfx_vol", 1.0), e.get("pan", 0.0))
    # ---- space: a little room on fx and voices so they sit in one world
    fxbus = room(fxbus, wet=story.get("sfx_reverb", 0.14), decay=0.35, seed=3)
    vox = room(vox, wet=story.get("voice_reverb", 0.06), decay=0.25, seed=5, lp=5000)
    # ---- ducking: music dips under voices (deeper for real dialogue)
    env = np.abs(vox).max(axis=0)
    k = int(0.12 * SR)
    if k > 1 and env.size:
        env = np.convolve(env, np.ones(k) / k, mode="same")
    depth = 0.72 if has_real_voice else 0.5
    duck = 1 - depth * np.clip(env / 0.04, 0, 1)
    fenv = np.abs(fxbus).max(axis=0)
    if k > 1 and fenv.size:
        fenv = np.convolve(fenv, np.ones(k // 2) / (k // 2), mode="same")
    duck *= 1 - 0.25 * np.clip(fenv / 0.3, 0, 1)
    mvol = story.get("music_vol", 0.26 if has_real_voice else 0.32)
    mix = music * mvol * duck + fxbus * story.get("sfx_vol", 0.85) + vox * story.get("voice_vol", 1.0)
    # soft limiter
    mix = np.tanh(mix * 1.15) / np.tanh(1.15)
    return mix


def write_wav(path, stereo):
    data = np.clip(stereo.T, -1, 1)
    pcm = (data * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())
