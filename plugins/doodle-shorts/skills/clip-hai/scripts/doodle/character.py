"""Doodle character rig: bean-head stick people with noodle limbs.

Local space: origin = point on the ground between the feet, y points DOWN,
the character faces +x. ``face=-1`` mirrors, ``face=0`` is a front view.
Poses are authored in normalised units (arm length / leg length) so they work
for every body preset; hand targets may also be anchors such as "mouth".
"""
from __future__ import annotations

import math
import random
from copy import deepcopy

from .draw import (INK, M, Pen, bez2, shash, clamp, ease_in_out, ellipse_pts, hexc, ik2,
                   lerp, mix, rot_pt, shade, superellipse, through, with_alpha)

# ----------------------------------------------------------------- palette
SKIN = "#d2cdb6"
EYE = "#f7eec3"
MOUTH_IN = "#6b2424"
TONGUE = "#e07f7a"
TEETH = "#fbf8ee"
FOOT = "#c9c4ab"
TEAR = "#8fc8ef"
BLUSH = "#f08c84"

BASE = dict(
    leg=150, torso=122, ua=60, fa=58, hw=118, hh=150, head_p=3.3, chin=0.07,
    body_w=(30, 21), skin=SKIN, hair="none", hair_color="#4a3b30",
    shirt=None, bottom="shorts", bottom_color="#a9bba6", eye_scale=1.0,
    nose="round", nose_scale=1.0, mustache=False, beard=False, wrinkles=False,
    lashes=False, glasses=False, brows="normal", voice=1.0, lean=0.0,
    foot=FOOT, accessory=None, line=6.0, pattern="none", pattern_color="#ffffff", cheeks=False,
)

PRESETS = {
    "adult": {},
    "man": {"hair": "sidepart"},
    "kid": dict(leg=92, torso=74, ua=42, fa=42, hw=116, hh=124, head_p=2.6, chin=0.03,
                body_w=(26, 18), hair="tuft", eye_scale=1.18, nose_scale=0.8, voice=1.75),
    "girl": dict(leg=92, torso=74, ua=42, fa=42, hw=116, hh=124, head_p=2.6, chin=0.03,
                 body_w=(26, 18), hair="pigtails", hair_color="#3d2f27", eye_scale=1.18,
                 nose_scale=0.75, lashes=True, bottom="skirt", bottom_color="#e3a7a0", voice=1.95),
    "baby": dict(leg=55, torso=48, ua=30, fa=28, hw=104, hh=104, head_p=2.3, chin=0.0,
                 body_w=(26, 18), hair="tuft", eye_scale=1.25, nose_scale=0.65, voice=2.2,
                 bottom="diaper", bottom_color="#f4f1e6"),
    "elder": dict(hair="wrap", hair_color="#dad6c3", mustache=True, wrinkles=True, lean=6,
                  brows="bushy", voice=0.82, hh=152),
    "grandpa": dict(hair="bald_ring", hair_color="#e9e6da", mustache=True, wrinkles=True, lean=8,
                    brows="bushy", glasses=True, voice=0.78, shirt="#c9d3b8", bottom="pants",
                    bottom_color="#8a8270"),
    "woman": dict(leg=140, torso=112, hair="long", hair_color="#3d2f27", lashes=True,
                  bottom="skirt", bottom_color="#d99f98", voice=1.5, nose_scale=0.8, hh=144),
    "mom": dict(leg=140, torso=112, hair="bun", hair_color="#3a2c24", lashes=True,
                shirt="#e4b9a8", bottom="pants", bottom_color="#7d8aa0", voice=1.45, nose_scale=0.8, hh=144),
    "dad": dict(hair="sidepart", hair_color="#2f2721", mustache=True, shirt="#a8bccf",
                bottom="pants", bottom_color="#6d6f78", voice=0.9),
    "grandma": dict(leg=135, torso=108, hair="bun", hair_color="#d8d6d0", lashes=True, glasses=True,
                    wrinkles=True, lean=8, shirt="#b9a6c9", bottom="skirt", bottom_color="#8e7c9c",
                    voice=1.25, nose_scale=0.85, hh=142),
    "teacher": dict(leg=140, torso=112, hair="bun", hair_color="#2e2420", lashes=True, glasses=True,
                    shirt="#f1efe6", bottom="skirt", bottom_color="#5d6b80", voice=1.4, hh=144),
    "chubby": dict(body_w=(66, 40), torso=118, hair="spiky", voice=0.8, hw=126),
    "tall": dict(leg=176, torso=140, ua=68, fa=66, hh=158, voice=0.9),
    "boss": dict(hair="sidepart", hair_color="#2b2522", shirt="#5c6b80", bottom="pants",
                 bottom_color="#3e4552", accessory="tie", voice=0.75, body_w=(46, 28)),
    "cool": dict(hair="spiky", hair_color="#2b2522", accessory="sunglasses", voice=1.0),
}

# ------------------------------------------------------------- expressions
#   eyes, pupils, brows, mouth, extras
EXPR = {
    "neutral":     ("open", "normal", "neutral", "smile_small", []),
    "happy":       ("open", "normal", "raised", "smile", []),
    "laugh":       ("closed_happy", "none", "raised", "laugh", ["tears"]),
    "grin":        ("open", "normal", "raised", "grin", []),
    "shock":       ("wide", "small", "raised", "o", []),
    "surprised":   ("wide", "normal", "raised", "o", []),
    "scream":      ("wide", "small", "raised", "scream", ["sweat"]),
    "scared":      ("wide", "small", "worried", "teeth", ["sweat", "pale"]),
    "angry":       ("angry", "normal", "angry", "frown", []),
    "rage":        ("angry", "small", "angry", "scream", ["vein", "red"]),
    "sad":         ("sad", "normal", "worried", "frown", []),
    "cry":         ("closed", "none", "worried", "sad_open", ["stream_tears"]),
    "disgust":     ("squint", "normal", "angry", "wavy", ["green"]),
    "gross":       ("squint", "normal", "worried", "tongue", ["green", "sweat"]),
    "smug":        ("half", "normal", "one_up", "smirk", []),
    "confused":    ("open", "normal", "one_up", "wavy", []),
    "sleepy":      ("half", "normal", "neutral", "flat", []),
    "dizzy":       ("dizzy", "none", "worried", "wavy", []),
    "love":        ("hearts", "none", "raised", "smile", ["blush"]),
    "worried":     ("open", "normal", "worried", "wavy", ["sweat"]),
    "evil":        ("half", "normal", "angry", "grin", []),
    "embarrassed": ("half", "normal", "worried", "wavy", ["blush", "sweat"]),
    "pain":        ("pain", "none", "angry", "teeth", []),
    "determined":  ("angry", "normal", "angry", "flat", []),
    "proud":       ("closed_happy", "none", "raised", "smile", []),
    "wink":        ("wink", "normal", "raised", "grin", []),
    "panic":       ("wide", "small", "worried", "scream", ["sweat", "pale"]),
    "blank":       ("tiny", "none", "none", "flat", []),
    "puke":        ("squint", "normal", "worried", "puff", ["green", "sweat"]),
    "starstruck":  ("stars", "none", "raised", "laugh", []),
    "cheeky":      ("open", "normal", "one_up", "tongue", []),
}

# ------------------------------------------------------------------- poses
# hf/hb: front/back hand target, (x, y) in arm-length units relative to the
#   shoulder, or (anchor, dx, dy). ff/fb: feet, leg-length units from origin.
# lean: torso degrees (+forward), tilt: head degrees (+looks down/forward),
# drop: hip drop in leg units, lift: whole body raise in leg units,
# rot: whole-body rotation about the hips (deg), bf/bb elbow side.
P = dict
POSES = {
    "stand":       P(hf=(0.14, 0.92), hb=(-0.12, 0.92), ff=(0.1, 0), fb=(-0.1, 0)),
    "idle":        P(hf=(0.2, 0.9), hb=(-0.1, 0.93), ff=(0.12, 0), fb=(-0.12, 0), tilt=-3),
    "point":       P(hf=(0.98, 0.02), hb=(-0.1, 0.9), ff=(0.15, 0), fb=(-0.12, 0), lean=4),
    "point_up":    P(hf=(-0.04, -0.98), hb=(-0.1, 0.9), ff=(0.1, 0), fb=(-0.12, 0), tilt=-12),
    "point_laugh": P(hf=(0.95, 0.12), hb=("belly", 0.05, 0), ff=(0.15, 0), fb=(-0.15, 0), lean=12, tilt=-14),
    "laugh":       P(hf=("belly", 0.12, 0), hb=("belly", -0.05, 0.05), ff=(0.15, 0), fb=(-0.15, 0), lean=22, tilt=-6),
    "laugh_back":  P(hf=("belly", 0.12, 0), hb=("belly", 0.0, 0.08), ff=(0.15, 0), fb=(-0.15, 0), lean=-14, tilt=-22),
    "hands_up":    P(hf=(0.62, -0.62), hb=(-0.45, -0.66), ff=(0.12, 0), fb=(-0.14, 0), tilt=-4, bf=-1, bb=1),
    "cheer":       P(hf=(-0.02, -0.98), hb=(-0.4, -0.88), ff=(0.12, 0), fb=(-0.14, 0), tilt=-10, bf=-1, bb=1),
    "hold_out":    P(hf=(0.88, 0.32), hb=(-0.08, 0.9), ff=(0.15, 0), fb=(-0.12, 0), lean=6),
    "hold_up":     P(hf=(-0.04, -0.98), hb=(-0.1, 0.9), ff=(0.12, 0), fb=(-0.12, 0), tilt=-10, bf=-1),
    "carry":       P(hf=(0.72, 0.42), hb=(0.62, 0.48), ff=(0.15, 0), fb=(-0.12, 0), lean=-4),
    "cover_mouth": P(hf=("mouth", 0.18, 0.0), hb=(-0.1, 0.9), ff=(0.1, 0), fb=(-0.1, 0), lean=-3, tilt=4),
    "facepalm":    P(hf=("eyes", 0.12, 0.0), hb=(-0.1, 0.9), ff=(0.1, 0), fb=(-0.1, 0), lean=8, tilt=16),
    "think":       P(hf=("chin", 0.12, 0.08), hb=(0.25, 0.55), ff=(0.1, 0), fb=(-0.1, 0), tilt=-10),
    "shrug":       P(hf=(0.55, -0.12), hb=(-0.5, -0.12), ff=(0.12, 0), fb=(-0.12, 0), tilt=10, bf=1, bb=-1),
    "cry":         P(hf=("eyes", 0.2, 0.02), hb=("eyes", 0.05, 0.05), ff=(0.08, 0), fb=(-0.08, 0), lean=8, tilt=10),
    "wave":        P(hf=(0.36, -0.82), hb=(-0.1, 0.9), ff=(0.1, 0), fb=(-0.1, 0), bf=-1, cycle="wave"),
    "phone":       P(hf=("ear", 0.1, 0.05), hb=(-0.1, 0.9), ff=(0.1, 0), fb=(-0.1, 0), tilt=6),
    "eat":         P(hf=("mouth", 0.2, 0.05), hb=(0.25, 0.6), ff=(0.1, 0), fb=(-0.1, 0)),
    "crouch":      P(hf=(0.45, 0.6), hb=(0.35, 0.65), ff=(0.25, 0), fb=(-0.1, 0), lean=28, drop=0.35, tilt=-12),
    "cower":       P(hf=("face", 0.32, 0.05), hb=("face", 0.25, 0.12), ff=(0.18, 0), fb=(-0.12, 0), lean=12, drop=0.28, tilt=12),
    "sit_ground":  P(hf=(0.3, 0.75), hb=(-0.35, 0.8), ff=(0.95, 0), fb=(0.8, 0), lean=-6, drop=0.97),
    "sit_chair":   P(hf=(0.45, 0.6), hb=(0.35, 0.65), ff=(0.55, 0), fb=(0.45, 0), drop=0.42),
    "slip":        P(hf=(0.45, -0.75), hb=(-0.65, -0.35), ff=(0.95, -0.85), fb=(0.5, -0.45), lean=-55, lift=0.35, tilt=-18, bf=-1),
    "fall_fwd":    P(hf=(0.9, -0.2), hb=(0.7, -0.4), ff=(-0.6, -0.5), fb=(-0.85, -0.3), lean=70, lift=0.25, tilt=-25),
    "jump":        P(hf=(-0.02, -0.95), hb=(-0.4, -0.8), ff=(0.25, -0.38), fb=(-0.12, -0.3), lift=0.0, tilt=-8, bf=-1, bb=1),
    "kick":        P(hf=(0.3, 0.2), hb=(-0.6, 0.0), ff=(0.98, -0.65), fb=(-0.05, 0), lean=-18),
    "throw_windup": P(hf=(-0.7, -0.55), hb=(0.55, 0.15), ff=(0.25, 0), fb=(-0.25, 0), lean=-12, tilt=-6, bf=1),
    "throw":       P(hf=(0.98, -0.15), hb=(-0.45, 0.4), ff=(0.35, 0), fb=(-0.3, 0), lean=20, tilt=6),
    "push":        P(hf=(0.95, 0.12), hb=(0.9, 0.18), ff=(0.2, 0), fb=(-0.45, 0), lean=22),
    "pick_up":     P(hf=("ground", 0.55, -0.05), hb=(0.2, 0.9), ff=(0.25, 0), fb=(-0.15, 0), lean=55, drop=0.25, tilt=10),
    "bow":         P(hf=(0.15, 0.95), hb=(0.0, 0.95), ff=(0.1, 0), fb=(-0.1, 0), lean=48, tilt=10),
    "hug":         P(hf=(0.62, 0.3), hb=(0.55, 0.26), ff=(0.12, 0), fb=(-0.1, 0), lean=8),
    "peek":        P(hf=(0.3, 0.7), hb=(0.1, 0.85), ff=(0.2, 0), fb=(-0.1, 0), lean=26, tilt=-10),
    "stunned":     P(hf=(0.18, 1.0), hb=(-0.05, 1.0), ff=(0.08, 0), fb=(-0.08, 0), lean=-6, tilt=4),
    "flex":        P(hf=(0.45, -0.55), hb=(-0.45, -0.55), ff=(0.15, 0), fb=(-0.15, 0), tilt=-6, bf=1, bb=-1),
    "slap":        P(hf=(1.0, -0.05), hb=(-0.3, 0.6), ff=(0.3, 0), fb=(-0.25, 0), lean=15),
    "hands_hips":  P(hf=("hip", 0.18, 0), hb=("hip", -0.2, 0), ff=(0.14, 0), fb=(-0.14, 0), tilt=-6, bf=1, bb=1),
    "lie":         P(hf=(0.5, -0.4), hb=(-0.5, -0.4), ff=(0.12, 0), fb=(-0.12, 0), rot=-90, lift_head=0.48),
    "lie_front":   P(hf=(0.8, 0.0), hb=(0.7, 0.1), ff=(0.12, 0), fb=(-0.12, 0), rot=90, lift_head=0.48),
    "faint":       P(hf=(0.6, -0.1), hb=(-0.6, -0.1), ff=(0.2, 0), fb=(-0.2, 0), rot=-90, lift_head=0.48),
    "sneak":       P(hf=(0.42, 0.12), hb=(0.32, 0.2), ff=(0.15, 0), fb=(-0.15, 0), lean=14, drop=0.08, cycle="sneak"),
    "walk":        P(lean=4, cycle="walk"),
    "run":         P(lean=16, cycle="run", tilt=-4),
    "panic_run":   P(lean=8, cycle="panic", tilt=-8),
    "dance":       P(cycle="dance"),
    "stomp":       P(hf=(0.12, 0.95), hb=(-0.12, 0.95), lean=6, cycle="stomp"),
    "flail":       P(cycle="flail", tilt=-6),
    "tremble":     P(hf=("face", 0.28, 0.1), hb=("face", 0.2, 0.15), ff=(0.08, 0), fb=(-0.08, 0), lean=-4, drop=0.05, cycle="tremble"),
    "laughing":    P(hf=("belly", 0.12, 0), hb=("belly", -0.05, 0.05), ff=(0.15, 0), fb=(-0.15, 0), lean=20, cycle="laughing"),
}


def cycle_pose(name, ph, base):
    """Return a pose dict for animated cycles. ``ph`` in radians."""
    s, c = math.sin(ph), math.cos(ph)
    p = dict(base)
    if name == "walk":
        p.update(hf=(0.1 - 0.28 * s, 0.9), hb=(0.1 + 0.28 * s, 0.9),
                 ff=(0.3 * s, -max(0, c) * 0.1), fb=(-0.3 * s, -max(0, -c) * 0.1),
                 bob=abs(s) * 0.025)
    elif name == "run":
        p.update(hf=(0.25 - 0.45 * s, 0.4 - 0.25 * abs(s)), hb=(0.25 + 0.45 * s, 0.4 - 0.25 * abs(s)),
                 ff=(0.5 * s + 0.1, -max(0, c) * 0.35), fb=(-0.5 * s + 0.1, -max(0, -c) * 0.35),
                 bob=abs(s) * 0.07, bf=1, bb=1)
    elif name == "panic":
        p.update(hf=(0.3 + 0.2 * s, -0.75), hb=(-0.3 - 0.2 * s, -0.7),
                 ff=(0.45 * s, -max(0, c) * 0.3), fb=(-0.45 * s, -max(0, -c) * 0.3),
                 bob=abs(s) * 0.06, bf=-1, bb=1)
    elif name == "sneak":
        p.update(ff=(0.25 * s + 0.05, -max(0, c) * 0.22), fb=(-0.25 * s + 0.05, -max(0, -c) * 0.22),
                 bob=abs(s) * 0.03)
    elif name == "dance":
        k = 1 if s > 0 else -1
        p.update(hf=(0.35, -0.8) if k > 0 else (0.45, 0.4), hb=(-0.3, 0.5) if k > 0 else (-0.35, -0.8),
                 ff=(0.2, -max(0, s) * 0.15), fb=(-0.2, -max(0, -s) * 0.15), lean=8 * s, tilt=-10 * s,
                 bob=abs(s) * 0.05, bf=-1, bb=1)
    elif name == "wave":
        p["hf"] = (0.3 + 0.22 * s, -0.8)
    elif name == "stomp":
        p.update(ff=(0.15, -max(0, s) * 0.2), fb=(-0.15, -max(0, -s) * 0.2), bob=0.0)
    elif name == "flail":
        p.update(hf=(0.4 + 0.3 * s, -0.5 - 0.4 * c), hb=(-0.4 - 0.3 * c, -0.4 + 0.4 * s),
                 ff=(0.12, 0), fb=(-0.12, 0), bf=-1, bb=1, lean=6 * s)
    elif name == "tremble":
        p.update(bob=0.0)
    elif name == "laughing":
        p.update(bob=abs(s) * 0.04, lean=p.get("lean", 20) + 6 * s, tilt=-8 + 8 * s)
    return p


ANCHORS = ("mouth", "eyes", "chin", "ear", "face", "belly", "hip", "head_top", "ground", "back_head")


# "vivid" style: colourful outfits that pop on screen (default). "classic" = muted original look.
VIVID_SKIN = "#f3d5b5"
VIVID = {
    "adult":   dict(shirt="#4fa3e0", pattern="none", bottom="pants", bottom_color="#3b4a6b", foot="#7a5235"),
    "man":     dict(shirt="#2fb38a", pattern="stripes", pattern_color="#e8f7ef", bottom="pants",
                    bottom_color="#40465c", foot="#5a4030"),
    "kid":     dict(shirt="#ffc93c", pattern="stripes", pattern_color="#ff6b4a", bottom="shorts",
                    bottom_color="#3f7fe0", foot="#ff4f4f", hair_color="#3a2a20"),
    "girl":    dict(shirt="#ff8fb8", pattern="dots", pattern_color="#ffffff", bottom="skirt",
                    bottom_color="#9b6bff", foot="#ff4f8b", hair_color="#2e211b"),
    "baby":    dict(shirt="#9be2ff", pattern="dots", pattern_color="#ffffff", foot="#ffd9e8"),
    "elder":   dict(shirt="#c98b4b", pattern="none", bottom="pants", bottom_color="#6b5844", foot="#4a3a2c"),
    "grandpa": dict(shirt="#e8d9a8", pattern="stripes", pattern_color="#c9a15e", bottom="pants",
                    bottom_color="#7a6a55", foot="#4a3a2c"),
    "woman":   dict(shirt="#ff6f61", pattern="none", bottom="skirt", bottom_color="#ffd166", foot="#c2185b"),
    "mom":     dict(shirt="#b06fe0", pattern="flowers", pattern_color="#ffe066", bottom="pants",
                    bottom_color="#3c5aa6", foot="#8a3a5a"),
    "dad":     dict(shirt="#3a86ff", pattern="stripes", pattern_color="#cfe2ff", bottom="pants",
                    bottom_color="#5b4a3a", foot="#3a2c22"),
    "grandma": dict(shirt="#c77dff", pattern="flowers", pattern_color="#ffffff", bottom="skirt",
                    bottom_color="#6a4c93", foot="#5a3a4a"),
    "teacher": dict(shirt="#ffffff", pattern="none", bottom="skirt", bottom_color="#d62839", foot="#2b2d42",
                    accessory="tie"),
    "chubby":  dict(shirt="#ff7f2a", pattern="stars", pattern_color="#fff3b0", bottom="shorts",
                    bottom_color="#2d9c5a", foot="#2b6cff", hair_color="#3a2a20"),
    "tall":    dict(shirt="#00b4a6", pattern="stripes", pattern_color="#ffffff", bottom="pants",
                    bottom_color="#ff9f1c", foot="#5a3a2a"),
    "boss":    dict(shirt="#2b3a67", pattern="none", bottom="pants", bottom_color="#1f2a4a", foot="#111111"),
    "cool":    dict(shirt="#111827", pattern="none", bottom="pants", bottom_color="#4b5563", foot="#ef4444"),
}


def resolve_spec(spec, cid):
    s = dict(BASE)
    preset = spec.get("preset", "adult")
    if preset not in PRESETS:
        raise ValueError(f"cast '{cid}': unknown preset '{preset}'. Options: {', '.join(PRESETS)}")
    s.update(PRESETS[preset])
    if spec.get("style", "vivid") == "vivid":
        s.update(skin=VIVID_SKIN, cheeks=True)
        s.update(VIVID.get(preset, {}))
    for k, v in spec.items():
        if k != "preset":
            s[k] = v
    return s


class Character:
    def __init__(self, cid, spec):
        self.id = cid
        self.s = resolve_spec(spec, cid)
        self.rng = random.Random(shash(cid))
        self.blink_offset = self.rng.uniform(0, 3)

    # ------------------------------------------------------------- layout
    def body(self, pose):
        s = self.s
        L = s["leg"]
        lean = math.radians(pose.get("lean", 0) + s["lean"])
        drop = pose.get("drop", 0) * L
        H = (0.0, -L + drop - pose.get("bob", 0) * L)
        d = (math.sin(lean), -math.cos(lean))
        N = (H[0] + d[0] * s["torso"], H[1] + d[1] * s["torso"])
        Sh = (H[0] + d[0] * s["torso"] * 0.84, H[1] + d[1] * s["torso"] * 0.84)
        tilt = pose.get("tilt", 0) + math.degrees(lean) * 0.6
        hd = math.radians(tilt)
        up = (math.sin(hd), -math.cos(hd))
        C = (N[0] + up[0] * s["hh"] * 0.38 + 0.04 * s["hw"], N[1] + up[1] * s["hh"] * 0.38)
        return dict(H=H, N=N, S=Sh, C=C, tilt=tilt, lean=math.degrees(lean), d=d)

    def head_pt(self, b, fx, fy, front=False):
        """Point in head-normalised coords (-.5..5 of w/h) -> local."""
        s = self.s
        p = (fx * s["hw"], fy * s["hh"])
        p = rot_pt(p, b["tilt"])
        return (b["C"][0] + p[0], b["C"][1] + p[1])

    def anchor(self, b, name, dx, dy, front):
        s = self.s
        A = s["ua"] + s["fa"]
        fx = 0.0 if front else 1.0
        if name == "mouth":
            p = self.head_pt(b, 0.2 * fx, 0.3)
        elif name == "eyes":
            p = self.head_pt(b, 0.14 * fx, -0.02)
        elif name == "chin":
            p = self.head_pt(b, 0.18 * fx, 0.48)
        elif name == "ear":
            p = self.head_pt(b, -0.12 if not front else 0.5, 0.05)
        elif name == "face":
            p = self.head_pt(b, 0.45 * fx + (0.0 if fx else 0.0), 0.15)
        elif name == "belly":
            p = (lerp(b["H"][0], b["N"][0], 0.3) + 18, lerp(b["H"][1], b["N"][1], 0.3))
        elif name == "hip":
            p = (b["H"][0], b["H"][1] - 8)
        elif name == "head_top":
            p = self.head_pt(b, 0.0, -0.52)
        elif name == "back_head":
            p = self.head_pt(b, -0.5, -0.1)
        elif name == "ground":
            return (dx * s["leg"], dy * s["leg"])
        else:
            raise ValueError(f"unknown hand anchor {name}")
        return (p[0] + dx * A, p[1] + dy * A)

    def hand_target(self, b, v, front):
        if isinstance(v, (list, tuple)) and v and isinstance(v[0], str):
            return self.anchor(b, v[0], v[1] if len(v) > 1 else 0, v[2] if len(v) > 2 else 0, front)
        A = self.s["ua"] + self.s["fa"]
        return (b["S"][0] + v[0] * A, b["S"][1] + v[1] * A)

    def layout(self, pa, pb=None, t=1.0, front=False):
        """Blend two pose dicts and compute joints in local coords."""
        if pb is None:
            pb, t = pa, 1.0
        keys = ("lean", "tilt", "drop", "lift", "bob", "rot", "lift_head")
        pose = {k: lerp(pa.get(k, 0), pb.get(k, 0), t) for k in keys}
        b = self.body(pose)
        s = self.s
        L, A = s["leg"], s["ua"] + s["fa"]
        out = dict(b)
        for side in ("f", "b"):
            ha = self.hand_target(b, pa.get("h" + side, (0.1, 0.9)), front)
            hb_ = self.hand_target(b, pb.get("h" + side, (0.1, 0.9)), front)
            tgt = (lerp(ha[0], hb_[0], t), lerp(ha[1], hb_[1], t))
            sh = b["S"]
            if front:
                off = s["body_w"][1] * 0.45 * (1 if side == "f" else -1)
                sh = (sh[0] + off, sh[1])
                if not (isinstance(pb.get("h" + side), (list, tuple)) and isinstance(pb.get("h" + side)[0], str)):
                    dx = abs(tgt[0] - b["S"][0]) * 0.8 + 6
                    tgt = (b["S"][0] + (dx if side == "f" else -dx), tgt[1])
            bend = pb.get("b" + side, 1) if t > 0.5 else pa.get("b" + side, 1)
            if front:
                bend = -1 if side == "f" else 1
            el, hand = ik2(sh, tgt, s["ua"], s["fa"], bend)
            out["sh" + side], out["el" + side], out["ha" + side] = sh, el, hand
            fa = pa.get("f" + side, (0.1 if side == "f" else -0.1, 0))
            fb = pb.get("f" + side, (0.1 if side == "f" else -0.1, 0))
            ft = (lerp(fa[0], fb[0], t) * L, lerp(fa[1], fb[1], t) * L)
            hip = (b["H"][0] + (6 if side == "f" else -6), b["H"][1])
            if front:
                ft = (abs(ft[0]) * 0.6 + 14 if side == "f" else -abs(ft[0]) * 0.6 - 14, ft[1])
                hip = (b["H"][0] + (9 if side == "f" else -9), b["H"][1])
            kn, foot = ik2(hip, ft, L * 0.52, L * 0.52, -1 if not front else (1 if side == "b" else -1))
            out["hip" + side], out["kn" + side], out["ft" + side] = hip, kn, foot
        out["pose"] = pose
        return out

    # --------------------------------------------------------------- draw
    def draw(self, pen: Pen, lay, st, hand_cb=None):
        s = self.s
        lw = s["line"]
        front = st.get("face", 1) == 0
        skin = s["skin"]
        extras = st.get("extras", [])
        if "green" in extras:
            skin = mix(skin, "#a9c98b", 0.45)
        if "red" in extras:
            skin = mix(skin, "#e88d7a", 0.45)
        if "pale" in extras:
            skin = mix(skin, "#c9d6e3", 0.35)
        # back limbs
        if s["hair"] == "long" or s["hair"] == "pigtails":
            self._hair_back(pen, lay, front)
        self._leg(pen, lay, "b", skin, lw)
        self._arm(pen, lay, "b", lw, hand_cb, st)
        self._leg(pen, lay, "f", skin, lw)
        self._torso(pen, lay, skin, lw)
        self._bottom(pen, lay, lw)
        if s.get("accessory") == "tie":
            self._tie(pen, lay)
        self._head(pen, lay, st, skin, lw, front)
        self._arm(pen, lay, "f", lw, hand_cb, st)

    def _leg(self, pen, lay, side, skin, lw):
        s = self.s
        hip, kn, ft = lay["hip" + side], lay["kn" + side], lay["ft" + side]
        pts = through(hip, kn, ft, 14)
        if s["bottom"] == "pants":
            c = s["bottom_color"]
            pen.taper(pts, 22 + lw * 1.4, 18 + lw * 1.4, INK)
            pen.taper(pts, 22, 18, c)
        else:
            pen.taper(pts, 13 + lw * 1.4, 11 + lw * 1.4, INK)
            pen.taper(pts, 13, 11, skin)
        # foot: flat oval pointing forward
        fwd = 1
        L = s["leg"] / 150
        flen, fh = 30 * max(L, 0.75), 11 * max(L, 0.75)
        ang = 0
        if lay["pose"].get("rot", 0):
            ang = 0
        cx = ft[0] + fwd * flen * 0.45
        cy = ft[1] - fh * 0.55
        pen.ellipse(cx, cy, flen, fh, ang, fill=s["foot"], width=lw * 0.85)

    def _arm(self, pen, lay, side, lw, hand_cb, st):
        s = self.s
        sh, el, ha = lay["sh" + side], lay["el" + side], lay["ha" + side]
        pts = through(sh, el, ha, 16)
        k = s["ua"] / 60
        pen.taper(pts, 8.5 * max(k, .8), 7 * max(k, .8), INK)
        if hand_cb:
            hand_cb(side, ha)
        r = 11.5 * max(k, 0.82)
        pen.circle(ha, r, fill=INK, outline=None)
        # little thumb nub
        dx, dy = ha[0] - el[0], ha[1] - el[1]
        Ld = math.hypot(dx, dy) or 1
        nx, ny = -dy / Ld, dx / Ld
        pen.circle((ha[0] + nx * r * 0.75 + dx / Ld * r * 0.2, ha[1] + ny * r * 0.75 + dy / Ld * r * 0.2),
                   r * 0.45, fill=INK, outline=None)

    def _torso(self, pen, lay, skin, lw):
        s = self.s
        H, N = lay["H"], lay["N"]
        w0, w1 = s["body_w"]
        col = s["shirt"] or skin
        bendx = -lay["d"][1] * 4
        mid = ((H[0] + N[0]) / 2 + bendx, (H[1] + N[1]) / 2)
        pts = through((H[0], H[1] + 6), mid, (N[0], N[1] - 10), 12)
        if w0 > 40:  # chubby belly
            pen.taper(pts, w0 + lw * 1.6, w1 + lw * 1.6, INK)
            pen.taper(pts, w0, w1, col)
            bm = (lerp(H[0], N[0], 0.35) + w0 * 0.12, lerp(H[1], N[1], 0.35))
            pen.ellipse(bm[0], bm[1], w0 * 0.62, w0 * 0.6, 0, fill=col, width=lw)
        else:
            pen.taper(pts, w0 + lw * 1.6, w1 + lw * 1.6, INK)
            pen.taper(pts, w0, w1, col)
        if s["shirt"] and s.get("pattern", "none") != "none":
            self._pattern(pen, pts, w0, w1, s["pattern"], s.get("pattern_color", "#ffffff"))

    def _pattern(self, pen, pts, w0, w1, kind, pc):
        """Shirt print inside the torso band (stripes / dots / stars / flowers)."""
        n = len(pts)
        for i in range(1, n - 1):
            k = i / (n - 1)
            if kind == "stripes" and i % 2 == 1:
                x, y = pts[i]
                dx, dy = pts[i + 1][0] - pts[i - 1][0], pts[i + 1][1] - pts[i - 1][1]
                L = math.hypot(dx, dy) or 1
                nx, ny = -dy / L, dx / L
                hw = (w0 + (w1 - w0) * k) * 0.5 * 0.86
                pen.stroke([(x - nx * hw, y - ny * hw), (x + nx * hw, y + ny * hw)], pc, max(3.0, (w0 + w1) * 0.09),
                           caps=False)
            elif kind in ("dots", "stars", "flowers") and i % 3 == 1:
                x, y = pts[i]
                hw = (w0 + (w1 - w0) * k) * 0.5
                for j, off in enumerate((-0.45, 0.45) if hw > 14 else (0.0,)):
                    ox = x + off * hw + (hw * 0.15 if (i // 3) % 2 else 0)
                    r = max(2.5, hw * 0.16)
                    if kind == "dots":
                        pen.circle((ox, y), r, fill=pc, outline=None)
                    elif kind == "stars":
                        st_ = [(ox + math.cos(math.radians(a * 36 - 90)) * (r * 1.5 if a % 2 == 0 else r * 0.65),
                                y + math.sin(math.radians(a * 36 - 90)) * (r * 1.5 if a % 2 == 0 else r * 0.65))
                               for a in range(10)]
                        pen.poly(st_, fill=pc, outline=None)
                    else:
                        for a in range(5):
                            pen.circle((ox + math.cos(a * 1.2566) * r * 0.9, y + math.sin(a * 1.2566) * r * 0.9),
                                       r * 0.6, fill=pc, outline=None)
                        pen.circle((ox, y), r * 0.5, fill="#ff8a3d", outline=None)

    def _bottom(self, pen, lay, lw):
        s = self.s
        b = s["bottom"]
        if b in (None, "none", "pants"):
            if b == "pants":
                H = lay["H"]
                w = s["body_w"][0] / 2 + 6
                pen.poly([(H[0] - w, H[1] - 8), (H[0] + w, H[1] - 8), (H[0] + w * 0.9, H[1] + 18),
                          (H[0] - w * 0.9, H[1] + 18)], fill=s["bottom_color"], outline=INK, width=lw * 0.8)
            return
        H = lay["H"]
        col = s["bottom_color"]
        w = s["body_w"][0] / 2 + 5
        pts = []
        if b in ("shorts", "diaper"):
            k = 0.45 if b == "shorts" else 0.22
            tw = 30 if b == "shorts" else 28
            ow = lw * 0.8
            sleeves = []
            for sd in ("b", "f"):
                hp, kn = lay["hip" + sd], lay["kn" + sd]
                sleeves.append([hp, (lerp(hp[0], kn[0], k), lerp(hp[1], kn[1], k))])
            def waist(e):
                return [(H[0] - w - e, H[1] - 12 - e), (H[0] + w + e, H[1] - 12 - e),
                        (H[0] + w + e, H[1] + 8 + e), (H[0] - w - e, H[1] + 8 + e)]
            for sl in sleeves:
                pen.taper(sl, tw + ow * 2, tw + ow * 2, INK)
            pen.poly(waist(ow), fill=INK, outline=None)
            for sl in sleeves:
                pen.taper(sl, tw, tw, col)
            pen.poly(waist(0), fill=col, outline=None)
            return
        if b in ("skirt", "dress"):
            L = s["leg"]
            pen.poly([(H[0] - w, H[1] - 12), (H[0] + w, H[1] - 12), (H[0] + w + 22, H[1] + L * 0.38),
                      (H[0] - w - 22, H[1] + L * 0.38)], fill=col, outline=INK, width=lw * 0.8)

    def _tie(self, pen, lay):
        N, H = lay["N"], lay["H"]
        top = (lerp(N[0], H[0], 0.05) + 6, lerp(N[1], H[1], 0.05))
        bot = (lerp(N[0], H[0], 0.55) + 8, lerp(N[1], H[1], 0.55))
        pen.poly([top, (top[0] + 6, top[1] + 10), (bot[0] + 5, bot[1]), (bot[0], bot[1] + 9),
                  (bot[0] - 5, bot[1]), (top[0] - 6, top[1] + 10)], fill="#c44a3f", width=3)

    # ---------------------------------------------------------------- head
    def head_outline(self, front):
        s = self.s
        rx, ry = s["hw"] / 2, s["hh"] / 2
        pts = superellipse(0, 0, rx, ry, s["head_p"], 72)
        if not front:
            pts = [(x + s["chin"] * s["hw"] * max(0, y / ry), y) for x, y in pts]
        return pts

    def _head(self, pen, lay, st, skin, lw, front):
        s = self.s
        C = lay["C"]
        pen.push(M.T(C[0], C[1]) @ M.R(lay["tilt"]))
        hw, hh = s["hw"], s["hh"]
        if s["hair"] == "wrap":
            self._wrap_back(pen, front)
        outline = self.head_outline(front)
        if front:
            pen.poly(outline, fill=skin, outline=None)
        else:
            pen.poly(outline, fill=shade(skin, 0.92), outline=None)
            inner = [(x * 0.93 + hw * 0.045, y * 0.97 - hh * 0.005) for x, y in outline]
            pen.poly(inner, fill=skin, outline=None)
        pen.poly(outline, fill=None, width=lw)
        self._hair_front(pen, front, lw)
        self._face(pen, st, front, lw)
        pen.pop()

    def _wrap_back(self, pen, front):
        s = self.s
        hw, hh = s["hw"], s["hh"]
        if front:
            return
        pen.ellipse(-hw * 0.44, hh * 0.02, hw * 0.2, hh * 0.4, 12, fill=s["hair_color"], width=s["line"])

    def _hair_back(self, pen, lay, front):
        s = self.s
        C = lay["C"]
        pen.push(M.T(C[0], C[1]) @ M.R(lay["tilt"]))
        hw, hh = s["hw"], s["hh"]
        c = s["hair_color"]
        if s["hair"] == "long":
            if front:
                pen.poly([(-hw * 0.56, -hh * 0.2), (hw * 0.56, -hh * 0.2), (hw * 0.62, hh * 0.75),
                          (-hw * 0.62, hh * 0.75)], fill=c, width=s["line"])
            else:
                pen.poly(through((-hw * 0.1, -hh * 0.5), (-hw * 0.75, hh * 0.1), (-hw * 0.5, hh * 0.85), 14)
                         + [(-hw * 0.05, hh * 0.65), (hw * 0.1, -hh * 0.2)], fill=c, width=s["line"])
        elif s["hair"] == "pigtails":
            for sx in ((-1, 1) if front else (-1,)):
                x = sx * hw * 0.55
                pen.ellipse(x + sx * 14, hh * 0.05, 18, 30, sx * -25, fill=c, width=s["line"])
                if not front:
                    pen.ellipse(x - 4, hh * 0.08, 18, 30, 30, fill=c, width=s["line"])
        pen.pop()

    def _hair_front(self, pen, front, lw):
        s = self.s
        hw, hh = s["hw"], s["hh"]
        c = s["hair_color"]
        h = s["hair"]
        top = -hh / 2
        if h == "tuft":
            for i, (dx, ln, a) in enumerate(((-0.08, 22, -25), (0.04, 26, 5), (0.15, 20, 30))):
                x = dx * hw
                pts = bez2((x, top + 3), (x + a * 0.5, top - ln), (x + a * 0.9, top - ln * 0.55), 10)
                pen.stroke(pts, INK, lw * 0.75)
        elif h == "spiky":
            pts = []
            n = 6
            for i in range(n + 1):
                fx = -0.55 + 1.1 * i / n
                pts.append((fx * hw, top + 16))
                if i < n:
                    pts.append(((fx + 0.55 / n) * hw + 4, top - 22 - (i % 2) * 8))
            pts += [(hw * 0.55, top + 30), (-hw * 0.55, top + 30)]
            pen.poly(pts, fill=c, width=lw * 0.85)
        elif h in ("sidepart", "bowl", "long", "bun", "pigtails", "curly"):
            # cap of hair over the top of the head
            cap = [(x, y) for x, y in superellipse(0, -hh * 0.02, hw / 2 * 1.04, hh / 2 * 1.06, s["head_p"], 72) if y < -hh * 0.18]
            cap.sort(key=lambda p: math.atan2(p[1], p[0]))
            fringe_y = -hh * (0.16 if h != "bowl" else 0.02)
            if front:
                pts = cap + [(hw * 0.52, fringe_y), (hw * 0.15, fringe_y + 6), (-hw * 0.25, fringe_y - 4), (-hw * 0.52, fringe_y)]
            else:
                pts = cap + [(hw * 0.5, fringe_y - 6), (hw * 0.2, fringe_y + 4), (-hw * 0.1, fringe_y - 10), (-hw * 0.5, hh * 0.08)]
            if h == "curly":
                pen.poly(pts, fill=c, width=lw)
                for i in range(7):
                    a = math.pi + math.pi * i / 6
                    pen.circle((math.cos(a) * hw * 0.48, -hh * 0.18 + math.sin(a) * hh * 0.4), 15, fill=c, width=lw * 0.8)
            else:
                pen.poly(pts, fill=c, width=lw)
            if h == "bun":
                pen.circle((-hw * 0.12 if not front else 0, top - 14), 22, fill=c, width=lw)
        elif h == "cap":
            col = s.get("cap_color", "#c9574a")
            cap = [(x, y) for x, y in superellipse(0, 0, hw / 2 * 1.04, hh / 2 * 1.05, s["head_p"], 72) if y < -hh * 0.15]
            cap.sort(key=lambda p: math.atan2(p[1], p[0]))
            pen.poly(cap, fill=col, width=lw)
            if not front:
                pen.poly([(hw * 0.35, -hh * 0.16), (hw * 0.9, -hh * 0.12), (hw * 0.85, -hh * 0.06), (hw * 0.3, -hh * 0.08)], fill=col, width=lw * 0.85)
        elif h == "bald_ring":
            for sx in ((-1, 1) if front else (-1,)):
                pen.ellipse(sx * hw * 0.47, -hh * 0.05, 12, 26, 0, fill=c, width=lw * 0.8)
        elif h == "wrap":
            cap = [(x, y) for x, y in superellipse(-hw * 0.03 if not front else 0, -hh * 0.02, hw / 2 * 1.07, hh / 2 * 1.06, s["head_p"], 80) if y < -hh * 0.2]
            cap.sort(key=lambda p: math.atan2(p[1], p[0]))
            pen.poly(cap, fill=c, width=lw)
            for k in (-0.18, 0.08):
                pen.stroke(through((hw * k - 8, -hh * 0.5), (hw * k, -hh * 0.36), (hw * k - 4, -hh * 0.24), 8), INK, lw * 0.45)
        elif h == "mohawk":
            pen.poly([(-hw * 0.1, top + 8), (-hw * 0.18, top - 30), (hw * 0.0, top - 18), (hw * 0.08, top - 34),
                      (hw * 0.14, top + 6)], fill=c, width=lw * 0.8)

    # --------------------------------------------------------------- face
    def _face(self, pen, st, front, lw):
        s = self.s
        hw, hh = s["hw"], s["hh"]
        expr = st.get("expr", "neutral")
        if expr not in EXPR:
            expr = "neutral"
        eyes, pup, brows, mouth, extras = EXPR[expr]
        extras = list(extras) + [e for e in st.get("extras", []) if e not in extras]
        es = s["eye_scale"] * (1.12 if eyes == "wide" else 1.0)
        rx, ry = 0.155 * hw * es, 0.165 * hh * es * (124 / hh if hh < 130 else 1.0)
        ry = max(ry, rx * 1.15)
        if front:
            E = [(-0.17 * hw, -0.04 * hh, 1.0, "L"), (0.17 * hw, -0.04 * hh, 1.0, "R")]
            nose = (0, 0.14 * hh)
            mc = (0, 0.31 * hh)
        else:
            E = [(0.0 * hw, -0.04 * hh, 0.9, "back"), (0.27 * hw, -0.035 * hh, 1.0, "front")]
            nose = (0.43 * hw, 0.13 * hh)
            mc = (0.22 * hw, 0.31 * hh)
        if st.get("blink") and eyes in ("open", "half", "angry", "sad"):
            eyes = "closed"
        look = st.get("look")
        if look in (None, "auto"):
            look = (0.35 if not front else 0.0, 0.08)
        elif look == "camera":
            look = (0.0, 0.0)
        elif look == "back":
            look = (-0.6, 0.0)
        elif look == "up":
            look = (0.2, -0.7)
        elif look == "down":
            look = (0.2, 0.7)
        # eyes
        for i, (ex, ey, k, tag) in enumerate(E):
            erx, ery = rx * k, ry * k
            inner_right = (tag == "back") or (tag == "L")
            self._eye(pen, ex, ey, erx, ery, eyes, pup, look, inner_right, lw, i, st)
        # brows
        if brows != "none":
            for i, (ex, ey, k, tag) in enumerate(E):
                inner_right = (tag == "back") or (tag == "L")
                self._brow(pen, ex, ey - ry * k - 9, rx * k, brows, inner_right, i, lw)
        # wrinkles under eyes (elders)
        if s["wrinkles"]:
            for ex, ey, k, tag in E:
                pen.arc(ex, ey + ry * k * 0.55, rx * k * 0.9, ry * k * 0.6, 30, 150, INK, lw * 0.4)
        # nose
        ns = s["nose_scale"]
        if s["nose"] != "none":
            nrx, nry = 0.14 * hw * ns, 0.105 * hh * ns
            pen.ellipse(nose[0], nose[1], nrx, nry, 0, fill=st.get("skin_now", s["skin"]), width=lw * 0.85)
            if not front:
                pen.arc(nose[0] - nrx * 0.25, nose[1] + nry * 0.2, nrx * 0.35, nry * 0.35, 200, 320, INK, lw * 0.4)
        if s["mustache"]:
            mx, my = nose[0] - (0 if front else hw * 0.05), nose[1] + hh * 0.1
            for sx in (-1, 1):
                pen.ellipse(mx + sx * hw * 0.11, my, hw * 0.13, hh * 0.05, sx * 12, fill="#3b322b", width=lw * 0.5)
        talk = st.get("talk_open", 0.0)
        self._mouth(pen, mc, hw, hh, mouth, talk, lw, front)
        # glasses
        if s["glasses"]:
            for ex, ey, k, tag in E:
                pen.ellipse(ex, ey, rx * k * 1.12, ry * k * 0.95, 0, fill=None, width=lw * 0.6)
            pen.stroke([(E[0][0] + rx * 1.0, E[0][1]), (E[1][0] - rx * 1.0, E[1][1])], INK, lw * 0.6)
        if s.get("accessory") == "sunglasses":
            for ex, ey, k, tag in E:
                pen.ellipse(ex, ey + 4, rx * k * 1.15, ry * k * 0.7, 0, fill="#1d1d1f", width=lw * 0.6)
            pen.stroke([(E[0][0], E[0][1]), (E[1][0], E[1][1])], INK, lw * 0.8)
        self._extras(pen, extras, E, rx, ry, hw, hh, lw, st, front)

    def _eye(self, pen, ex, ey, rx, ry, eyes, pup, look, inner_right, lw, i, st):
        if eyes in ("closed_happy",):
            pen.arc(ex, ey + ry * 0.2, rx * 0.8, ry * 0.5, 200, 340, INK, lw * 0.9)
            return
        if eyes == "closed":
            pen.arc(ex, ey - ry * 0.05, rx * 0.8, ry * 0.4, 20, 160, INK, lw * 0.9)
            return
        if eyes == "pain":
            sgn = 1 if inner_right else -1
            pen.stroke([(ex - rx * 0.7 * sgn, ey - ry * 0.4), (ex + rx * 0.5 * sgn, ey), (ex - rx * 0.7 * sgn, ey + ry * 0.4)], INK, lw * 0.9)
            return
        if eyes == "wink" and i == 1:
            pen.arc(ex, ey + ry * 0.2, rx * 0.8, ry * 0.5, 200, 340, INK, lw * 0.9)
            return
        if eyes == "tiny":
            pen.circle((ex, ey), rx * 0.18, fill=INK, outline=None)
            return
        pen.ellipse(ex, ey, rx, ry, 0, fill=EYE, width=lw * 0.85)
        if eyes == "dizzy":
            pts = []
            for j in range(40):
                a = j * 0.5 + st.get("time", 0) * 8
                r = rx * 0.75 * j / 40
                pts.append((ex + math.cos(a) * r, ey + math.sin(a) * r * ry / rx))
            pen.stroke(pts, INK, lw * 0.45)
            return
        if eyes == "hearts":
            self._heart(pen, ex, ey, rx * 0.75, "#e04848")
            return
        if eyes == "stars":
            self._star(pen, ex, ey, rx * 0.8, "#f1c232")
            return
        if pup != "none":
            pr = {"normal": 0.36, "small": 0.17, "big": 0.5}.get(pup, 0.36) * rx
            lx, ly = look
            px = ex + lx * (rx - pr) * 0.75
            py = ey + ly * (ry - pr) * 0.75
            if pup == "small" and st.get("shake_pupil", True):
                px += math.sin(st.get("time", 0) * 70 + i) * 1.2
            pen.circle((px, py), pr, fill=INK, outline=None)
            if pr > 5:
                pen.circle((px - pr * 0.35, py - pr * 0.4), pr * 0.28, fill="#ffffff", outline=None)
        # eyelids
        lid = None
        if eyes == "half":
            lid = (-0.05, -0.05)
        elif eyes == "angry":
            lid = (-0.25, 0.25) if inner_right else (0.25, -0.25)
        elif eyes == "sad":
            lid = (0.2, -0.35) if inner_right else (-0.35, 0.2)
        elif eyes == "squint":
            lid = (0.15, 0.15)
        if lid:
            yl, yr = ey + lid[0] * ry, ey + lid[1] * ry
            pts = [p for p in ellipse_pts(ex, ey, rx + 1, ry + 1, 0, 40)
                   if p[1] < lerp(yl, yr, (p[0] - (ex - rx)) / (2 * rx)) - 0.5]
            if len(pts) > 2:
                pts.sort(key=lambda p: math.atan2(p[1] - ey, p[0] - ex))
                pen.poly(pts + [(ex + rx + 1, yr), (ex - rx - 1, yl)], fill=self.s["skin"], outline=None)
            pen.stroke([(ex - rx, yl), (ex + rx, yr)], INK, lw * 0.85)
            if eyes == "squint":
                yb = ey + 0.55 * ry
                pts = [p for p in ellipse_pts(ex, ey, rx + 1, ry + 1, 0, 40) if p[1] > yb]
                if len(pts) > 2:
                    pen.poly(pts, fill=self.s["skin"], outline=None)
                pen.stroke([(ex - rx * 0.9, yb), (ex + rx * 0.9, yb)], INK, lw * 0.7)

    def _brow(self, pen, ex, by, rx, kind, inner_right, i, lw):
        s = self.s
        w = 9 if s["brows"] != "bushy" else 14
        w = w * (s["hw"] / 118)
        sgn = 1 if inner_right else -1  # +1: inner side is +x
        inner = (ex + rx * 0.85 * sgn, by)
        outer = (ex - rx * 0.85 * sgn, by)
        if kind == "neutral":
            pass
        elif kind == "raised":
            inner = (inner[0], by - 8)
            outer = (outer[0], by - 6)
        elif kind == "angry":
            inner = (inner[0], by + 12)
            outer = (outer[0], by - 8)
        elif kind == "worried":
            inner = (inner[0], by - 10)
            outer = (outer[0], by + 6)
        elif kind == "one_up":
            if i == 1:
                inner, outer = (inner[0], by - 12), (outer[0], by - 14)
            else:
                inner, outer = (inner[0], by + 4), (outer[0], by + 2)
        mid = ((inner[0] + outer[0]) / 2, min(inner[1], outer[1]) - 4)
        pen.taper(through(outer, mid, inner, 10), w * 0.75, w, INK)

    def _mouth(self, pen, mc, hw, hh, kind, talk, lw, front):
        mx, my = mc
        mw = 0.34 * hw
        if talk > 0.15 and kind not in ("scream", "laugh"):
            o = talk
            pen.ellipse(mx, my + 2, mw * 0.42, 4 + o * hh * 0.11, 0, fill=MOUTH_IN, width=lw * 0.8)
            pen.ellipse(mx, my + 2 + o * hh * 0.06, mw * 0.22, 2 + o * hh * 0.04, 0, fill=TONGUE, outline=None)
            return
        if kind == "smile_small":
            pen.stroke(bez2((mx - mw * 0.32, my), (mx, my + 9), (mx + mw * 0.36, my - 3), 12), INK, lw * 0.8)
        elif kind == "smile":
            pen.stroke(bez2((mx - mw * 0.5, my - 4), (mx, my + 18), (mx + mw * 0.55, my - 7), 14), INK, lw * 0.85)
        elif kind == "flat":
            pen.stroke([(mx - mw * 0.35, my + 2), (mx + mw * 0.35, my)], INK, lw * 0.8)
        elif kind == "frown":
            pen.stroke(bez2((mx - mw * 0.45, my + 8), (mx, my - 10), (mx + mw * 0.45, my + 8), 14), INK, lw * 0.85)
        elif kind == "smirk":
            pen.stroke(bez2((mx - mw * 0.4, my + 3), (mx + mw * 0.1, my + 8), (mx + mw * 0.5, my - 9), 14), INK, lw * 0.85)
        elif kind == "wavy":
            pts = [(mx - mw * 0.45 + mw * 0.9 * i / 20, my + 4 * math.sin(i / 20 * math.pi * 3)) for i in range(21)]
            pen.stroke(pts, INK, lw * 0.75)
        elif kind == "o":
            pen.ellipse(mx, my + 4, mw * 0.2, hh * 0.075, 0, fill=MOUTH_IN, width=lw * 0.8)
        elif kind == "grin":
            top = [(mx - mw * 0.55, my - 6), (mx + mw * 0.6, my - 8)]
            pts = [top[0]] + bez2((mx - mw * 0.55, my - 6), (mx, my + 30), (mx + mw * 0.6, my - 8), 16)[1:-1] + [top[1]]
            pen.poly(pts, fill=TEETH, width=lw * 0.85)
            pen.stroke([(mx - mw * 0.48, my + 2), (mx + mw * 0.52, my)], INK, lw * 0.45)
        elif kind == "laugh":
            pts = bez2((mx - mw * 0.6, my - 8), (mx, my + 52), (mx + mw * 0.62, my - 10), 18)
            pen.poly(pts, fill=MOUTH_IN, width=lw * 0.85)
            pen.ellipse(mx + 2, my + 12, mw * 0.3, hh * 0.05, 0, fill=TONGUE, outline=None)
            pen.poly([(mx - mw * 0.52, my - 6), (mx + mw * 0.55, my - 8), (mx + mw * 0.45, my - 1), (mx - mw * 0.42, my + 1)],
                     fill=TEETH, outline=None)
        elif kind == "scream":
            w2, h2 = mw * 0.62, hh * 0.24
            cy = my + h2 * 0.55
            pen.ellipse(mx, cy, w2, h2, 0, fill=MOUTH_IN, width=lw * 0.9)
            pen.ellipse(mx + 3, cy + h2 * 0.55, w2 * 0.6, h2 * 0.35, 0, fill=TONGUE, outline=None)
            teeth = [p for p in ellipse_pts(mx, cy, w2 - 2, h2 - 2, 0, 40) if p[1] < cy - h2 * 0.62]
            if len(teeth) > 2:
                teeth.sort(key=lambda p: p[0])
                pen.poly(teeth, fill=TEETH, outline=None)
            pen.ellipse(mx, cy, w2, h2, 0, fill=None, width=lw * 0.9)
        elif kind == "teeth":
            w2, h2 = mw * 0.52, hh * 0.075
            pts = ellipse_pts(mx, my + 4, w2, h2, 0, 30)[:-1]
            pts = [(x, max(min(y, my + 4 + h2 * 0.8), my + 4 - h2 * 0.8)) for x, y in pts]
            pen.poly(pts, fill=TEETH, width=lw * 0.8)
            pen.stroke([(mx - w2 * 0.9, my + 4), (mx + w2 * 0.9, my + 4)], INK, lw * 0.4)
            for k in (-0.5, 0, 0.5):
                pen.stroke([(mx + w2 * k, my + 4 - h2 * 0.75), (mx + w2 * k, my + 4 + h2 * 0.75)], INK, lw * 0.35)
        elif kind == "tongue":
            pts = [(mx - mw * 0.45 + mw * 0.9 * i / 20, my + 3 * math.sin(i / 20 * math.pi * 3)) for i in range(21)]
            pen.ellipse(mx + mw * 0.12, my + 12, mw * 0.18, hh * 0.07, 0, fill=TONGUE, width=lw * 0.7)
            pen.stroke(pts, INK, lw * 0.75)
        elif kind == "sad_open":
            pts = bez2((mx - mw * 0.5, my + 14), (mx, my - 22), (mx + mw * 0.5, my + 14), 16)
            pen.poly(pts, fill=MOUTH_IN, width=lw * 0.85)
        elif kind == "puff":
            for sx in (-1, 1):
                pen.ellipse(mx + sx * hw * 0.27, my - 2, hw * 0.11, hh * 0.075, 0, fill=mix(self.s["skin"], "#9cc27a", 0.55), outline=None)
                pen.arc(mx + sx * hw * 0.27, my - 2, hw * 0.11, hh * 0.075, -60 if sx > 0 else 120, 60 if sx > 0 else 240, INK, lw * 0.5)
            pen.ellipse(mx, my + 2, mw * 0.16, hh * 0.035, 0, fill=MOUTH_IN, width=lw * 0.7)

    def _extras(self, pen, extras, E, rx, ry, hw, hh, lw, st, front):
        t = st.get("time", 0.0)
        if self.s.get("cheeks") and "blush" not in extras and st.get("expr") not in ("sad", "cry", "gross", "puke"):
            for ex, ey, k, tag in E:
                pen.ellipse(ex, ey + ry * 1.1, rx * 0.55, ry * 0.2, 0, fill=with_alpha(BLUSH, 0.3), outline=None)
        if "blush" in extras:
            for ex, ey, k, tag in E:
                pen.ellipse(ex, ey + ry * 1.05, rx * 0.7, ry * 0.25, 0, fill=with_alpha(BLUSH, 0.55), outline=None)
        if "sweat" in extras:
            x = -0.42 * hw if not front else 0.45 * hw
            y = -0.3 * hh + (t * 40 % 20)
            self.drop(pen, x, y, 9, TEAR)
        if "tears" in extras:
            for ex, ey, k, tag in E:
                self.drop(pen, ex + rx * 0.9, ey + ry * 0.2, 6, TEAR)
        if "stream_tears" in extras:
            for j, (ex, ey, k, tag) in enumerate(E):
                pts = [(ex + math.sin(t * 18 + y * 0.15 + j) * 3 + (y * 0.1 if j else -y * 0.1), ey + ry * 0.3 + y)
                       for y in range(0, int(hh * 0.75), 6)]
                pen.stroke(pts, TEAR, 11)
        if "vein" in extras:
            x, y = 0.05 * hw, -0.33 * hh
            for a in (0, 90, 180, 270):
                p0 = rot_pt((x + 10, y), a, (x, y))
                p1 = rot_pt((x + 4, y - 6), a, (x, y))
                p2 = rot_pt((x + 4, y + 6), a, (x, y))
                pen.stroke(through(p1, p0, p2, 8), "#d23b3b", lw * 0.8)
        if "pale" in extras:
            for j in range(4):
                x = -0.2 * hw + j * 0.13 * hw
                pen.stroke([(x, -0.42 * hh), (x, -0.25 * hh)], "#7d9cc4", lw * 0.45)

    def drop(self, pen, x, y, r, color):
        pts = [(x, y - r * 2.2)] + ellipse_pts(x, y, r, r, 0, 18, -20, 200)
        pen.poly(pts, fill=color, width=3)

    def _heart(self, pen, x, y, r, color):
        pts = []
        for i in range(40):
            a = 2 * math.pi * i / 40
            hx = 16 * math.sin(a) ** 3
            hy = -(13 * math.cos(a) - 5 * math.cos(2 * a) - 2 * math.cos(3 * a) - math.cos(4 * a))
            pts.append((x + hx * r / 16, y + hy * r / 16))
        pen.poly(pts, fill=color, width=3)

    def _star(self, pen, x, y, r, color):
        pts = []
        for i in range(10):
            a = -math.pi / 2 + math.pi * i / 5
            rr = r if i % 2 == 0 else r * 0.45
            pts.append((x + math.cos(a) * rr, y + math.sin(a) * rr))
        pen.poly(pts, fill=color, width=3)
