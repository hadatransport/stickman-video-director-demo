"""Low-level drawing helpers on top of Pillow.

Everything is drawn into a supersampled RGBA canvas. A ``Pen`` keeps an affine
matrix stack so characters/props can be authored in their own local units and
placed anywhere in the world; the camera matrix sits at the bottom of the stack.
"""
from __future__ import annotations

import math
from typing import Iterable, List, Sequence, Tuple

from PIL import Image, ImageDraw

Pt = Tuple[float, float]

INK = (24, 22, 20, 255)


# --------------------------------------------------------------------------- math
def lerp(a, b, t):
    return a + (b - a) * t


def clamp(x, lo=0.0, hi=1.0):
    return lo if x < lo else hi if x > hi else x


def ease_in_out(t):
    t = clamp(t)
    return t * t * (3 - 2 * t)


def ease_out(t):
    t = clamp(t)
    return 1 - (1 - t) ** 3


def ease_in(t):
    t = clamp(t)
    return t ** 3


def ease_out_back(t, s=1.9):
    t = clamp(t) - 1
    return t * t * ((s + 1) * t + s) + 1


def ease_out_elastic(t):
    t = clamp(t)
    if t in (0, 1):
        return t
    return 2 ** (-10 * t) * math.sin((t * 10 - 0.75) * (2 * math.pi / 3)) + 1


EASES = {
    "linear": lambda t: clamp(t),
    "inout": ease_in_out,
    "out": ease_out,
    "in": ease_in,
    "back": ease_out_back,
    "elastic": ease_out_elastic,
}


def hexc(c, a=255):
    """'#rrggbb' / (r,g,b) / (r,g,b,a) -> RGBA tuple."""
    if c is None:
        return None
    if isinstance(c, str):
        c = c.lstrip("#")
        if len(c) == 3:
            c = "".join(ch * 2 for ch in c)
        r, g, b = int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)
        return (r, g, b, a)
    if len(c) == 3:
        return (c[0], c[1], c[2], a)
    return tuple(c)


def shade(c, k):
    """Multiply rgb by k (k<1 darker, >1 lighter)."""
    c = hexc(c)
    return tuple(int(clamp(v * k, 0, 255)) for v in c[:3]) + (c[3],)


def mix(c1, c2, t):
    c1, c2 = hexc(c1), hexc(c2)
    return tuple(int(lerp(a, b, t)) for a, b in zip(c1, c2))


def with_alpha(c, a):
    c = hexc(c)
    return (c[0], c[1], c[2], int(c[3] * a))


# ------------------------------------------------------------------- affine 2x3
class M:
    __slots__ = ("a", "b", "c", "d", "e", "f")

    def __init__(self, a=1.0, b=0.0, c=0.0, d=0.0, e=1.0, f=0.0):
        self.a, self.b, self.c, self.d, self.e, self.f = a, b, c, d, e, f

    def __matmul__(self, o: "M") -> "M":  # self ∘ o (apply o first)
        return M(
            self.a * o.a + self.b * o.d,
            self.a * o.b + self.b * o.e,
            self.a * o.c + self.b * o.f + self.c,
            self.d * o.a + self.e * o.d,
            self.d * o.b + self.e * o.e,
            self.d * o.c + self.e * o.f + self.f,
        )

    def apply(self, p: Pt) -> Pt:
        x, y = p
        return (self.a * x + self.b * y + self.c, self.d * x + self.e * y + self.f)

    @property
    def scale(self) -> float:
        return math.sqrt(abs(self.a * self.e - self.b * self.d))

    @staticmethod
    def T(x, y):
        return M(1, 0, x, 0, 1, y)

    @staticmethod
    def S(sx, sy=None):
        return M(sx, 0, 0, 0, sx if sy is None else sy, 0)

    @staticmethod
    def R(deg):
        r = math.radians(deg)
        c, s = math.cos(r), math.sin(r)
        return M(c, -s, 0, s, c, 0)


# ------------------------------------------------------------------ geometry
def bez2(p0, p1, p2, n=18) -> List[Pt]:
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                    u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1]))
    return out


def bez3(p0, p1, p2, p3, n=24) -> List[Pt]:
    out = []
    for i in range(n + 1):
        t = i / n
        u = 1 - t
        out.append((u ** 3 * p0[0] + 3 * u * u * t * p1[0] + 3 * u * t * t * p2[0] + t ** 3 * p3[0],
                    u ** 3 * p0[1] + 3 * u * u * t * p1[1] + 3 * u * t * t * p2[1] + t ** 3 * p3[1]))
    return out


def through(p0, mid, p2, n=18) -> List[Pt]:
    """Quadratic curve that passes through ``mid`` at t=.5."""
    c = (2 * mid[0] - (p0[0] + p2[0]) / 2, 2 * mid[1] - (p0[1] + p2[1]) / 2)
    return bez2(p0, c, p2, n)


def ellipse_pts(cx, cy, rx, ry, rot=0.0, n=48, a0=0.0, a1=360.0) -> List[Pt]:
    r = math.radians(rot)
    cr, sr = math.cos(r), math.sin(r)
    pts = []
    for i in range(n + 1):
        a = math.radians(a0 + (a1 - a0) * i / n)
        x, y = rx * math.cos(a), ry * math.sin(a)
        pts.append((cx + x * cr - y * sr, cy + x * sr + y * cr))
    return pts


def superellipse(cx, cy, rx, ry, p=3.0, n=64, top_squash=1.0) -> List[Pt]:
    pts = []
    for i in range(n):
        a = 2 * math.pi * i / n
        c, s = math.cos(a), math.sin(a)
        x = rx * math.copysign(abs(c) ** (2 / p), c)
        y = ry * math.copysign(abs(s) ** (2 / p), s)
        if y < 0:
            y *= top_squash
        pts.append((cx + x, cy + y))
    return pts


def smooth_closed(pts: Sequence[Pt], n=8) -> List[Pt]:
    """Chaikin-ish smoothing via midpoint quadratic curves (closed)."""
    out = []
    L = len(pts)
    for i in range(L):
        p0 = pts[i - 1]
        p1 = pts[i]
        p2 = pts[(i + 1) % L]
        a = ((p0[0] + p1[0]) / 2, (p0[1] + p1[1]) / 2)
        b = ((p1[0] + p2[0]) / 2, (p1[1] + p2[1]) / 2)
        out.extend(bez2(a, p1, b, n)[:-1])
    return out


def rot_pt(p, deg, o=(0, 0)):
    r = math.radians(deg)
    c, s = math.cos(r), math.sin(r)
    x, y = p[0] - o[0], p[1] - o[1]
    return (o[0] + x * c - y * s, o[1] + x * s + y * c)


def dist(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])


def ik2(root: Pt, target: Pt, l1: float, l2: float, bend: float = 1.0) -> Tuple[Pt, Pt]:
    """Two-bone IK. Returns (joint, end). bend=+1/-1 chooses the elbow side."""
    dx, dy = target[0] - root[0], target[1] - root[1]
    d = math.hypot(dx, dy)
    if d < 1e-6:
        return (root[0], root[1] + l1), root
    reach = l1 + l2
    if d >= reach * 0.999:
        ux, uy = dx / d, dy / d
        # slight rubbery bow even when straight
        j = (root[0] + ux * l1, root[1] + uy * l1)
        e = (root[0] + ux * reach * 0.999, root[1] + uy * reach * 0.999)
        return j, e
    a = (l1 * l1 - l2 * l2 + d * d) / (2 * d)
    h = math.sqrt(max(l1 * l1 - a * a, 0))
    ux, uy = dx / d, dy / d
    px, py = root[0] + ux * a, root[1] + uy * a
    j = (px - uy * h * bend, py + ux * h * bend)
    return j, target


# ------------------------------------------------------------------------ pen
class Pen:
    """Draw in local units through an affine stack onto an RGBA image."""

    def __init__(self, img: Image.Image, base: M):
        self.img = img
        self.d = ImageDraw.Draw(img, "RGBA")
        self.stack = [base]
        self.alpha = 1.0

    # matrix
    @property
    def m(self) -> M:
        return self.stack[-1]

    def push(self, mat: M):
        self.stack.append(self.m @ mat)

    def pop(self):
        self.stack.pop()

    def tx(self, pts: Iterable[Pt]) -> List[Pt]:
        m = self.m
        return [m.apply(p) for p in pts]

    def px(self, w: float) -> float:
        return w * self.m.scale

    def col(self, c):
        c = hexc(c)
        if c is None:
            return None
        if self.alpha >= 0.999:
            return c
        return (c[0], c[1], c[2], int(c[3] * self.alpha))

    # primitives (all coordinates local)
    def poly(self, pts, fill=None, outline=INK, width=6.0):
        sp = self.tx(pts)
        if len(sp) < 3:
            return
        if fill is not None:
            self.d.polygon(sp, fill=self.col(fill))
        if outline is not None and width > 0:
            self._line(sp + [sp[0], sp[1]], self.col(outline), self.px(width))

    def stroke(self, pts, color=INK, width=6.0, caps=True):
        sp = self.tx(pts)
        if len(sp) < 2:
            return
        w = self.px(width)
        c = self.col(color)
        self._line(sp, c, w)
        if caps and w > 2:
            r = w / 2
            for p in (sp[0], sp[-1]):
                self.d.ellipse((p[0] - r, p[1] - r, p[0] + r, p[1] + r), fill=c)

    def _line(self, sp, c, w):
        wi = max(1, int(round(w)))
        self.d.line(sp, fill=c, width=wi, joint="curve")

    def taper(self, pts, w0, w1, color=INK, outline=None, owidth=0.0):
        """Variable-width stroke built as a filled polygon."""
        if len(pts) < 2:
            return
        left, right = [], []
        n = len(pts)
        for i, p in enumerate(pts):
            a = pts[max(i - 1, 0)]
            b = pts[min(i + 1, n - 1)]
            dx, dy = b[0] - a[0], b[1] - a[1]
            L = math.hypot(dx, dy) or 1.0
            nx, ny = -dy / L, dx / L
            w = lerp(w0, w1, i / (n - 1)) / 2
            left.append((p[0] + nx * w, p[1] + ny * w))
            right.append((p[0] - nx * w, p[1] - ny * w))
        poly = left + right[::-1]
        if outline is not None and owidth > 0:
            # draw outline as a slightly fatter version first
            self.taper(pts, w0 + owidth * 2, w1 + owidth * 2, outline)
        self.poly(poly, fill=color, outline=None)
        self.circle(pts[0], w0 / 2, fill=color, outline=None)
        self.circle(pts[-1], w1 / 2, fill=color, outline=None)

    def circle(self, c, r, fill=None, outline=INK, width=6.0):
        self.ellipse(c[0], c[1], r, r, 0, fill, outline, width)

    def ellipse(self, cx, cy, rx, ry, rot=0.0, fill=None, outline=INK, width=6.0, n=None):
        if n is None:
            n = max(20, min(72, int(self.px(max(rx, ry)) / 2)))
        pts = ellipse_pts(cx, cy, rx, ry, rot, n)[:-1]
        self.poly(pts, fill, outline, width)

    def arc(self, cx, cy, rx, ry, a0, a1, color=INK, width=6.0, rot=0.0):
        pts = ellipse_pts(cx, cy, rx, ry, rot, 28, a0, a1)
        self.stroke(pts, color, width)

    def text(self, xy, s, font, fill=INK, anchor="mm", stroke=0, stroke_fill=None):
        p = self.m.apply(xy)
        self.d.text(p, s, font=font, fill=self.col(fill), anchor=anchor,
                    stroke_width=int(stroke), stroke_fill=self.col(stroke_fill) if stroke_fill else None)


def new_layer(size):
    return Image.new("RGBA", size, (0, 0, 0, 0))


def composite(base: Image.Image, layer: Image.Image, opacity: float = 1.0):
    a = layer.getchannel("A")
    if opacity < 0.999:
        a = a.point(lambda v: int(v * opacity))
    base.paste(layer.convert("RGB"), (0, 0), a)


def shash(s) -> int:
    """Stable (process independent) small hash."""
    import zlib
    return zlib.crc32(str(s).encode("utf-8")) & 0xFFFF
