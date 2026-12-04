"""Doodle props. Each prop is drawn in local units with its origin at the
bottom-centre (so it sits on the ground at y=0). ``GRIP`` gives the point a
hand holds, relative to that origin. Sizes are in world units (an adult is
~420 tall)."""
from __future__ import annotations

import math

from .draw import INK, M, bez2, ellipse_pts, mix, shade, through, with_alpha

LW = 5.0
BROWN = "#7a4a2b"


def _poop(p, t):
    c, hi = "#6e4126", "#9b6a45"
    p.ellipse(0, -16, 46, 18, 0, fill=c, width=LW)
    p.ellipse(0, -38, 34, 15, 0, fill=c, width=LW)
    p.ellipse(2, -57, 22, 12, 0, fill=c, width=LW)
    p.poly(through((-6, -66), (8, -82), (14, -68), 10) + [(10, -62)], fill=c, width=LW)
    for x, y, r in ((-18, -20, 7), (-10, -42, 5), (-4, -60, 4)):
        p.ellipse(x, y, r * 1.6, r * 0.7, -15, fill=hi, outline=None)
    # drips
    for i, x in enumerate((-30, 12, 34)):
        ln = 10 + 8 * (0.5 + 0.5 * math.sin(t * 4 + i))
        p.stroke([(x, -4), (x, -4 + ln)], c, 6)


def _banana_peel(p, t):
    y = "#f2d24b"
    for a in (-55, 0, 55):
        pts = []
        for i in range(12):
            k = i / 11
            pts.append((math.sin(math.radians(a)) * 38 * k + (k * k * 12 * (1 if a > 0 else -1 if a < 0 else 0)),
                        -6 - math.cos(math.radians(a)) * 30 * k + k * k * 18))
        p.taper(pts, 16, 9, INK)
        p.taper(pts, 11, 5, y)
    p.ellipse(0, -8, 14, 9, 0, fill=y, width=LW)
    p.stroke([(0, -14), (2, -26)], "#6b5a2a", 6)


def _banana(p, t):
    pts = bez2((-30, -10), (0, -42), (32, -14), 14)
    p.taper(pts, 22, 16, INK)
    p.taper(pts, 15, 10, "#f2d24b")
    p.stroke([(30, -16), (36, -20)], "#5e4a1e", 6)


def _trash_can(p, t):
    c = "#7c7e72"
    p.poly([(-55, -150), (55, -150), (46, 0), (-46, 0)], fill=c, width=LW + 1)
    for x in (-25, 0, 25):
        p.stroke([(x, -135), (x * 0.85, -14)], shade(c, 0.75), 4)
    p.poly([(-64, -150), (64, -150), (60, -168), (-60, -168)], fill=shade(c, 0.9), width=LW + 1)
    p.ellipse(0, -172, 16, 6, 0, fill=shade(c, 0.9), width=LW)


def _toilet(p, t):
    w = "#f4f2ea"
    p.poly([(-40, -190), (40, -190), (40, -110), (-40, -110)], fill=w, width=LW)
    p.poly([(-28, 0), (28, 0), (22, -70), (-22, -70)], fill=w, width=LW)
    p.ellipse(0, -88, 70, 24, 0, fill=w, width=LW)
    p.ellipse(0, -92, 50, 14, 0, fill="#bfd6e3", width=LW * 0.7)
    p.stroke([(-12, -175), (12, -175)], INK, 5)


def _phone(p, t):
    p.poly([(-16, -60), (16, -60), (16, 0), (-16, 0)], fill="#2d2d33", width=LW)
    p.poly([(-11, -52), (11, -52), (11, -9), (-11, -9)], fill="#8fd0f0", outline=None)


def _cake(p, t):
    p.poly([(-50, -55), (50, -55), (50, 0), (-50, 0)], fill="#f3d8b0", width=LW)
    p.poly([(-50, -55), (50, -55), (50, -40)] + [(50 - i * 10, -40 + (8 if i % 2 else 0)) for i in range(11)],
           fill="#f2a7b9", width=LW * 0.8)
    p.stroke([(0, -55), (0, -80)], "#f4f0e0", 9)
    p.ellipse(0, -88, 6, 10, 0, fill="#f5a623", width=3)


def _ball(p, t):
    p.circle((0, -28), 28, fill="#e2604d", width=LW)
    p.arc(0, -28, 28, 10, 0, 180, INK, 4)
    p.ellipse(-9, -38, 7, 4, -30, fill="#ffffff", outline=None)


def _chair(p, t):
    c = "#b98d5f"
    p.poly([(-38, -80), (38, -80), (38, -68), (-38, -68)], fill=c, width=LW)
    for x in (-32, 32):
        p.stroke([(x, -70), (x, 0)], INK, 8)
    p.poly([(-38, -80), (-28, -80), (-28, -170), (-38, -170)], fill=c, width=LW)
    p.poly([(-38, -170), (-6, -170), (-6, -150), (-38, -150)], fill=c, width=LW)


def _door(p, t):
    c = "#c49a6c"
    p.poly([(-70, -330), (70, -330), (70, 0), (-70, 0)], fill="#e9e3c8", width=LW + 1)
    p.poly([(-58, -318), (58, -318), (58, 0), (-58, 0)], fill=c, width=LW)
    p.circle((40, -150), 7, fill="#f0c94a", width=3)


def _bucket(p, t):
    p.poly([(-36, -70), (36, -70), (28, 0), (-28, 0)], fill="#7fa7c9", width=LW)
    p.ellipse(0, -70, 36, 9, 0, fill="#b8dcf2", width=LW)
    p.arc(0, -70, 34, 40, 180, 360, INK, 4)


def _ice_cream(p, t):
    p.poly([(-18, -50), (18, -50), (0, 0)], fill="#e2b06e", width=LW)
    p.circle((0, -64), 22, fill="#f5c4d3", width=LW)
    p.circle((0, -88), 18, fill="#fbf4e3", width=LW)


def _book(p, t):
    p.poly([(-34, -50), (34, -50), (34, 0), (-34, 0)], fill="#d1584c", width=LW)
    p.poly([(-28, -44), (30, -44), (30, -6), (-28, -6)], fill="#f7f1e1", outline=None)
    p.stroke([(0, -50), (0, 0)], INK, 4)


def _money(p, t):
    p.poly([(-40, -44), (40, -44), (40, 0), (-40, 0)], fill="#9ccc8a", width=LW)
    p.circle((0, -22), 12, fill="#cde8bf", width=3)


def _coin(p, t):
    p.circle((0, -20), 20, fill="#f1c232", width=LW)
    p.circle((0, -20), 11, fill=None, width=3)


def _rock(p, t):
    p.poly([(-40, 0), (-44, -24), (-20, -46), (16, -44), (42, -20), (38, 0)], fill="#a39e8c", width=LW)


def _bomb(p, t):
    p.circle((0, -36), 34, fill="#2b2b30", width=LW)
    p.stroke(bez2((16, -66), (30, -84), (40, -76), 8), "#8a7a5a", 5)
    f = 6 + 3 * math.sin(t * 40)
    p.circle((42, -78), f, fill="#f5a623", outline=None)
    p.circle((42, -78), f * 0.5, fill="#fff3a0", outline=None)


def _table(p, t):
    c = "#c49a6c"
    p.poly([(-110, -120), (110, -120), (110, -104), (-110, -104)], fill=c, width=LW)
    for x in (-95, 95):
        p.stroke([(x, -106), (x, 0)], INK, 9)


def _tv(p, t):
    p.poly([(-90, -170), (90, -170), (90, -40), (-90, -40)], fill="#4a4a52", width=LW)
    p.poly([(-76, -156), (76, -156), (76, -54), (-76, -54)], fill="#9fd3e8", outline=None)
    p.stroke([(-40, -40), (-50, 0)], INK, 6)
    p.stroke([(40, -40), (50, 0)], INK, 6)


def _sign(p, t, text=""):
    p.stroke([(0, 0), (0, -150)], INK, 9)
    p.poly([(-80, -230), (80, -230), (80, -140), (-80, -140)], fill="#f7f1dc", width=LW)


def _gift(p, t):
    p.poly([(-40, -70), (40, -70), (40, 0), (-40, 0)], fill="#e86a6a", width=LW)
    p.poly([(-46, -86), (46, -86), (46, -70), (-46, -70)], fill="#e86a6a", width=LW)
    p.poly([(-8, -86), (8, -86), (8, 0), (-8, 0)], fill="#f2d24b", outline=None)
    p.ellipse(-14, -96, 14, 9, 20, fill="#f2d24b", width=4)
    p.ellipse(14, -96, 14, 9, -20, fill="#f2d24b", width=4)


def _slipper(p, t):
    p.ellipse(0, -8, 44, 15, 0, fill="#e5604f", width=LW)
    p.arc(8, -14, 20, 16, 180, 360, INK, 9)
    p.arc(8, -14, 20, 16, 180, 360, "#3f7fbf", 5)


def _broom(p, t):
    p.stroke([(0, -40), (0, -230)], "#a07a4a", 10)
    p.poly([(-30, 0), (30, 0), (14, -46), (-14, -46)], fill="#e3c27a", width=LW)
    for x in (-18, -6, 6, 18):
        p.stroke([(x * 0.6, -40), (x, -4)], shade("#e3c27a", 0.7), 3)


def _laptop(p, t):
    p.poly([(-60, -90), (60, -90), (54, -14), (-54, -14)], fill="#5d6470", width=LW)
    p.poly([(-50, -82), (50, -82), (46, -22), (-46, -22)], fill="#a6d6ef", outline=None)
    p.poly([(-72, -14), (72, -14), (80, 0), (-80, 0)], fill="#7d8592", width=LW)


def _burger(p, t):
    p.ellipse(0, -10, 40, 10, 0, fill="#e0a95f", width=LW)
    p.poly([(-42, -24), (42, -24), (40, -16), (-40, -16)], fill="#6b3e22", width=LW * 0.8)
    p.stroke([(-44, -28) if i == 0 else (-44 + i * 8, -28 + (5 if i % 2 else 0)) for i in range(12)], "#7cbf5a", 7)
    p.poly(ellipse_pts(0, -32, 42, 30, 0, 24, 180, 360), fill="#e8b26a", width=LW)


def _chicken(p, t):
    p.ellipse(-8, -26, 30, 22, -20, fill="#c97a3c", width=LW)
    p.stroke([(14, -14), (40, 2)], "#f4efe0", 10)
    p.circle((44, 0), 6, fill="#f4efe0", width=3)


def _bowl(p, t):
    p.poly(ellipse_pts(0, -40, 50, 40, 0, 24, 0, 180), fill="#f1ede0", width=LW)
    p.ellipse(0, -40, 50, 10, 0, fill="#f0c56e", width=LW * 0.8)
    for x in (-20, -5, 10):
        p.stroke(bez2((x, -44), (x + 6, -70), (x - 4, -96), 8), "#c9c3b3", 3)
    p.stroke([(18, -46), (44, -96)], "#8a6a45", 5)
    p.stroke([(26, -46), (54, -92)], "#8a6a45", 5)


def _glass(p, t):
    p.poly([(-18, -60), (18, -60), (14, 0), (-14, 0)], fill="#d7eef7", width=LW * 0.8)
    p.poly([(-16, -40), (16, -40), (14, -2), (-14, -2)], fill="#9fd0ec", outline=None)


def _bottle(p, t):
    p.poly([(-16, -60), (16, -60), (16, 0), (-16, 0)], fill="#7fbf7f", width=LW)
    p.poly([(-7, -86), (7, -86), (7, -60), (-7, -60)], fill="#7fbf7f", width=LW)


def _toilet_paper(p, t):
    p.poly([(-22, -50), (22, -50), (22, 0), (-22, 0)], fill="#fbf9f2", width=LW)
    p.ellipse(0, -50, 22, 7, 0, fill="#fbf9f2", width=LW)
    p.ellipse(0, -50, 7, 3, 0, fill="#c9c3b3", outline=None)


def _dog(p, t):
    c = "#d9c39a"
    wag = math.sin(t * 20) * 15
    p.stroke(bez2((-46, -50), (-66, -70), (-64 + wag * 0.5, -88), 8), INK, 7)
    for x in (-34, -18, 20, 34):
        p.stroke([(x, -36), (x, 0)], INK, 8)
    p.ellipse(0, -50, 52, 24, 0, fill=c, width=LW)
    p.ellipse(52, -78, 26, 22, 0, fill=c, width=LW)
    p.ellipse(38, -86, 9, 18, 25, fill=shade(c, 0.75), width=4)
    p.circle((58, -82), 5, fill=INK, outline=None)
    p.circle((76, -74), 6, fill=INK, outline=None)


def _cat(p, t):
    c = "#9a9a9a"
    p.stroke(bez2((-40, -36), (-70, -40), (-60 + math.sin(t * 6) * 8, -90), 8), INK, 7)
    for x in (-24, 24):
        p.stroke([(x, -26), (x, 0)], INK, 7)
    p.ellipse(0, -38, 42, 20, 0, fill=c, width=LW)
    p.circle((40, -66), 22, fill=c, width=LW)
    p.poly([(26, -82), (30, -100), (40, -86)], fill=c, width=4)
    p.poly([(44, -86), (54, -100), (58, -80)], fill=c, width=4)
    p.circle((40, -66), 4, fill=INK, outline=None)
    p.circle((52, -66), 4, fill=INK, outline=None)


def _bird(p, t):
    flap = math.sin(t * 30) * 20
    p.circle((0, -20), 18, fill="#8fb8de", width=LW * 0.8)
    p.poly([(16, -22), (30, -18), (16, -14)], fill="#f2b33d", width=3)
    p.poly([(-4, -24), (-26, -40 - flap), (-14, -14)], fill="#6f9cc6", width=4)
    p.circle((6, -26), 3, fill=INK, outline=None)


def _egg(p, t):
    p.ellipse(0, -26, 20, 26, 0, fill="#fbf7ec", width=LW)


def _pan(p, t):
    p.ellipse(0, -14, 52, 16, 0, fill="#3b3b40", width=LW)
    p.stroke([(48, -14), (110, -22)], INK, 12)


def _hammer(p, t):
    p.stroke([(0, 0), (0, -120)], "#a07a4a", 11)
    p.poly([(-34, -142), (34, -142), (34, -112), (-34, -112)], fill="#7c7e86", width=LW)


def _balloon(p, t):
    sway = math.sin(t * 3) * 6
    p.stroke(bez2((0, 0), (12, -60), (sway, -120), 10), INK, 3)
    p.ellipse(sway, -160, 32, 40, 0, fill="#e2604d", width=LW)
    p.ellipse(sway - 10, -172, 7, 11, -20, fill="#f4a49a", outline=None)


def _umbrella(p, t):
    p.stroke([(0, 0), (0, -150)], INK, 6)
    p.poly(ellipse_pts(0, -150, 90, 50, 0, 24, 180, 360), fill="#5d8fc9", width=LW)


def _cloud(p, t):
    c = "#9aa0a8"
    for x, y, r in ((-40, -30, 30), (0, -46, 40), (42, -30, 30), (0, -20, 34)):
        p.circle((x, y), r, fill=c, width=LW)
    for x in (-40, -10, 20, 50):
        yy = (t * 300 + x * 7) % 90
        p.stroke([(x, 10 + yy), (x - 4, 24 + yy)], "#7fb3e0", 4)


def _report(p, t, text="0"):
    p.poly([(-46, -120), (46, -120), (46, 0), (-46, 0)], fill="#fbf9f2", width=LW)
    for y in (-96, -80, -64):
        p.stroke([(-34, y), (10, y)], "#b3ad9a", 3)


def _shoe(p, t):
    p.poly([(-30, 0), (-30, -30), (-6, -32), (6, -14), (36, -12), (40, 0)], fill="#6b4a3a", width=LW)


def _hat(p, t):
    p.ellipse(0, -6, 50, 9, 0, fill="#3b3b40", width=LW)
    p.poly([(-30, -6), (30, -6), (26, -56), (-26, -56)], fill="#3b3b40", width=LW)


def _flower(p, t):
    p.stroke([(0, 0), (0, -60)], "#5e9e4f", 6)
    for a in range(0, 360, 60):
        x, y = math.cos(math.radians(a)) * 14, -70 + math.sin(math.radians(a)) * 14
        p.circle((x, y), 11, fill="#f39bb2", width=3)
    p.circle((0, -70), 9, fill="#f2d24b", width=3)


def _pot(p, t):
    p.poly([(-50, -70), (50, -70), (44, 0), (-44, 0)], fill="#7c7e86", width=LW)
    p.ellipse(0, -70, 52, 10, 0, fill="#5f6168", width=LW)
    for x in (-20, 0, 20):
        yy = (t * 60 + x) % 40
        p.stroke(bez2((x, -80 - yy), (x + 8, -95 - yy), (x, -110 - yy), 6), with_alpha("#ffffff", 0.8), 4)


def _bed(p, t):
    p.poly([(-150, -70), (150, -70), (150, -30), (-150, -30)], fill="#f1ede0", width=LW)
    p.poly([(-160, -140), (-140, -140), (-140, 0), (-160, 0)], fill="#b98d5f", width=LW)
    p.poly([(140, -100), (160, -100), (160, 0), (140, 0)], fill="#b98d5f", width=LW)
    p.ellipse(-110, -84, 28, 14, 0, fill="#fbf9f2", width=4)


def _sofa(p, t):
    c = "#b7a5c9"
    p.poly([(-150, -130), (150, -130), (150, -60), (-150, -60)], fill=c, width=LW)
    p.poly([(-170, -90), (170, -90), (170, 0), (-170, 0)], fill=c, width=LW)
    p.poly([(-170, -110), (-140, -110), (-140, 0), (-170, 0)], fill=shade(c, 0.9), width=LW)
    p.poly([(140, -110), (170, -110), (170, 0), (140, 0)], fill=shade(c, 0.9), width=LW)


def _fridge(p, t):
    p.poly([(-55, -320), (55, -320), (55, 0), (-55, 0)], fill="#eef2f4", width=LW)
    p.stroke([(-55, -210), (55, -210)], INK, 4)
    p.stroke([(40, -280), (40, -240)], INK, 6)
    p.stroke([(40, -180), (40, -120)], INK, 6)


def _desk(p, t):
    c = "#c49a6c"
    p.poly([(-90, -110), (90, -110), (90, -94), (-90, -94)], fill=c, width=LW)
    for x in (-78, 78):
        p.stroke([(x, -96), (x, 0)], INK, 8)


def _water_splash(p, t):
    for i in range(7):
        a = math.radians(-160 + i * 23)
        p.ellipse(math.cos(a) * 40, -30 + math.sin(a) * 30, 9, 14, i * 20, fill="#9fd0ec", width=3)


def _fire(p, t):
    for i, (c, s) in enumerate((("#f26b3a", 1.0), ("#f5a623", 0.7), ("#fff0a0", 0.4))):
        fl = math.sin(t * 25 + i) * 6
        p.poly([(-34 * s, 0), (-30 * s, -40 * s), (-12 * s, -64 * s - fl), (0, -96 * s + fl), (14 * s, -60 * s),
                (30 * s, -44 * s - fl), (34 * s, 0)], fill=c, outline=INK if i == 0 else None, width=4)


def _knife_fork(p, t):
    p.stroke([(-10, 0), (-10, -80)], "#9a9ca4", 7)
    p.stroke([(10, 0), (10, -80)], "#9a9ca4", 7)


DRAW = {
    "poop": _poop, "banana_peel": _banana_peel, "banana": _banana, "trash_can": _trash_can,
    "toilet": _toilet, "phone": _phone, "cake": _cake, "ball": _ball, "chair": _chair, "door": _door,
    "bucket": _bucket, "ice_cream": _ice_cream, "book": _book, "money": _money, "coin": _coin,
    "rock": _rock, "bomb": _bomb, "table": _table, "tv": _tv, "sign": _sign, "gift": _gift,
    "slipper": _slipper, "broom": _broom, "laptop": _laptop, "burger": _burger, "chicken": _chicken,
    "bowl": _bowl, "glass": _glass, "bottle": _bottle, "toilet_paper": _toilet_paper, "dog": _dog,
    "cat": _cat, "bird": _bird, "egg": _egg, "pan": _pan, "hammer": _hammer, "balloon": _balloon,
    "umbrella": _umbrella, "cloud": _cloud, "report": _report, "shoe": _shoe, "hat": _hat,
    "flower": _flower, "pot": _pot, "bed": _bed, "sofa": _sofa, "fridge": _fridge, "desk": _desk,
    "water_splash": _water_splash, "fire": _fire, "cutlery": _knife_fork,
}

# where a hand grabs the prop (relative to bottom-centre origin)
GRIP = {
    "poop": (0, -30), "banana": (-20, -16), "phone": (0, -24), "cake": (0, -10), "ball": (0, -10),
    "bucket": (0, -100), "ice_cream": (0, -8), "book": (0, -25), "money": (-30, -22), "coin": (0, -20),
    "rock": (0, -20), "bomb": (0, -20), "gift": (0, -40), "slipper": (-30, -10), "broom": (0, -150),
    "laptop": (0, -10), "burger": (0, -20), "chicken": (40, 0), "bowl": (0, -20), "glass": (0, -30),
    "bottle": (0, -40), "toilet_paper": (0, -25), "egg": (0, -26), "pan": (95, -20), "hammer": (0, -20),
    "balloon": (0, 0), "umbrella": (0, -20), "report": (-40, -60), "shoe": (0, -15), "hat": (0, -30),
    "flower": (0, -20), "banana_peel": (0, -10), "sign": (0, -60), "cat": (0, -40), "bird": (0, -20),
    "dog": (0, -50), "cutlery": (0, -20),
}

TEXT_PROPS = {"sign": (0, -185, 46), "report": (12, -40, 64)}


def draw_prop(pen, kind, x, y, scale=1.0, rot=0.0, t=0.0, flip=1, text=None, font_fn=None, grip=False):
    fn = DRAW.get(kind)
    if fn is None:
        raise ValueError(f"unknown prop '{kind}'. Options: {', '.join(sorted(DRAW))}")
    m = M.T(x, y) @ M.R(rot) @ M.S(scale * flip, scale)
    if grip:
        g = GRIP.get(kind, (0, -20))
        m = m @ M.T(-g[0], -g[1])
    pen.push(m)
    fn(pen, t)
    pen.pop()
    if text and kind in TEXT_PROPS and font_fn:
        tx, ty, size = TEXT_PROPS[kind]
        pm = M.T(x, y) @ M.R(rot) @ M.S(scale * flip, scale)
        if grip:
            g = GRIP.get(kind, (0, -20))
            pm = pm @ M.T(-g[0], -g[1])
        wp = pm.apply((tx, ty))
        sp = pen.m.apply(wp)
        px = max(10, int(size * scale * pen.m.scale * (0.7 if len(text) > 4 else 1.0)))
        pen.d.text(sp, text, font=font_fn(px), fill=pen.col("#c0392b" if kind == "report" else INK), anchor="mm")
