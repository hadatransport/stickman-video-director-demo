"""Faint line-art backgrounds. The ground line is y=1000; the stage spans
x 0..1000 (drawn wider so pans/close-ups never run out of scenery).
Everything is low-contrast so characters always pop, like the reference style."""
from __future__ import annotations

import math

from PIL import Image, ImageDraw

from .draw import bez2, ellipse_pts, hexc, mix

BG = {
    "cream": "#f6f3d8",
    "drama": "#f3d9c8",
    "night": "#2f3447",
    "dark": "#3a3632",
    "blue": "#dcebf2",
    "pink": "#f6dde0",
    "green": "#e3efd5",
}

L = "#cfc8a6"   # faint line
F1 = "#ece6c7"  # faint fill
F2 = "#e4ddbb"

GROUND = 1000.0


def bg_color(name):
    return hexc(BG.get(name, name if str(name).startswith("#") else BG["cream"]))


_grad_cache = {}


def radial_bg(size, inner, outer):
    key = (size, inner, outer)
    if key in _grad_cache:
        return _grad_cache[key].copy()
    W, H = size
    small = Image.new("RGBA", (W // 8, H // 8))
    px = small.load()
    ci, co = hexc(inner), hexc(outer)
    cx, cy = small.width / 2, small.height * 0.45
    R = math.hypot(small.width / 2, small.height * 0.55)
    for y in range(small.height):
        for x in range(small.width):
            k = min(1.0, math.hypot(x - cx, y - cy) / R)
            k = k ** 1.6
            px[x, y] = tuple(int(ci[i] + (co[i] - ci[i]) * k) for i in range(3)) + (255,)
    img = small.resize(size, Image.BICUBIC)
    _grad_cache[key] = img
    return img.copy()


def draw_setting(pen, name, t=0.0):
    fn = SETTINGS.get(name)
    if fn:
        fn(pen, t)


def _floor(pen, y=880):
    pen.stroke([(-800, y), (1800, y)], L, 4)


def _room(pen, t):
    _floor(pen, 860)
    # window
    pen.poly([(120, 380), (330, 380), (330, 600), (120, 600)], fill="#e6eef0", outline=L, width=5)
    pen.stroke([(225, 380), (225, 600)], L, 4)
    pen.stroke([(120, 490), (330, 490)], L, 4)
    # picture frame
    pen.poly([(620, 420), (760, 420), (760, 520), (620, 520)], fill=F1, outline=L, width=5)
    pen.stroke(bez2((635, 505), (680, 450), (745, 505), 10), L, 4)
    # plant
    pen.poly([(860, 860), (930, 860), (920, 790), (870, 790)], fill=F2, outline=L, width=4)
    for a in (-30, 0, 30):
        pen.stroke(bez2((895, 790), (895 + a, 740), (895 + a * 1.8, 700), 8), L, 4)
    # lamp
    pen.stroke([(40, 860), (40, 600)], L, 4)
    pen.poly([(0, 600), (80, 600), (60, 540), (20, 540)], fill=F1, outline=L, width=4)


def _park(pen, t):
    for x, s in ((60, 1.0), (930, 1.15), (-260, 0.9), (1250, 1.0)):
        pen.poly([(x - 14 * s, GROUND - 40), (x + 14 * s, GROUND - 40), (x + 10 * s, GROUND - 330 * s), (x - 10 * s, GROUND - 330 * s)],
                 fill=F2, outline=L, width=4)
        for dx, dy, r in ((-60, -360, 80), (50, -380, 90), (0, -450, 95)):
            pen.circle((x + dx * s, GROUND + dy * s), r * s, fill=F1, outline=L, width=4)
    # bushes
    for x in (300, 700):
        for dx, r in ((-30, 34), (10, 44), (50, 32)):
            pen.circle((x + dx, GROUND - 50), r, fill=F1, outline=L, width=4)
    # grass tufts
    for x in range(-200, 1300, 90):
        pen.stroke([(x, GROUND - 2), (x + 6, GROUND - 18), (x + 12, GROUND - 2)], L, 3)
    # sun
    pen.circle((780, 260), 50, fill="#f7ecc0", outline=L, width=4)


def _street(pen, t):
    for i, (x, w, h) in enumerate(((-150, 220, 520), (90, 180, 420), (300, 240, 600), (560, 200, 460), (780, 260, 560), (1060, 200, 480))):
        pen.poly([(x, GROUND - 60), (x + w, GROUND - 60), (x + w, GROUND - 60 - h), (x, GROUND - 60 - h)], fill=F1, outline=L, width=4)
        for wy in range(int(GROUND - 60 - h + 40), int(GROUND - 120), 90):
            for wx in range(int(x + 30), int(x + w - 40), 60):
                pen.poly([(wx, wy), (wx + 30, wy), (wx + 30, wy + 40), (wx, wy + 40)], fill=F2, outline=L, width=3)
    pen.stroke([(-800, GROUND - 60), (1800, GROUND - 60)], L, 4)
    pen.stroke([(880, GROUND), (880, GROUND - 380)], L, 6)
    pen.poly([(850, GROUND - 380), (930, GROUND - 380), (910, GROUND - 410), (870, GROUND - 410)], fill=F2, outline=L, width=4)


def _classroom(pen, t):
    _floor(pen, 860)
    pen.poly([(220, 380), (780, 380), (780, 640), (220, 640)], fill="#9fb59a", outline=L, width=6)
    pen.stroke([(260, 450), (420, 450)], "#e9efe2", 4)
    pen.stroke([(260, 500), (520, 500)], "#e9efe2", 4)
    pen.circle((880, 360), 40, fill=F1, outline=L, width=4)
    pen.stroke([(880, 360), (880, 334)], L, 4)
    pen.stroke([(880, 360), (900, 368)], L, 4)


def _kitchen(pen, t):
    _floor(pen, 860)
    pen.poly([(-200, 700), (640, 700), (640, 860), (-200, 860)], fill=F1, outline=L, width=4)
    pen.poly([(-200, 680), (660, 680), (660, 700), (-200, 700)], fill=F2, outline=L, width=4)
    for x in (0, 200, 400):
        pen.poly([(x, 380), (x + 180, 380), (x + 180, 540), (x, 540)], fill=F1, outline=L, width=4)
    pen.poly([(760, 480), (900, 480), (900, 860), (760, 860)], fill="#eceeea", outline=L, width=4)
    pen.stroke([(760, 610), (900, 610)], L, 4)


def _bathroom(pen, t):
    _floor(pen, 860)
    for y in range(300, 860, 80):
        pen.stroke([(-400, y), (1400, y)], "#ddd6b7", 2)
    for x in range(-400, 1400, 80):
        pen.stroke([(x, 300), (x, 860)], "#ddd6b7", 2)
    pen.poly([(380, 380), (620, 380), (620, 560), (380, 560)], fill="#e3eef2", outline=L, width=5)


def _beach(pen, t):
    pen.poly([(-800, 760), (1800, 760), (1800, 880), (-800, 880)], fill="#dbe9e4", outline=None)
    pen.stroke([(-800, 760), (1800, 760)], L, 4)
    for i in range(6):
        x = -100 + i * 230 + math.sin(t * 2 + i) * 10
        pen.stroke(bez2((x, 820), (x + 30, 805), (x + 60, 820), 8), "#b9d2cb", 3)
    pen.circle((800, 280), 60, fill="#f7ecc0", outline=L, width=4)
    pen.stroke(bez2((120, GROUND), (100, 700), (150, 520), 12), L, 8)
    for a in (-160, -120, -60, -20):
        pen.stroke(bez2((150, 520), (150 + math.cos(math.radians(a)) * 90, 470), (150 + math.cos(math.radians(a)) * 150, 540), 10), L, 5)


def _office(pen, t):
    _floor(pen, 860)
    pen.poly([(100, 340), (420, 340), (420, 600), (100, 600)], fill="#e6eef0", outline=L, width=5)
    for y in range(360, 600, 30):
        pen.stroke([(100, y), (420, y)], "#d6dcd8", 3)
    pen.poly([(620, 700), (980, 700), (980, 720), (620, 720)], fill=F2, outline=L, width=4)
    pen.poly([(720, 590), (860, 590), (860, 690), (720, 690)], fill=F1, outline=L, width=4)


def _night(pen, t):
    for i in range(30):
        x = (i * 137) % 1600 - 300
        y = (i * 71) % 600 + 100
        r = 3 + (i % 3)
        tw = 0.6 + 0.4 * math.sin(t * 3 + i)
        pen.circle((x, y), r * tw, fill="#f4efc9", outline=None)
    pen.circle((780, 260), 60, fill="#f4efc9", outline=None)
    pen.circle((805, 245), 52, fill=BG["night"], outline=None)


def _bedroom(pen, t):
    _room(pen, t)


SETTINGS = {
    "plain": None, "room": _room, "park": _park, "street": _street, "classroom": _classroom,
    "kitchen": _kitchen, "bathroom": _bathroom, "beach": _beach, "office": _office, "night": _night,
    "bedroom": _bedroom,
}

SETTING_BG = {"night": "night"}
