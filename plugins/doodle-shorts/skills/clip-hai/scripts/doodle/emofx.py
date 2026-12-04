"""Automatic cartoon symbols driven by each character's state (style "vivid").

Emotions (looping while the expression lasts): anger veins + steam, sweat drops,
floating hearts, gloom lines, twinkles, shock spikes, laugh marks, dizzy stars.
Actions: speed streaks + dust behind runners, dust puffs on landings / falls.
Turn off with story ``"auto_fx": false`` or beat ``"auto_fx": false``.
"""
from __future__ import annotations

import math

from .draw import INK, shash

RUN = {"run", "panic_run"}
LAND = {"sit_ground", "lie", "lie_front", "fall_fwd", "faint", "slip", "stomp", "jump"}


def _heart(pen, x, y, r, col, a=1.0):
    pen.alpha = a
    pen.circle((x - r * 0.5, y), r * 0.55, fill=col, outline=None)
    pen.circle((x + r * 0.5, y), r * 0.55, fill=col, outline=None)
    pen.poly([(x - r * 1.02, y + r * 0.15), (x + r * 1.02, y + r * 0.15), (x, y + r * 1.15)], fill=col, outline=None)
    pen.alpha = 1.0


def _vein(pen, x, y, r):
    for a in (45, 135, 225, 315):
        ra = math.radians(a)
        p0 = (x + math.cos(ra) * r * 0.25, y + math.sin(ra) * r * 0.25)
        p1 = (x + math.cos(ra) * r, y + math.sin(ra) * r)
        pm = (x + math.cos(ra + 0.5) * r * 0.65, y + math.sin(ra + 0.5) * r * 0.65)
        pen.stroke([p0, pm, p1], "#e63946", r * 0.28)


def _drop(pen, x, y, r, col="#74c0fc"):
    pen.poly([(x, y - r * 1.6), (x + r * 0.85, y + r * 0.1), (x, y + r), (x - r * 0.85, y + r * 0.1)], fill=col,
             outline=INK, width=2.5)
    pen.circle((x, y + r * 0.1), r * 0.82, fill=col, outline=None)
    pen.circle((x - r * 0.3, y - r * 0.1), r * 0.22, fill="#ffffff", outline=None)


def _twinkle(pen, x, y, r, col="#ffd43b"):
    pts = []
    for i in range(8):
        a = math.radians(i * 45)
        rr = r if i % 2 == 0 else r * 0.3
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    pen.poly(pts, fill=col, outline=None)


def _puff(pen, x, y, r, a):
    pen.alpha = max(0.0, min(1.0, a))
    pen.circle((x, y), r, fill="#f1e6cf", outline="#b8a88a", width=2.5)
    pen.alpha = 1.0


def draw_char_fx(pen, ch, st, wp, gt):
    if st.get("no_auto_fx"):
        return
    expr = st.get("expr", "neutral")
    et = gt - st.get("expr_gt0", gt)  # seconds since the expression started
    hx, hy = wp["head"]
    tx, ty = wp["head_top"]
    hr = max(30.0, abs(hy - ty))
    face = st.get("face", 1) or 1
    side = -face  # behind the face direction
    seed = (shash(ch.id) % 97) * 0.37
    # ---------------------------------------------------------------- emotions
    if expr in ("angry", "rage"):
        k = 0.85 + 0.25 * abs(math.sin(gt * 9 + seed))
        _vein(pen, tx + side * hr * 0.55, ty + hr * 0.35, hr * 0.26 * k)
        if expr == "rage":
            for i in range(3):
                p = ((gt * 1.6 + i / 3) % 1.0)
                for sd in (-1, 1):
                    _puff(pen, hx + sd * hr * (1.0 + p * 0.6), ty + hr * 0.3 - p * hr * 1.2, hr * (0.14 + p * 0.2), 0.9 * (1 - p))
    elif expr in ("worried", "scared", "panic", "embarrassed", "pain"):
        p = (et * 0.9 + seed) % 1.0
        _drop(pen, hx + side * hr * 0.95, hy - hr * 0.55 + p * hr * 0.6, hr * 0.13)
        if expr in ("scared", "panic"):
            for i in range(3):  # trembling lines
                a = math.radians(200 + i * 25 if side < 0 else -20 - i * 25)
                r0, r1 = hr * 1.25, hr * 1.5
                j = 3 * math.sin(gt * 40 + i)
                pen.stroke([(hx + math.cos(a) * r0 + j, hy + math.sin(a) * r0), (hx + math.cos(a) * r1 + j, hy + math.sin(a) * r1)],
                           INK, 4)
    elif expr in ("love", "starstruck"):
        for i in range(3):
            p = ((gt * 0.7 + i / 3 + seed) % 1.0)
            x = tx + (i - 1) * hr * 0.6 + hr * 0.15 * math.sin(gt * 3 + i)
            _heart(pen, x, ty - p * hr * 1.4, hr * (0.12 + 0.06 * p), "#ff4d6d", a=1 - p)
    elif expr in ("sad", "cry"):
        for i in range(5):  # gloom lines over the head
            x = tx - hr * 0.6 + i * hr * 0.3
            pen.alpha = 0.55
            pen.stroke([(x, ty - hr * 0.9), (x, ty - hr * 0.35 + 6 * math.sin(gt * 2 + i))], "#5f6caf", 4)
            pen.alpha = 1.0
    elif expr in ("happy", "proud", "smug", "cheeky", "grin", "wink"):
        for i in range(2):
            p = ((gt * 0.8 + i * 0.5 + seed) % 1.0)
            if p < 0.6:
                s = math.sin(p / 0.6 * math.pi)
                _twinkle(pen, tx + (1 if i else -1) * hr * 1.05, ty + hr * (0.1 + 0.25 * i), hr * 0.16 * s)
    elif expr == "laugh":
        for i in range(3):
            a = math.radians(-30 - i * 30) if face > 0 else math.radians(-150 + i * 30)
            j = 4 * math.sin(gt * 20 + i)
            r0, r1 = hr * 1.15, hr * 1.42
            pen.stroke([(hx + math.cos(a) * r0, hy + math.sin(a) * r0 + j), (hx + math.cos(a) * r1, hy + math.sin(a) * r1 + j)],
                       INK, 5)
    elif expr == "dizzy":
        for i in range(3):
            a = gt * 4 + i * 2.094
            _twinkle(pen, tx + math.cos(a) * hr * 0.8, ty + hr * 0.1 + math.sin(a) * hr * 0.22, hr * 0.15, "#ffd43b")
    if expr in ("shock", "surprised", "scream") and et < 0.45:
        k = et / 0.45
        for i in range(10):
            a = math.radians(i * 36 + 18)
            r0, r1 = hr * (1.15 + 0.2 * k), hr * (1.45 + 0.35 * k)
            pen.alpha = 1 - k
            pen.stroke([(hx + math.cos(a) * r0, hy + math.sin(a) * r0), (hx + math.cos(a) * r1, hy + math.sin(a) * r1)],
                       INK, 5)
            pen.alpha = 1.0
    # ---------------------------------------------------------------- actions
    pose = st.get("pose_name", "")
    fx_, fy = st["x"], min(st["y"], 1000.0)
    pt = gt - st.get("pose_gt0", gt)
    if pose in RUN:
        sc = st.get("scale", 1.0)
        for i in range(3):
            y = hy + hr * (1.0 + i * 0.9)
            L = hr * (1.1 + 0.4 * math.sin(gt * 13 + i))
            x0 = fx_ + side * hr * (0.9 + i * 0.15)
            pen.alpha = 0.7
            pen.stroke([(x0, y), (x0 + side * L, y)], INK, 4 * sc)
            pen.alpha = 1.0
        for i in range(3):
            p = ((gt * 3 + i / 3) % 1.0)
            _puff(pen, fx_ + side * (30 + p * 90), fy - 10 - p * 20, 10 + p * 16, 0.8 * (1 - p))
    elif pose in LAND and pt < 0.5:
        k = pt / 0.5
        for sd in (-1, 1):
            for j in range(2):
                _puff(pen, fx_ + sd * (40 + k * 80 + j * 25), fy - 12 - j * 10 - k * 10, 14 + k * 18 - j * 4, 0.9 * (1 - k))
