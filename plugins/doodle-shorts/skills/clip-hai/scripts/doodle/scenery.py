"""Vivid, colourful backgrounds with ambient animation (style "vivid").

Ground line y=1000. Everything is drawn in world space with a soft brown
outline (thinner than the characters' black ink) so characters still pop.
Ambient motion: drifting clouds, falling leaves, waves, twinkling stars,
steam, ticking clocks, swaying curtains.
"""
from __future__ import annotations

import math

from .draw import bez2, mix

OL = "#6e5b47"      # background outline
OLW = 4.0
GROUND = 1000.0
X0, X1 = -900, 1900  # drawn wider than the stage for pans/zooms
Y_TOP = -1400


# ------------------------------------------------------------------ helpers
def _rect(pen, x0, y0, x1, y1, fill, outline=OL, width=OLW):
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=fill, outline=outline, width=width)


def _bands(pen, y0, y1, c0, c1, n=10):
    for i in range(n):
        a = y0 + (y1 - y0) * i / n
        b = y0 + (y1 - y0) * (i + 1) / n + 2
        pen.poly([(X0, a), (X1, a), (X1, b), (X0, b)], fill=mix(c0, c1, i / (n - 1)), outline=None)


def _sky(pen, top="#7cc8f2", horizon="#dff3fb", y1=GROUND):
    _bands(pen, Y_TOP, y1, top, horizon, 12)


def _cloud(pen, x, y, s=1.0, col="#ffffff"):
    for dx, dy, r in ((-55, 8, 38), (-15, -14, 50), (35, -4, 42), (70, 12, 30)):
        pen.circle((x + dx * s, y + dy * s), r * s, fill=col, outline=OL, width=OLW * 0.8)
    for dx, dy, r in ((-55, 8, 36), (-15, -14, 48), (35, -4, 40), (70, 12, 28)):
        pen.circle((x + dx * s, y + dy * s), r * s, fill=col, outline=None)
    pen.poly([(x - 85 * s, y + 20 * s), (x + 95 * s, y + 20 * s), (x + 95 * s, y + 38 * s), (x - 85 * s, y + 38 * s)],
             fill=col, outline=None)


def _clouds(pen, t, ys=(120, 260, 60), speed=12):
    for i, y in enumerate(ys):
        span = X1 - X0
        x = X0 + ((i * 760 + t * speed * (1 + i * 0.4)) % span)
        _cloud(pen, x, y, 0.9 + 0.25 * (i % 2))


def _sun(pen, x, y, t, r=62):
    for i in range(12):
        a = math.radians(i * 30 + t * 15)
        r0, r1 = r * 1.25, r * (1.65 + 0.12 * math.sin(t * 3 + i))
        pen.stroke([(x + math.cos(a) * r0, y + math.sin(a) * r0), (x + math.cos(a) * r1, y + math.sin(a) * r1)],
                   "#ffc83d", 9)
    pen.circle((x, y), r, fill="#ffd84d", outline="#e8a020", width=OLW)
    pen.circle((x - r * 0.3, y - r * 0.3), r * 0.25, fill="#fff2a8", outline=None)


def _hills(pen, y=GROUND - 60, cols=("#b7e19a", "#9fd27f")):
    for j, c in enumerate(cols):
        pts = [(X0, GROUND)]
        for i in range(0, 29):
            x = X0 + i * 100
            pts.append((x, y - 70 - 60 * math.sin(i * 0.7 + j * 2.1) - j * -30))
        pts.append((X1, GROUND))
        pen.poly(pts, fill=c, outline=None)


def _tree(pen, x, s=1.0, leaf=("#4fae4f", "#6cc95a", "#8bdc6d")):
    pen.poly([(x - 16 * s, GROUND), (x + 16 * s, GROUND), (x + 11 * s, GROUND - 300 * s), (x - 11 * s, GROUND - 300 * s)],
             fill="#9c6b3c", outline=OL, width=OLW)
    for (dx, dy, r), c in zip(((-70, -330, 85), (60, -350, 92), (0, -430, 100), (-20, -300, 70)), (0, 1, 2, 1)):
        pen.circle((x + dx * s, GROUND + dy * s), r * s, fill=leaf[c], outline=OL, width=OLW)
    for dx, dy in ((-40, -420), (40, -360), (-80, -340)):
        pen.circle((x + dx * s, GROUND + dy * s), 14 * s, fill="#ff5a5a", outline=OL, width=2.5)  # apples


def _bush(pen, x, y=GROUND - 6, s=1.0):
    for dx, r in ((-38, 36), (0, 48), (40, 34)):
        pen.circle((x + dx * s, y - r * 0.7 * s), r * s, fill="#5cb85c", outline=OL, width=OLW)
    for dx, dy, c in ((-30, -50, "#ff6b8b"), (10, -70, "#ffd23f"), (35, -40, "#ff6b8b"), (-5, -35, "#ffffff")):
        pen.circle((x + dx * s, y + dy * s), 7 * s, fill=c, outline=None)


def _grass_ground(pen, t, base="#8fd16a", dark="#6fbf4f"):
    pen.poly([(X0, GROUND - 4), (X1, GROUND - 4), (X1, 2600), (X0, 2600)], fill=base, outline=None)
    pen.poly([(X0, GROUND + 70), (X1, GROUND + 70), (X1, 2600), (X0, 2600)], fill=mix(base, dark, 0.5), outline=None)
    pen.stroke([(X0, GROUND - 4), (X1, GROUND - 4)], OL, OLW * 0.8)
    for x in range(X0, X1, 70):
        sway = 4 * math.sin(t * 2 + x * 0.05)
        pen.stroke([(x, GROUND + 30), (x + 6 + sway, GROUND + 6), (x + 12, GROUND + 30)], dark, 4)
    for i, x in enumerate(range(X0 + 40, X1, 230)):
        c = ("#ff6b8b", "#ffd23f", "#ffffff", "#b36bff")[i % 4]
        y = GROUND + 50 + (i % 3) * 25
        for a in range(5):
            pen.circle((x + math.cos(a * 1.2566) * 7, y + math.sin(a * 1.2566) * 7), 5, fill=c, outline=None)
        pen.circle((x, y), 4, fill="#ff9f1c", outline=None)


def _leaves(pen, t, n=7, cols=("#7cc85a", "#f4a63a", "#e8743b")):
    for i in range(n):
        period = 5.0 + i % 3
        k = ((t + i * 1.7) % period) / period
        x = -100 + (i * 173) % 1200 + 60 * math.sin(k * 6.28 * 1.5 + i)
        y = -50 + k * 1050
        a = math.radians(k * 720 + i * 40)
        r = 13
        pts = [(x + math.cos(a) * r * 1.6, y + math.sin(a) * r * 1.6), (x + math.cos(a + 1.57) * r * 0.7, y + math.sin(a + 1.57) * r * 0.7),
               (x - math.cos(a) * r * 1.6, y - math.sin(a) * r * 1.6), (x - math.cos(a + 1.57) * r * 0.7, y - math.sin(a + 1.57) * r * 0.7)]
        pen.poly(pts, fill=cols[i % len(cols)], outline=OL, width=2)


def _wall(pen, col, y1=860, stripe=None):
    _rect(pen, X0, Y_TOP, X1, y1, col, outline=None)
    if stripe:
        for x in range(X0, X1, 90):
            pen.poly([(x, Y_TOP), (x + 40, Y_TOP), (x + 40, y1), (x, y1)], fill=stripe, outline=None)


def _wood_floor(pen, y0=860, col="#d39a62"):
    pen.poly([(X0, y0), (X1, y0), (X1, 2600), (X0, 2600)], fill=col, outline=None)
    for i, y in enumerate(range(int(y0) + 45, 1500, 55)):
        pen.stroke([(X0, y), (X1, y)], mix(col, "#7a4e2a", 0.35), 3)
        for x in range(X0 + (i % 2) * 120, X1, 240):
            pen.stroke([(x, y - 55), (x, y)], mix(col, "#7a4e2a", 0.3), 3)
    _rect(pen, X0, y0 - 22, X1, y0 + 4, "#fff4e0")  # baseboard


def _window(pen, x0, y0, x1, y1, t, curtain="#ff6b6b", night=False):
    _rect(pen, x0 - 14, y0 - 14, x1 + 14, y1 + 14, "#fff4e0")
    sky0, sky1 = ("#24305e", "#3d4f8a") if night else ("#7cc8f2", "#d8f1fb")
    for i in range(6):
        a = y0 + (y1 - y0) * i / 6
        pen.poly([(x0, a), (x1, a), (x1, a + (y1 - y0) / 6 + 1), (x0, a + (y1 - y0) / 6 + 1)],
                 fill=mix(sky0, sky1, i / 5), outline=None)
    if night:
        pen.circle((x0 + (x1 - x0) * 0.7, y0 + (y1 - y0) * 0.3), 22, fill="#fff3b0", outline=None)
    else:
        cx = x0 + ((t * 18) % (x1 - x0 + 160)) - 80
        if x0 + 40 < cx < x1 - 40:
            _cloud(pen, cx, y0 + (y1 - y0) * 0.35, 0.45)
    pen.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill=None, outline=OL, width=OLW + 2)
    pen.stroke([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], "#fff4e0", 10)
    pen.stroke([(x0, (y0 + y1) / 2), (x1, (y0 + y1) / 2)], "#fff4e0", 10)
    sw = 10 * math.sin(t * 1.5)
    for side in (-1, 1):
        xa = x0 - 30 if side < 0 else x1 + 30
        xb = xa + side * -70
        pen.poly([(xa, y0 - 30), (xb + sw * 0.3, y0 - 30), (xb + sw, y1 + 40), (xa, y1 + 40)], fill=curtain,
                 outline=OL, width=OLW)
    _rect(pen, x0 - 60, y0 - 46, x1 + 60, y0 - 28, "#b07a4a")


def _frame_art(pen, x0, y0, x1, y1):
    _rect(pen, x0, y0, x1, y1, "#ffcf56", width=OLW + 1)
    _rect(pen, x0 + 14, y0 + 14, x1 - 14, y1 - 14, "#a8e0ff", width=2)
    pen.poly([(x0 + 14, y1 - 14), ((x0 + x1) / 2 - 10, y0 + 40), ((x0 + x1) / 2 + 30, y1 - 14)], fill="#5cb85c", outline=None)
    pen.circle((x1 - 40, y0 + 36), 14, fill="#ff8c42", outline=None)


def _plant(pen, x, y=860, t=0.0):
    pen.poly([(x - 40, y), (x + 40, y), (x + 30, y - 75), (x - 30, y - 75)], fill="#e76f51", outline=OL, width=OLW)
    for a in (-35, -12, 12, 35):
        sw = 4 * math.sin(t * 1.6 + a)
        tip = (x + a * 2.2 + sw, y - 75 - 130 + abs(a))
        pen.poly(bez2((x, y - 75), (x + a * 1.2, y - 150), tip, 8) + bez2(tip, (x + a * 0.6, y - 140), (x + 6, y - 75), 8),
                 fill="#3fae62", outline=OL, width=2.5)


def _clock(pen, x, y, t, r=48):
    pen.circle((x, y), r, fill="#ffffff", outline=OL, width=OLW + 2)
    for i in range(12):
        a = math.radians(i * 30)
        pen.stroke([(x + math.cos(a) * r * 0.78, y + math.sin(a) * r * 0.78), (x + math.cos(a) * r * 0.9, y + math.sin(a) * r * 0.9)], OL, 3)
    am = math.radians(t * 60 - 90)
    ah = math.radians(t * 5 - 90 + 120)
    pen.stroke([(x, y), (x + math.cos(am) * r * 0.75, y + math.sin(am) * r * 0.75)], "#e63946", 4)
    pen.stroke([(x, y), (x + math.cos(ah) * r * 0.5, y + math.sin(ah) * r * 0.5)], OL, 6)


# ------------------------------------------------------------------ settings
def park(pen, t):
    _sky(pen)
    _sun(pen, 790, 150, t)
    _clouds(pen, t, (90, 230, 20))
    _hills(pen)
    _tree(pen, 40, 1.0)
    _tree(pen, 960, 1.1)
    _tree(pen, -300, 0.9)
    _tree(pen, 1300, 1.0)
    # bench
    _rect(pen, 640, GROUND - 120, 860, GROUND - 100, "#c27b47")
    _rect(pen, 640, GROUND - 170, 860, GROUND - 150, "#c27b47")
    for x in (660, 840):
        _rect(pen, x - 7, GROUND - 170, x + 7, GROUND - 2, "#7a4e2a")
    # lamp post
    _rect(pen, -120, GROUND - 420, -108, GROUND, "#3d405b")
    pen.circle((-114, GROUND - 440), 26, fill="#fff3b0", outline=OL, width=OLW)
    _bush(pen, 290)
    _bush(pen, 1150, s=1.1)
    _grass_ground(pen, t)
    _leaves(pen, t)


def street(pen, t):
    _sky(pen, "#8fd3ff", "#eaf7ff")
    _clouds(pen, t, (60, 180))
    cols = ["#f4a261", "#e9c46a", "#7fd1b9", "#e76f51", "#a3c4f3", "#ffb4a2", "#90be6d"]
    for i, (x, w, h) in enumerate(((-420, 260, 560), (-150, 220, 640), (90, 190, 470), (300, 250, 700),
                                   (570, 200, 520), (790, 270, 620), (1080, 220, 540), (1320, 260, 660))):
        top = GROUND - 70 - h
        c = cols[i % len(cols)]
        _rect(pen, x, top, x + w, GROUND - 70, c)
        _rect(pen, x - 8, top - 18, x + w + 8, top, mix(c, "#5a3d2b", 0.35))
        for wy in range(int(top + 40), int(GROUND - 170), 95):
            for wx in range(int(x + 26), int(x + w - 50), 70):
                lit = (wx // 70 + wy // 95 + i) % 4 == 0
                _rect(pen, wx, wy, wx + 38, wy + 50, "#fff3b0" if lit else "#bfe6ff", width=3)
        # striped awning
        for j, ax in enumerate(range(int(x + 10), int(x + w - 10), 30)):
            pen.poly([(ax, GROUND - 170), (ax + 30, GROUND - 170), (ax + 30, GROUND - 140), (ax, GROUND - 140)],
                     fill="#ff4d4d" if j % 2 == 0 else "#ffffff", outline=None)
        pen.poly([(x + 10, GROUND - 170), (x + w - 10, GROUND - 170), (x + w - 10, GROUND - 140), (x + 10, GROUND - 140)],
                 fill=None, outline=OL, width=3)
    _rect(pen, X0, GROUND - 70, X1, GROUND, "#d9d9d9", outline=None)
    for x in range(X0, X1, 120):
        pen.stroke([(x, GROUND - 70), (x - 30, GROUND)], "#bdbdbd", 3)
    pen.poly([(X0, GROUND), (X1, GROUND), (X1, 2600), (X0, 2600)], fill="#5f6370", outline=None)
    for x in range(X0, X1, 220):
        _rect(pen, x, GROUND + 120, x + 110, GROUND + 140, "#ffffff", outline=None)
    pen.stroke([(X0, GROUND), (X1, GROUND)], OL, OLW)
    # traffic light
    _rect(pen, 930, GROUND - 420, 944, GROUND - 70, "#3d405b")
    _rect(pen, 905, GROUND - 560, 970, GROUND - 410, "#2b2d42")
    on = int(t / 1.5) % 3
    for j, c in enumerate(("#ff4d4d", "#ffd23f", "#4cd964")):
        pen.circle((937, GROUND - 530 + j * 45), 17, fill=c if j == on else mix(c, "#2b2d42", 0.7), outline=None)


def beach(pen, t):
    _sky(pen, "#5cc2f2", "#d9f4ff", 820)
    _sun(pen, 800, 140, t, 70)
    _clouds(pen, t, (80, 210), 9)
    _bands(pen, 820, GROUND, "#2aa3d8", "#7fd6f0", 6)
    for i in range(14):
        x = X0 + ((i * 210 + t * 30) % (X1 - X0))
        y = 860 + (i % 4) * 32
        pen.stroke(bez2((x, y), (x + 30, y - 12 + 4 * math.sin(t * 3 + i)), (x + 60, y), 8), "#ffffff", 4)
    for i in range(8):
        if math.sin(t * 5 + i * 2.3) > 0.7:
            x, y = -200 + i * 190, 850 + (i % 3) * 40
            pen.stroke([(x - 10, y), (x + 10, y)], "#ffffff", 3)
            pen.stroke([(x, y - 10), (x, y + 10)], "#ffffff", 3)
    pen.poly([(X0, GROUND - 10)] + [(x, GROUND - 14 + 6 * math.sin(x * 0.02)) for x in range(X0, X1 + 1, 100)] + [(X1, 2600), (X0, 2600)],
             fill="#f6d8a0", outline=OL, width=OLW)
    for i, x in enumerate(range(X0 + 80, X1, 260)):
        pen.ellipse(x, GROUND + 60 + (i % 3) * 30, 14, 9, 20, fill=("#ff9aa2", "#ffffff", "#ffd6a5")[i % 3], outline=OL, width=2)
    # palm
    pen.poly(bez2((90, GROUND), (60, 760), (150, 520), 14) + bez2((168, 520), (82, 760), (118, GROUND), 14),
             fill="#b57a45", outline=OL, width=OLW)
    for a in (-170, -130, -50, -10, -90):
        tip = (159 + math.cos(math.radians(a)) * 190, 520 + math.sin(math.radians(a)) * 60 + 70 + 6 * math.sin(t * 2 + a))
        mid = (159 + math.cos(math.radians(a)) * 100, 470)
        pen.poly(bez2((159, 520), mid, tip, 10) + bez2(tip, (mid[0], mid[1] + 30), (159, 530), 10), fill="#3fae62",
                 outline=OL, width=3)
    for dx in (-18, 12):
        pen.circle((159 + dx, 540), 16, fill="#8b5a2b", outline=OL, width=3)
    # umbrella
    pen.stroke([(820, GROUND + 20), (860, GROUND - 330)], "#8b5a2b", 8)
    for j in range(6):
        a0, a1 = 200 + j * 23.3, 200 + (j + 1) * 23.3
        p0 = (860 + math.cos(math.radians(a0)) * 170, GROUND - 330 - math.sin(math.radians(a0)) * -80)
        p1 = (860 + math.cos(math.radians(a1)) * 170, GROUND - 330 - math.sin(math.radians(a1)) * -80)
        pen.poly([(860, GROUND - 400), p0, p1], fill="#ff4d4d" if j % 2 == 0 else "#ffffff", outline=OL, width=3)


def night(pen, t):
    _sky(pen, "#141a3a", "#3b3f7a")
    for i in range(46):
        x = (i * 137) % 2400 - 700
        y = (i * 71) % 700 - 100
        tw = 0.5 + 0.5 * math.sin(t * 3 + i * 1.7)
        r = 3 + (i % 3) * 1.5
        pen.circle((x, y), r * (0.6 + 0.6 * tw), fill="#fff6c9", outline=None)
    for k, rr in enumerate((140, 110, 88)):
        pen.circle((780, 180), rr, fill=mix("#3b3f7a", "#fff6c9", 0.08 + k * 0.06), outline=None)
    pen.circle((780, 180), 66, fill="#fff3b0", outline="#e8d27a", width=OLW)
    for dx, dy, r in ((-20, -15, 10), (18, 12, 14), (-8, 26, 7)):
        pen.circle((780 + dx, 180 + dy), r, fill="#ecdc96", outline=None)
    for i, (x, w, h) in enumerate(((-500, 240, 420), (-240, 200, 520), (0, 230, 380), (260, 210, 470), (520, 260, 400),
                                   (820, 220, 500), (1080, 250, 430), (1350, 220, 520))):
        _rect(pen, x, GROUND - 40 - h, x + w, GROUND - 40, "#252b55", outline="#1a1f40")
        for wy in range(int(GROUND - h), int(GROUND - 90), 70):
            for wx in range(int(x + 22), int(x + w - 40), 55):
                if (wx * 7 + wy * 3 + i) % 5 < 2:
                    _rect(pen, wx, wy, wx + 26, wy + 34, "#ffd35c", outline=None)
    pen.poly([(X0, GROUND - 40), (X1, GROUND - 40), (X1, 2600), (X0, 2600)], fill="#2e4a3a", outline=None)
    pen.stroke([(X0, GROUND - 4), (X1, GROUND - 4)], "#1f3328", OLW)
    for i in range(5):  # fireflies
        x = -100 + i * 260 + 40 * math.sin(t * 0.9 + i)
        y = GROUND - 180 - 60 * math.sin(t * 1.3 + i * 2)
        pen.circle((x, y), 6 + 2 * math.sin(t * 6 + i), fill="#f9f871", outline=None)


def room(pen, t, bed=False):
    _wall(pen, "#ffe3b3", stripe="#ffd99a")
    _window(pen, 110, 360, 340, 600, t)
    _frame_art(pen, 600, 400, 780, 530)
    _clock(pen, 900, 330, t)
    _wood_floor(pen)
    # rug
    pen.ellipse(500, 950, 330, 55, 0, fill="#ff8fab", outline=OL, width=OLW)
    pen.ellipse(500, 950, 250, 38, 0, fill="#ffc2d1", outline=None)
    if bed:
        _rect(pen, 660, 700, 1080, 860, "#5aa9e6")
        _rect(pen, 640, 640, 670, 860, "#b07a4a")
        _rect(pen, 690, 670, 820, 720, "#ffffff")
        _rect(pen, 820, 700, 1080, 760, "#7fc8f8", width=3)
    else:
        # sofa
        _rect(pen, 650, 700, 1050, 820, "#2ec4b6")
        _rect(pen, 650, 640, 1050, 720, "#28a99e")
        for x in (630, 1050):
            _rect(pen, x - 20, 680, x + 20, 840, "#239188")
    _plant(pen, 40, 860, t)
    # lamp
    _rect(pen, -140, 560, -128, 860, "#3d405b")
    pen.poly([(-190, 560), (-80, 560), (-100, 480), (-170, 480)], fill="#ffd166", outline=OL, width=OLW)


def bedroom(pen, t):
    room(pen, t, bed=True)


def classroom(pen, t):
    _wall(pen, "#d6f0c9")
    _rect(pen, 180, 330, 820, 640, "#2f6b4f", outline="#8b5a2b", width=14)
    for i, (x0, y0, x1) in enumerate(((230, 400, 460), (230, 460, 560), (230, 520, 420))):
        pen.stroke([(x0, y0), (x1, y0 + 4 * math.sin(i))], "#e9f5e1", 5)
    pen.stroke(bez2((600, 560), (650, 420), (720, 560), 14), "#ffe066", 5)
    _rect(pen, 170, 640, 830, 660, "#b07a4a")
    _clock(pen, 930, 320, t)
    for i, (x, c) in enumerate(((-150, "#ff6b6b"), (20, "#4dabf7"))):
        _rect(pen, x, 360, x + 120, 520, c)
        _rect(pen, x + 18, 380, x + 102, 440, "#ffffff", width=2)
    _wood_floor(pen, col="#e0a96d")
    # desk
    _rect(pen, 760, 760, 1060, 790, "#c27b47")
    for x in (780, 1040):
        _rect(pen, x - 8, 790, x + 8, 960, "#7a4e2a")
    _rect(pen, 820, 720, 900, 760, "#ff6b6b", width=3)  # book


def kitchen(pen, t):
    _wall(pen, "#cdeffd")
    for y in range(380, 700, 60):
        for x in range(X0, X1, 60):
            if (x // 60 + y // 60) % 2 == 0:
                _rect(pen, x, y, x + 60, y + 60, "#b5e3f7", outline=None)
    for x in (-120, 80, 280):
        _rect(pen, x, 240, x + 180, 380, "#ffb703")
        pen.circle((x + 150, 310), 7, fill="#7a4e2a", outline=None)
    _window(pen, 520, 280, 700, 450, t, curtain="#ffd166")
    _rect(pen, X0, 700, 690, 860, "#f4a261")
    _rect(pen, X0, 680, 710, 700, "#e9ecef")
    for x in range(-120, 690, 200):
        _rect(pen, x + 10, 720, x + 180, 850, "#f7b27a", width=3)
        pen.circle((x + 160, 785), 7, fill="#7a4e2a", outline=None)
    # pot + steam
    _rect(pen, 300, 610, 420, 680, "#adb5bd")
    _rect(pen, 290, 600, 430, 615, "#868e96")
    for i in range(3):
        k = ((t * 0.8 + i * 0.33) % 1.0)
        x = 330 + i * 30 + 12 * math.sin(k * 8 + i)
        pen.circle((x, 590 - k * 160), 12 + k * 14, fill=(255, 255, 255, int(200 * (1 - k))), outline=None)
    # fridge
    _rect(pen, 760, 440, 920, 860, "#f8f9fa", width=OLW + 1)
    pen.stroke([(760, 610), (920, 610)], OL, OLW)
    _rect(pen, 895, 480, 905, 580, "#adb5bd", width=2)
    for i, c in enumerate(("#ff6b6b", "#4dabf7", "#ffd43b")):
        pen.circle((790 + i * 30, 520 + (i % 2) * 20), 10, fill=c, outline=None)
    _wood_floor(pen, col="#e6b17e")


def bathroom(pen, t):
    _wall(pen, "#c8f3ef")
    for y in range(300, 860, 70):
        pen.stroke([(X0, y), (X1, y)], "#a6e3dc", 3)
    for x in range(X0, X1, 70):
        pen.stroke([(x, 300), (x, 860)], "#a6e3dc", 3)
    pen.ellipse(500, 470, 120, 140, 0, fill="#e7f7ff", outline="#9aa5b1", width=OLW + 4)
    pen.ellipse(470, 430, 30, 60, 20, fill="#ffffff", outline=None)
    _rect(pen, 400, 650, 600, 700, "#ffffff")
    _rect(pen, 470, 700, 530, 860, "#e9ecef")
    _rect(pen, 760, 420, 780, 700, "#adb5bd")
    _rect(pen, 700, 440, 840, 620, "#ff8fab")
    for i in range(6):
        k = ((t * 0.25 + i * 0.17) % 1.0)
        x = 100 + i * 150 + 30 * math.sin(k * 9 + i)
        y = 860 - k * 700
        pen.circle((x, y), 14 + (i % 3) * 5, fill=(255, 255, 255, 90), outline=(120, 200, 230, 200), width=3)
    pen.poly([(X0, 860), (X1, 860), (X1, 2600), (X0, 2600)], fill="#ffffff", outline=None)
    for y in range(860, 1500, 70):
        for x in range(X0, X1, 70):
            if (x // 70 + y // 70) % 2 == 0:
                _rect(pen, x, y, x + 70, y + 70, "#d0ebff", outline=None)
    pen.stroke([(X0, 860), (X1, 860)], OL, OLW)


def office(pen, t):
    _wall(pen, "#e3ecf7")
    _rect(pen, 60, 300, 460, 620, "#9ad0f5", width=OLW + 2)
    for i, (x, h) in enumerate(((80, 160), (150, 230), (230, 120), (300, 260), (380, 180))):
        _rect(pen, x, 620 - h, x + 60, 620, ("#6c8ebf", "#8aa9d6", "#5b7db1")[i % 3], width=2)
    pen.stroke([(260, 300), (260, 620)], "#ffffff", 8)
    _rect(pen, 560, 330, 760, 480, "#ffffff")
    for i, h in enumerate((40, 80, 60, 110)):
        _rect(pen, 590 + i * 40, 460 - h, 615 + i * 40, 460, ("#4dabf7", "#ff6b6b", "#51cf66", "#fcc419")[i], width=2)
    _clock(pen, 900, 340, t)
    _wood_floor(pen, col="#b8c4d6")
    _rect(pen, 600, 700, 1000, 725, "#8d6e63")
    for x in (620, 980):
        _rect(pen, x - 8, 725, x + 8, 860, "#5d4037")
    _rect(pen, 700, 590, 860, 690, "#343a40")
    glow = 0.5 + 0.5 * math.sin(t * 2)
    _rect(pen, 712, 602, 848, 678, mix("#74c0fc", "#a5d8ff", glow), width=2)
    _rect(pen, 770, 690, 790, 700, "#343a40")
    _plant(pen, -60, 860, t)
    # water cooler
    _rect(pen, 1100, 640, 1180, 860, "#dee2e6")
    pen.ellipse(1140, 600, 45, 55, 0, fill="#a5d8ff", outline=OL, width=OLW)


def plain(pen, t):
    _bands(pen, Y_TOP, GROUND, "#fff3c4", "#fff9e6", 8)
    pen.poly([(X0, GROUND - 4), (X1, GROUND - 4), (X1, 2600), (X0, 2600)], fill="#ffe8a8", outline=None)
    pen.stroke([(X0, GROUND - 4), (X1, GROUND - 4)], OL, OLW * 0.8)


SETTINGS = {
    "plain": plain, "room": room, "park": park, "street": street, "classroom": classroom, "kitchen": kitchen,
    "bathroom": bathroom, "beach": beach, "office": office, "night": night, "bedroom": bedroom,
}


def draw_vivid(pen, name, t=0.0):
    fn = SETTINGS.get(name)
    if fn:
        fn(pen, t)
