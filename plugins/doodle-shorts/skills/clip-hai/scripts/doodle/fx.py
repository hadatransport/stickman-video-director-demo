"""Cartoon effects. World-space effects are drawn with the camera pen at a
world point; screen-space effects (flash, speed_lines, vignette) get the
final image size. ``k`` is normalised progress 0..1 over the effect duration."""
from __future__ import annotations

import math
import random

from .draw import INK, M, bez2, clamp, ease_out, ease_out_back, ellipse_pts, lerp, through, with_alpha
from .fonts import font

DEFAULT_DUR = {
    "impact": 0.45, "text_pop": 0.8, "dust": 0.6, "stink": 1.6, "sweat_fly": 0.6, "hearts": 1.4,
    "question": 1.0, "exclaim": 0.8, "stars": 1.6, "splash": 0.6, "zzz": 2.0, "anger": 1.0,
    "sparkle": 0.9, "poof": 0.7, "lightbulb": 1.0, "shock_lines": 0.5, "rain_cloud": 2.0,
    "fart_cloud": 1.2, "confetti": 1.4, "tear_fountain": 1.5, "motion_lines": 0.4,
    "flash": 0.25, "speed_lines": 1.0, "skull": 1.0, "music_notes": 1.6, "dollar": 1.2,
    "fire": 1.5, "smoke": 1.2, "ghost": 1.6,
}

SCREEN_FX = {"flash", "speed_lines"}


def _star_burst(pen, x, y, r, spikes, fill, rnd=0.0, rot=0.0):
    pts = []
    for i in range(spikes * 2):
        a = math.radians(rot) + math.pi * i / spikes
        rr = r if i % 2 == 0 else r * (0.55 + rnd)
        pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
    pen.poly(pts, fill=fill, width=6)


def _heart(pen, x, y, r, color):
    pts = []
    for i in range(36):
        a = 2 * math.pi * i / 36
        hx = 16 * math.sin(a) ** 3
        hy = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
        pts.append((x + hx * r / 16, y + hy * r / 16))
    pen.poly(pts, fill=color, width=4)


def _cloud_puff(pen, x, y, r, color, alpha):
    c = with_alpha(color, alpha)
    for dx, dy, k in ((-0.6, 0.1, 0.6), (0.0, -0.25, 0.75), (0.6, 0.1, 0.6), (0, 0.25, 0.7)):
        pen.circle((x + dx * r, y + dy * r), r * k, fill=c, outline=with_alpha(INK, alpha), width=4)


def text_with_outline(pen, xy, s, px, fill="#ffffff", outline=INK, kind="display", stroke=None, rot=0.0):
    f = font(kind, px)
    sp = pen.m.apply(xy)
    pen.d.text(sp, s, font=f, fill=pen.col(fill), anchor="mm",
               stroke_width=int(stroke if stroke is not None else max(3, px * 0.09)), stroke_fill=pen.col(outline))


def draw_world_fx(pen, fx, k, t, rng_seed=0):
    """Draw a world-space effect. ``fx`` dict has x,y,scale,(text,color,dir)."""
    kind = fx["type"]
    x, y = fx["x"], fx["y"]
    s = fx.get("scale", 1.0)
    rng = random.Random(rng_seed)
    a_out = 1.0 - clamp((k - 0.7) / 0.3)  # fade in last 30%
    pen.alpha = a_out
    if kind == "impact":
        r = 70 * s * ease_out_back(clamp(k * 3))
        _star_burst(pen, x, y, r * 1.25, 9, "#ffffff", 0.0, rot=t * 40)
        _star_burst(pen, x, y, r * 0.85, 9, fx.get("color", "#ffd84a"), 0.0, rot=20 + t * 40)
        if fx.get("text"):
            text_with_outline(pen, (x, y), fx["text"], int(46 * s * pen.m.scale * ease_out_back(clamp(k * 3))) or 1,
                              fill=fx.get("text_color", "#e8463a"), outline="#ffffff")
    elif kind == "text_pop":
        sc = ease_out_back(clamp(k * 4))
        wob = math.sin(t * 30) * 3 * (1 - k)
        text_with_outline(pen, (x, y + wob), fx.get("text", "BỐP!"), int(70 * s * pen.m.scale * sc) or 1,
                          fill=fx.get("color", "#ffd84a"), outline=INK)
    elif kind == "dust":
        for i in range(6):
            a = math.radians(180 + i * 36 + rng.uniform(-10, 10))
            d = 30 + 70 * ease_out(k) * s
            _cloud_puff(pen, x + math.cos(a) * d, y + math.sin(a) * d * 0.35 - 10, (14 + 16 * k) * s, "#e8e1c5", 1 - k)
    elif kind == "poof" or kind == "smoke":
        _cloud_puff(pen, x, y - 40 * k * s, (40 + 50 * ease_out(k)) * s, "#f2efe4" if kind == "poof" else "#b9b5aa", 1 - k * 0.8)
    elif kind == "fart_cloud":
        for i in range(3):
            _cloud_puff(pen, x - i * 30 * s * k, y - i * 18 * s, (22 + 30 * ease_out(k)) * s, "#b7cf7a", 0.9 - k * 0.7)
    elif kind == "stink":
        for i in range(3):
            ph = (k * 2 + i * 0.33) % 1.0
            xx = x + (i - 1) * 32 * s
            pts = [(xx + math.sin(j * 0.6 + t * 8 + i) * 8 * s, y - j * 9 * s - ph * 60 * s) for j in range(10)]
            pen.alpha = a_out * (1 - ph)
            pen.stroke(pts, "#7fae4a", 7)
    elif kind == "sweat_fly":
        for i in range(4):
            a = math.radians(-150 + i * 40)
            d = 30 + 80 * ease_out(k) * s
            px, py = x + math.cos(a) * d, y + math.sin(a) * d
            pen.ellipse(px, py, 8 * s, 12 * s, math.degrees(a) + 90, fill="#a8d8f5", width=3)
    elif kind == "hearts":
        for i in range(4):
            ph = (k + i * 0.25) % 1.0
            _heart(pen, x + (i - 1.5) * 40 * s + math.sin(t * 5 + i) * 10, y - ph * 160 * s, (16 + 6 * (i % 2)) * s, "#e85a5a")
    elif kind in ("question", "exclaim"):
        sc = ease_out_back(clamp(k * 4))
        txt = "?" if kind == "question" else "!"
        if fx.get("count", 1) > 1:
            txt = txt * fx["count"]
        text_with_outline(pen, (x, y - 20 * sc), txt, int(90 * s * pen.m.scale * sc) or 1,
                          fill=fx.get("color", "#e8463a" if kind == "exclaim" else "#3b3b3b"), outline="#ffffff", kind="bold")
    elif kind == "stars":
        for i in range(5):
            a = t * 6 + i * 2 * math.pi / 5
            _star_burst(pen, x + math.cos(a) * 70 * s, y + math.sin(a) * 20 * s, 14 * s, 5, "#f5d142")
    elif kind == "splash":
        col = fx.get("color", "#9fd0ec")
        for i in range(9):
            a = math.radians(-170 + i * 20 + rng.uniform(-6, 6))
            sp = 120 + rng.uniform(0, 80)
            px = x + math.cos(a) * sp * k * s
            py = y + math.sin(a) * sp * k * s + 300 * k * k * s
            pen.ellipse(px, py, 10 * s, 14 * s, rng.uniform(0, 180), fill=col, width=3)
    elif kind == "zzz":
        for i in range(3):
            ph = (k * 1.5 + i * 0.33) % 1.0
            text_with_outline(pen, (x + ph * 60 * s + i * 10, y - ph * 120 * s), "Z", int((30 + i * 10) * s * pen.m.scale),
                              fill="#ffffff", outline=INK, kind="bold")
    elif kind == "anger":
        sc = 1 + 0.15 * math.sin(t * 25)
        r = 22 * s * sc
        for a in (45, 135, 225, 315):
            p0 = (x + math.cos(math.radians(a)) * r * 0.4, y + math.sin(math.radians(a)) * r * 0.4)
            p1 = (x + math.cos(math.radians(a - 25)) * r, y + math.sin(math.radians(a - 25)) * r)
            p2 = (x + math.cos(math.radians(a + 25)) * r, y + math.sin(math.radians(a + 25)) * r)
            pen.stroke(through(p1, p0, p2, 8), "#d63a3a", 8)
    elif kind == "sparkle":
        for i in range(5):
            ph = clamp(k * 1.6 - i * 0.12)
            sz = math.sin(ph * math.pi) * 22 * s
            if sz > 1:
                xx = x + math.cos(i * 1.3) * 70 * s
                yy = y + math.sin(i * 1.9) * 60 * s
                pen.poly([(xx, yy - sz), (xx + sz * 0.25, yy - sz * 0.25), (xx + sz, yy), (xx + sz * 0.25, yy + sz * 0.25),
                          (xx, yy + sz), (xx - sz * 0.25, yy + sz * 0.25), (xx - sz, yy), (xx - sz * 0.25, yy - sz * 0.25)],
                         fill="#fff6b0", width=3)
    elif kind == "lightbulb":
        sc = ease_out_back(clamp(k * 4))
        pen.circle((x, y - 30 * sc), 30 * s * sc, fill="#fff3a0", width=5)
        pen.poly([(x - 12 * s * sc, y - 4), (x + 12 * s * sc, y - 4), (x + 10 * s * sc, y + 12 * sc), (x - 10 * s * sc, y + 12 * sc)], fill="#b5b5b5", width=4)
        for a in range(-150, -20, 32):
            r0, r1 = 42 * s * sc, 58 * s * sc
            pen.stroke([(x + math.cos(math.radians(a)) * r0, y - 30 * sc + math.sin(math.radians(a)) * r0),
                        (x + math.cos(math.radians(a)) * r1, y - 30 * sc + math.sin(math.radians(a)) * r1)], "#f5c518", 5)
    elif kind == "shock_lines":
        for i in range(8):
            a = math.radians(-180 + i * 25.7 - 0)
            r0 = (70 + 20 * k) * s
            r1 = r0 + 40 * s
            pen.stroke([(x + math.cos(a) * r0, y + math.sin(a) * r0), (x + math.cos(a) * r1, y + math.sin(a) * r1)], INK, 6)
    elif kind == "rain_cloud":
        _cloud_puff(pen, x, y, 40 * s, "#8e949c", 0.95)
        pen.alpha = a_out
        for i in range(5):
            yy = (t * 500 + i * 37) % (110 * s)
            xx = x - 40 * s + i * 20 * s
            pen.stroke([(xx, y + 30 * s + yy), (xx - 3, y + 46 * s + yy)], "#6fa8dc", 4)
    elif kind == "confetti":
        cols = ["#e85a5a", "#f5c518", "#5ab0e8", "#6cc070", "#c77ddf"]
        for i in range(24):
            px = x + rng.uniform(-260, 260) * s + math.sin(t * 4 + i) * 10
            py = y - 200 * s + (rng.uniform(0, 200) + 420 * k) * s
            pen.poly([(px, py), (px + 12 * s, py + 4), (px + 10 * s, py + 12 * s), (px - 2, py + 8 * s)], fill=cols[i % 5], outline=None)
    elif kind == "tear_fountain":
        for side in (-1, 1):
            pts = []
            for j in range(14):
                u = j / 13
                pts.append((x + side * (20 + 140 * u) * s, y - 70 * s * math.sin(u * math.pi * 0.9) + 60 * u * u * s + math.sin(t * 30 + j) * 2))
            pen.stroke(pts, "#8fc8ef", 14 * s)
    elif kind == "motion_lines":
        d = fx.get("dir", -1)
        for i in range(5):
            yy = y + (i - 2) * 22 * s
            ln = (60 + 30 * (i % 2)) * s
            pen.stroke([(x + d * 30 * s, yy), (x + d * (30 * s + ln), yy)], INK, 5)
    elif kind == "skull":
        sc = ease_out_back(clamp(k * 4))
        pen.circle((x, y), 32 * s * sc, fill="#ffffff", width=5)
        pen.circle((x - 11 * s * sc, y), 8 * s * sc, fill=INK, outline=None)
        pen.circle((x + 11 * s * sc, y), 8 * s * sc, fill=INK, outline=None)
    elif kind == "music_notes":
        for i in range(3):
            ph = (k * 1.5 + i * 0.33) % 1.0
            xx, yy = x + math.sin(t * 4 + i) * 30 * s + i * 25 * s, y - ph * 140 * s
            pen.circle((xx, yy), 10 * s, fill=INK, outline=None)
            pen.stroke([(xx + 9 * s, yy), (xx + 9 * s, yy - 36 * s)], INK, 5)
    elif kind == "dollar":
        for i in range(4):
            ph = (k + i * 0.25) % 1.0
            text_with_outline(pen, (x + (i - 1.5) * 40 * s, y - ph * 150 * s), "$", int(44 * s * pen.m.scale),
                              fill="#6cc070", outline=INK, kind="bold")
    elif kind == "fire":
        from .props import draw_prop
        draw_prop(pen, "fire", x, y, s, 0, t)
    elif kind == "ghost":
        yy = y - 160 * k * s
        pen.alpha = 0.75 * a_out
        pts = ellipse_pts(x, yy, 34 * s, 40 * s, 0, 24, 180, 360) + [(x + 34 * s, yy + 40 * s), (x + 12 * s, yy + 30 * s), (x - 10 * s, yy + 42 * s), (x - 34 * s, yy + 34 * s)]
        pen.poly(pts, fill="#ffffff", width=4)
        pen.circle((x - 10 * s, yy - 4 * s), 5 * s, fill=INK, outline=None)
        pen.circle((x + 10 * s, yy - 4 * s), 5 * s, fill=INK, outline=None)
    pen.alpha = 1.0


def draw_screen_fx(img_draw, size, fx, k, t, rng_seed=0):
    W, H = size
    kind = fx["type"]
    rng = random.Random(rng_seed + int(t * 24))
    if kind == "flash":
        a = int(255 * (1 - k) * fx.get("strength", 0.85))
        img_draw.rectangle((0, 0, W, H), fill=(255, 255, 255, a))
    elif kind == "speed_lines":
        cx, cy = W * fx.get("cx", 0.5), H * fx.get("cy", 0.42)
        n = 46
        R = math.hypot(W, H)
        for i in range(n):
            a = 2 * math.pi * i / n + rng.uniform(-0.05, 0.05)
            r0 = R * rng.uniform(0.33, 0.45)
            w = rng.uniform(0.006, 0.018)
            p1 = (cx + math.cos(a - w) * R, cy + math.sin(a - w) * R)
            p2 = (cx + math.cos(a + w) * R, cy + math.sin(a + w) * R)
            p0 = (cx + math.cos(a) * r0, cy + math.sin(a) * r0)
            img_draw.polygon([p0, p1, p2], fill=(30, 28, 25, int(150 * (1 - k * 0.3))))
