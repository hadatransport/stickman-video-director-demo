#!/usr/bin/env python3
"""Print every name the story JSON accepts, or render visual reference sheets.

    python3 catalog.py            # list presets, poses, expressions, props, fx, sfx, vocals, moods, settings
    python3 catalog.py --images   # write PNG sheets into ../assets/catalog/
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from doodle.audio import MOODS, SFX, VOCALS  # noqa: E402
from doodle.character import EXPR, POSES, PRESETS, Character, cycle_pose  # noqa: E402
from doodle.fx import DEFAULT_DUR  # noqa: E402
from doodle.props import DRAW  # noqa: E402
from doodle.settings import SETTINGS  # noqa: E402


def listing():
    groups = [
        ("presets (cast)", sorted(PRESETS)),
        ("poses", sorted(POSES)),
        ("expressions", sorted(EXPR)),
        ("props", sorted(DRAW)),
        ("fx", sorted(DEFAULT_DUR)),
        ("sfx", sorted(SFX)),
        ("vocals (beat.vocal or sfx)", sorted(VOCALS)),
        ("music moods", sorted(MOODS)),
        ("settings", sorted(SETTINGS)),
        ("camera frames", ["wide", "full", "medium", "close", "xclose"]),
        ("hair", ["none", "tuft", "spiky", "sidepart", "bowl", "long", "bun", "pigtails", "curly", "cap", "bald_ring", "wrap", "mohawk"]),
        ("bottom", ["shorts", "pants", "skirt", "dress", "diaper", "none"]),
    ]
    for name, items in groups:
        print(f"{name} ({len(items)}): {', '.join(items)}")


def sheet(items, draw_fn, path, cols=8, cell=(220, 330), label=True):
    from PIL import Image, ImageDraw
    from doodle.draw import M, Pen
    from doodle.fonts import font
    rows = (len(items) + cols - 1) // cols
    W, H = cols * cell[0], rows * cell[1]
    img = Image.new("RGB", (W * 2, H * 2), (246, 243, 216))
    pen = Pen(img, M.S(2))
    for i, it in enumerate(items):
        x, y = (i % cols) * cell[0], (i // cols) * cell[1]
        draw_fn(pen, it, x + cell[0] / 2, y + cell[1] - 40)
    img = img.resize((W, H), Image.LANCZOS)
    d = ImageDraw.Draw(img)
    if label:
        f = font("bold", 18)
        for i, it in enumerate(items):
            x, y = (i % cols) * cell[0], (i // cols) * cell[1]
            d.text((x + cell[0] / 2, y + cell[1] - 16), str(it), font=f, fill=(40, 36, 30), anchor="mm")
    img.save(path)
    print("wrote", path)


def images():
    from doodle.draw import M
    from doodle.props import draw_prop
    out = os.path.join(os.path.dirname(HERE), "assets", "catalog")
    os.makedirs(out, exist_ok=True)

    def char(pen, preset, pose, expr, x, y, k=0.62, face=1):
        c = Character(preset, {"preset": preset})
        p = dict(POSES[pose])
        if "cycle" in p:
            base = dict(POSES["stand"])
            base.update({kk: v for kk, v in p.items() if kk != "cycle"})
            p = cycle_pose(p["cycle"], 1.1, base)
        lay = c.layout(p, front=face == 0)
        rot = lay["pose"].get("rot", 0)
        down = min(1, abs(rot) / 90) * (c.s["leg"] - 0.5 * c.s["hw"])
        hip = -c.s["leg"]
        pen.push(M.T(x, y + down * k) @ M.S(k) @ M.T(0, hip) @ M.R(rot) @ M.T(0, -hip) @ M.S(face or 1, 1))
        c.draw(pen, lay, {"expr": expr, "face": face, "time": 0.4})
        pen.pop()

    sheet(sorted(PRESETS), lambda p, it, x, y: char(p, it, "stand", "happy", x, y, 0.62), os.path.join(out, "presets.png"))
    sheet(sorted(POSES), lambda p, it, x, y: char(p, "adult", it, "neutral", x, y, 0.55), os.path.join(out, "poses.png"))
    sheet(sorted(EXPR), lambda p, it, x, y: char(p, "adult", "stand", it, x, y + 120, 1.0), os.path.join(out, "expressions.png"),
          cell=(200, 250))
    sheet(sorted(DRAW), lambda p, it, x, y: draw_prop(p, it, x, y, 0.75 if it not in ("bed", "sofa", "door", "fridge", "table", "tv") else 0.42, 0, 0.3),
          os.path.join(out, "props.png"), cell=(200, 230))


if __name__ == "__main__":
    if "--images" in sys.argv:
        images()
    else:
        listing()
