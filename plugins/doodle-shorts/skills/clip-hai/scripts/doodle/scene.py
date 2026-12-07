"""Story evaluation + frame rendering."""
from __future__ import annotations

import math
import random

from PIL import Image, ImageDraw

from . import fx as FX
from .character import POSES, Character, cycle_pose
from .draw import (EASES, INK, M, Pen, shash, clamp, composite, ease_out_back, hexc, lerp, new_layer, with_alpha)
from .fonts import font
from .props import draw_prop
from .settings import GROUND, SETTING_BG, bg_color, draw_setting, radial_bg
from .scenery import draw_vivid
from . import emofx

CYCLE_POSES = {"walk", "run", "panic_run", "sneak"}
DRAMA = ("#fbeee2", "#ecc3b0")


# ======================================================================= utils
def ease(name):
    return EASES.get(name or "inout", EASES["inout"])


def pose_dict(name, phase):
    if isinstance(name, dict):
        p = dict(POSES.get(name.get("base", "stand"), POSES["stand"]))
        p.update({k: v for k, v in name.items() if k != "base"})
    else:
        if name not in POSES:
            raise ValueError(f"unknown pose '{name}'. Options: {', '.join(sorted(POSES))}")
        p = dict(POSES[name])
    if "cycle" in p:
        base = dict(POSES["stand"])
        base.update({k: v for k, v in p.items() if k != "cycle"})
        p = cycle_pose(p["cycle"], phase, base)
    return p


# ============================================================ character state
def pose_key(p):
    """Name of a pose for lookups: custom dict poses use their 'base' name."""
    return p.get("base", "custom") if isinstance(p, dict) else p


def eval_char(ch: Character, beats, tl, gt, fps):
    st = dict(x=500.0, y=GROUND, face=1, expr="neutral", rot=0.0, scale=1.0, opacity=1.0,
              hold_f=None, hold_b=None, look=None, extras=[], z=0, shake=0.0, sq=0.0, arc=0.0)
    pose_prev, pose_cur, pose_t0, blend = "stand", "stand", -99.0, 0.12
    expr_t0, land_t0 = -99.0, -99.0
    no_auto_fx = False
    speed = 1.0
    talk_windows = []
    spin = 0.0
    spin_t0 = 0.0
    rot_from, rot_to, rot_t0, rot_dur = 0.0, 0.0, -99, 0.0
    for b in beats:
        bt = b.get("t", 0.0)
        # talk windows are collected even for future beats (needed for mouth)
        if "say" in b or "talk" in b:
            d = b["say_dur"] if "_mouth" in b else b.get("talk") if isinstance(b.get("talk"), (int, float)) else b.get("say_dur", max(0.5, len(str(b.get("say", ""))) * 0.06))
            talk_windows.append((bt, bt + d, b.get("_mouth")))
        if bt > tl + 1e-9:
            continue
        if "x" in b:
            st["x"] = float(b["x"])
        if "y" in b:
            st["y"] = float(b["y"])
        if "move_to" in b:
            tgt = b["move_to"]
            tx = st["x"] if tgt[0] is None else float(tgt[0])
            ty = st["y"] if len(tgt) < 2 or tgt[1] is None else float(tgt[1])
            dur = float(b.get("dur", 0.6))
            k = (tl - bt) / dur if dur > 0 else 1.0
            if k < 1.0:
                e = ease(b.get("ease", "linear" if pose_key(b.get("pose")) in CYCLE_POSES else "inout"))(k)
                st["arc"] = b.get("arc", 0.0) * 4 * k * (1 - k)
                st["x"], st["y"] = lerp(st["x"], tx, e), lerp(st["y"], ty, e)
                if tx != st["x"] and "face" not in b and b.get("auto_face", True):
                    pass
            else:
                st["x"], st["y"] = tx, ty
                st["arc"] = 0.0
                end_pose = b.get("end_pose", "stand" if pose_key(b.get("pose")) in CYCLE_POSES else None)
                if end_pose:
                    b = dict(b)
                    b["pose"] = end_pose
                    bt = bt + dur
        if "expr" in b and b["expr"] != st["expr"]:
            expr_t0 = bt if bt > 0.01 else -99.0
        if "pose" in b and b["pose"] != pose_cur:
            pose_prev, pose_cur, pose_t0 = pose_cur, b["pose"], bt
            land_t0 = bt if bt > 0.01 else -99.0
            blend = b.get("blend", 0.12)
        elif "pose" in b and bt > pose_t0 and b.get("pose") == pose_cur and "move_to" not in b:
            pass
        for key in ("face", "expr", "scale", "opacity", "z", "look"):
            if key in b:
                st[key] = b[key]
        if "extras" in b:
            st["extras"] = list(b["extras"])
        if "hold" in b:
            st["hold_f"] = _hold(b["hold"])
        if "hold_b" in b:
            st["hold_b"] = _hold(b["hold_b"])
        st["shake"] = b.get("shake", 0.0)
        if "auto_fx" in b:
            no_auto_fx = not b["auto_fx"]
        if "speed" in b:
            speed = b["speed"]
        if "rot" in b:
            rot_from = _cur_rot(rot_from, rot_to, rot_t0, rot_dur, bt)
            rot_to, rot_t0, rot_dur = float(b["rot"]), bt, float(b.get("rot_dur", 0.0))
        if "spin" in b:
            spin, spin_t0 = float(b["spin"]), bt
        if b.get("bounce"):
            dt = tl - bt
            st["sq"] = float(b["bounce"]) * math.exp(-7 * dt) * math.cos(22 * dt)
    st["rot"] = _cur_rot(rot_from, rot_to, rot_t0, rot_dur, tl) + spin * max(0.0, tl - spin_t0)
    pkey = pose_key(pose_cur)
    pkey_prev = pose_key(pose_prev)
    phase = gt * 2 * math.pi * {"run": 2.6, "panic_run": 3.0, "walk": 1.6, "sneak": 1.1}.get(pkey, 1.6) * speed
    if pkey in ("dance",):
        phase = gt * 2 * math.pi * 1.0 * speed
    if pkey in ("wave", "flail", "laughing", "tremble"):
        phase = gt * 2 * math.pi * 2.2 * speed
    k = clamp((tl - pose_t0) / blend) if blend > 0 else 1.0
    if ch.s.get("style", "vivid") == "vivid" and pkey not in CYCLE_POSES and pkey_prev not in CYCLE_POSES:
        k = ease_out_back(k, 1.4)  # cartoon snap: slight overshoot, then settle
    else:
        k = k * k * (3 - 2 * k)
    st["pa"] = pose_dict(pose_prev, phase)
    st["pb"] = pose_dict(pose_cur, phase)
    st["pk"] = k
    st["pose_name"] = pkey
    # mouth flap
    talk = 0.0
    for a, b_, env in talk_windows:
        if a <= tl <= b_ and env:
            i = int((tl - a) * 50)
            if 0 <= i < len(env):
                talk = max(talk, env[i])
        elif a <= tl <= b_:
            r = random.Random(int(gt * 12) + shash(ch.id) % 97)
            talk = max(0.0, 0.25 + 0.75 * abs(math.sin(gt * 2 * math.pi * 4.3 + shash(ch.id) % 7))) * r.uniform(0.6, 1.0)
    st["talk_open"] = talk
    st["sq"] = st.get("sq", 0.0) + talk * 0.03  # head/body bob while speaking
    st["expr_gt0"] = gt - (tl - expr_t0)
    st["pose_gt0"] = gt - (tl - land_t0)
    st["no_auto_fx"] = no_auto_fx
    no_blink = st["expr"] in ("shock", "surprised", "scream", "panic", "scared", "rage", "starstruck")
    st["blink"] = (not no_blink) and ((gt + ch.blink_offset) % 3.3) < 0.11
    st["time"] = gt
    if pkey == "tremble" and not st["shake"]:
        st["shake"] = 3.0
    return st


def _cur_rot(rf, rt, t0, dur, t):
    if t < t0:
        return rf
    if dur <= 0:
        return rt
    return lerp(rf, rt, EASES["inout"]((t - t0) / dur))


def _hold(v):
    if v in (None, "none", False, ""):
        return None
    if isinstance(v, str):
        return {"prop": v}
    return dict(v)


def char_matrix(ch: Character, st, lay, rng):
    s = ch.s
    face = st["face"]
    fs = face if face else 1
    sc = st.get("scale", 1.0)
    sq = st.get("sq", 0.0)
    breathe = 0.012 * math.sin(st["time"] * 2.6 + ch.blink_offset) if st["pose_name"] not in CYCLE_POSES else 0.0
    sx, sy = sc * (1 + sq * 0.6), sc * (1 - sq + breathe)
    rot = lay["pose"].get("rot", 0.0) * fs + st.get("rot", 0.0)
    kr = min(1.0, abs(lay["pose"].get("rot", 0.0)) / 90.0)
    down = kr * (s["leg"] - 0.5 * s["hw"]) * sc
    lift = lay["pose"].get("lift", 0.0) * s["leg"] * sc + st.get("arc", 0.0)
    shx = shy = 0.0
    if st.get("shake"):
        shx = rng.uniform(-1, 1) * st["shake"]
        shy = rng.uniform(-1, 1) * st["shake"] * 0.5
    hip = (0.0, -s["leg"])
    return (M.T(st["x"] + shx, st["y"] - lift + down + shy) @ M.T(0, hip[1] * sc) @ M.R(rot)
            @ M.T(0, -hip[1] * sc) @ M.S(fs * sx, sy))


def world_points(ch, st, lay, mat):
    s = ch.s
    front = st["face"] == 0
    C = lay["C"]
    head_top = ch.head_pt(lay, 0.0, -0.56)
    mouth = ch.anchor(lay, "mouth", 0, 0, front)
    return {
        "head": mat.apply(C), "head_top": mat.apply(head_top), "mouth": mat.apply(mouth),
        "hand_f": mat.apply(lay["haf"]), "hand_b": mat.apply(lay["hab"]),
        "chest": mat.apply(((lay["H"][0] + lay["N"][0]) / 2, (lay["H"][1] + lay["N"][1]) / 2)),
        "feet": mat.apply((0, 0)), "hip": mat.apply(lay["H"]),
        "head_w": s["hw"] * st.get("scale", 1.0), "head_h": s["hh"] * st.get("scale", 1.0),
    }


# ===================================================================== camera
FANCY_BG = {"drama", "rays", "gloom", "shock", "love"}
_FANCY = {"drama": ("#fff0e0", "#f2b8a0", "#f7c9b3"), "rays": ("#fff8c4", "#ffc94d", "#ffdc73"),
          "gloom": ("#a9b4d6", "#4b5682", "#5d6894"), "shock": ("#f3e0ff", "#9d6bd9", "#b48ae6"),
          "love": ("#ffe6ef", "#ff8fb1", "#ffa8c4")}


def fancy_bg(size, kind, t):
    """Close-up emotion backdrop: radial gradient + slowly turning sunburst rays (gloom: falling streaks)."""
    inner, outer, ray = _FANCY[kind]
    img = radial_bg(size, inner, outer).convert("RGB")
    W, H = size
    d = ImageDraw.Draw(img, "RGBA")
    cx, cy = W / 2, H * 0.42
    R = math.hypot(W, H)
    if kind == "gloom":
        for i in range(26):
            x = (i * 97 + t * 40) % W
            y = (i * 211 + t * 900) % (H + 300) - 300
            d.line([(x, y), (x - 20, y + 140)], fill=(255, 255, 255, 60), width=max(2, W // 300))
        return img
    rc = tuple(int(ray[i:i + 2], 16) for i in (1, 3, 5))
    n = 18
    for i in range(n):
        a0 = math.radians(i * 360 / n + t * 8)
        a1 = a0 + math.radians(360 / n / 2)
        d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R), (cx + math.cos(a1) * R, cy + math.sin(a1) * R)],
                  fill=rc + (110,))
    return img


def camera_view(shot, cams_targets, W, H, tl):
    cam = shot.get("cam", {}) or {}
    frame = cam.get("frame", "wide")
    aspect = H / W
    on = cam.get("on")
    targets = cams_targets
    if frame == "wide" and not on:
        vw = cam.get("w", 860.0)
        cx = cam.get("x", 500.0)
        cy = GROUND - (0.70 - 0.5) * vw * aspect
    else:
        ids = on if isinstance(on, list) else [on]
        pts = [targets[i] for i in ids if i in targets]
        if isinstance(on, (list, tuple)) and len(on) == 2 and all(isinstance(v, (int, float)) for v in on):
            pts = [{"head": (on[0], on[1]), "feet": (on[0], GROUND), "chest": (on[0], on[1]), "head_w": 118, "head_h": 150}]
        if not pts:
            pts = [{"head": (500, 640), "feet": (500, GROUND), "chest": (500, 780), "head_w": 118, "head_h": 150}]
        hx = sum(p["head"][0] for p in pts) / len(pts)
        hy = sum(p["head"][1] for p in pts) / len(pts)
        hw = max(p["head_w"] for p in pts)
        span = max(p["head"][0] for p in pts) - min(p["head"][0] for p in pts)
        if frame == "xclose":
            vw = hw * 1.75
            cx, cy = hx, hy + 0.02 * vw * aspect
        elif frame == "close":
            vw = max(hw * 2.9, span + hw * 2.2)
            cx, cy = hx, hy + 0.13 * vw * aspect
        elif frame == "medium":
            vw = max(hw * 4.4, span + hw * 3)
            fy = sum(p["feet"][1] for p in pts) / len(pts)
            cx, cy = hx, (hy + fy) / 2 - 0.02 * vw * aspect
        elif frame == "full":
            vw = max(640.0, span + 420)
            fy = sum(p["feet"][1] for p in pts) / len(pts)
            cx, cy = hx, fy - (0.78 - 0.5) * vw * aspect
        else:  # wide centred on targets
            vw = cam.get("w", 860.0)
            cx = hx
            cy = GROUND - (0.70 - 0.5) * vw * aspect
        cx += cam.get("dx", 0.0)
        cy += cam.get("dy", 0.0)
    if "x" in cam and frame != "wide":
        cx = cam["x"]
    if "y" in cam:
        cy = cam["y"]
    if "w" in cam and frame != "wide":
        vw = cam["w"]
    dur = shot["dur"]
    z = cam.get("zoom", [1.0, 1.035])
    if isinstance(z, (int, float)):
        z = [z, z]
    k = ease(cam.get("ease", "inout"))(tl / dur if dur > 0 else 1)
    zoom = lerp(z[0], z[1], k)
    if cam.get("punch"):  # quick zoom punch at t
        pt = cam["punch"] if isinstance(cam["punch"], (int, float)) else 0.0
        d = tl - pt
        if d >= 0:
            zoom *= 1 + 0.12 * math.exp(-10 * d)
    pan = cam.get("pan")
    if pan:
        cx += lerp(pan[0][0], pan[1][0], k)
        cy += lerp(pan[0][1], pan[1][1], k)
    vw = vw / zoom
    return cx, cy, vw


def camera_shake(shot, tl, gt):
    cam = shot.get("cam", {}) or {}
    sx = sy = 0.0
    for sh in cam.get("shake", []) or []:
        t0, d, amp = (list(sh) + [0.3, 12])[:3]
        if t0 <= tl <= t0 + d:
            k = 1 - (tl - t0) / d
            r = random.Random(int(gt * 60))
            sx += r.uniform(-1, 1) * amp * k
            sy += r.uniform(-1, 1) * amp * k
    return sx, sy


# ===================================================================== render
class Renderer:
    def __init__(self, story, quality="final"):
        self.story = story
        W, H = story["size"]
        if quality == "draft":
            W, H = W // 2, H // 2
            self.ss = 1.5
        elif quality == "preview":
            W, H = W // 2, H // 2
            self.ss = 1.0
        else:
            self.ss = 2.0
        self.W, self.H = W, H
        self.SW, self.SH = int(W * self.ss), int(H * self.ss)
        self.cast = {cid: Character(cid, spec) for cid, spec in story["cast"].items()}
        self.fps = story["fps"]
        self.starts = []
        t = 0.0
        for sh in story["shots"]:
            self.starts.append(t)
            t += sh["dur"]
        self.total = t
        self._target_cache = {}

    # --------------------------------------------------------------- helpers
    def shot_at(self, gt):
        for i in range(len(self.starts) - 1, -1, -1):
            if gt >= self.starts[i] - 1e-9:
                return i, gt - self.starts[i]
        return 0, 0.0

    def chars_in(self, shot, tl, gt):
        out = {}
        for cid, beats in (shot.get("chars") or {}).items():
            ch = self.cast[cid]
            beats = sorted(beats, key=lambda b: b.get("t", 0.0))
            st = eval_char(ch, beats, tl, gt, self.fps)
            front = st["face"] == 0
            lay = ch.layout(st["pa"], st["pb"], st["pk"], front=front)
            rng = random.Random(int(gt * 1000) + shash(cid) % 1000)
            mat = char_matrix(ch, st, lay, rng)
            out[cid] = (ch, st, lay, mat, world_points(ch, st, lay, mat))
        return out

    def targets(self, idx, shot):
        if idx in self._target_cache:
            return self._target_cache[idx]
        cam = shot.get("cam") or {}
        t0 = cam.get("at", 0.0)
        cs = self.chars_in(shot, t0, self.starts[idx] + t0)
        tg = {cid: v[4] for cid, v in cs.items()}
        self._target_cache[idx] = tg
        return tg

    # ---------------------------------------------------------------- frame
    def render(self, gt):
        story = self.story
        idx, tl = self.shot_at(gt)
        shot = story["shots"][idx]
        setting = shot.get("setting", story.get("setting", "plain"))
        cam = shot.get("cam") or {}
        bgname = cam.get("bg", SETTING_BG.get(setting, story.get("bg", "cream")))
        W, H, SW, SH = self.W, self.H, self.SW, self.SH
        # background
        vivid = story.get("style", "vivid") == "vivid"
        if bgname in FANCY_BG and vivid:
            img = fancy_bg((SW, SH), bgname, gt)
        elif bgname in FANCY_BG:
            img = radial_bg((SW, SH), DRAMA[0], DRAMA[1]).convert("RGB")
        elif isinstance(bgname, (list, tuple)):
            img = radial_bg((SW, SH), bgname[0], bgname[1]).convert("RGB")
        else:
            img = Image.new("RGB", (SW, SH), bg_color(bgname)[:3])
        chars = self.chars_in(shot, tl, gt)
        if cam.get("track"):
            tg = {cid: v[4] for cid, v in chars.items()}
        else:
            tg = self.targets(idx, shot)
        cx, cy, vw = camera_view(shot, tg, SW, SH, tl)
        shx, shy = camera_shake(shot, tl, gt)
        if vivid and cam.get("drift", True):
            # living camera: slow push-in + gentle hand-held sway
            if "zoom" not in cam:
                vw /= 1 + 0.035 * clamp(tl / max(shot["dur"], 0.1))
            shx += 3.0 * math.sin(gt * 0.9 + idx)
            shy += 2.0 * math.sin(gt * 1.3 + idx * 2)
        s = SW / vw
        cam_m = M.T(SW / 2 + shx * self.ss, SH / 2 + shy * self.ss) @ M.S(s) @ M.T(-cx, -cy)
        pen = Pen(img, cam_m)
        if bgname not in FANCY_BG and setting and not cam.get("no_setting"):
            dark = bgname in ("night", "dark")
            if dark and setting != "night":
                pen.alpha = 0.18
            if vivid:
                draw_vivid(pen, setting, gt)
            else:
                draw_setting(pen, setting, gt)
            pen.alpha = 1.0
        # shadows
        for cid, (ch, st, lay, mat, wp) in chars.items():
            if st.get("opacity", 1) <= 0:
                continue
            fx_, fy_ = st["x"], GROUND if st["y"] >= GROUND - 400 else st["y"]
            lift = st.get("arc", 0) + lay["pose"].get("lift", 0) * ch.s["leg"]
            k = max(0.35, 1 - lift / 400)
            a = 0.09 * st.get("opacity", 1) * (0.5 if ch.s.get("ghost") else 1)
            for j, f in enumerate((1.3, 1.0, 0.7)):
                pen.ellipse(fx_ + 6, fy_ + 2, 66 * f * k * st.get("scale", 1), 10 * f * k * st.get("scale", 1), 0,
                            fill=(110, 100, 70, int(255 * a)), outline=None)
        props = shot.get("props") or []
        self._props(pen, props, tl, gt, front=False)
        # characters: ghosts first on a layer
        order = sorted(chars.items(), key=lambda kv: (kv[1][1].get("z", 0), 0 if kv[1][0].s.get("ghost") else 1))
        for cid, (ch, st, lay, mat, wp) in order:
            op = st.get("opacity", 1.0) * (ch.s.get("ghost_opacity", 0.42) if ch.s.get("ghost") else 1.0)
            if op <= 0.01:
                continue
            if op < 0.99:
                layer = new_layer((SW, SH))
                lp = Pen(layer, cam_m)
                self._draw_char(lp, ch, st, lay, mat, gt)
                composite(img, layer, op)
            else:
                self._draw_char(pen, ch, st, lay, mat, gt)
        self._props(pen, props, tl, gt, front=True)
        # automatic emotion / action symbols
        if vivid and story.get("auto_fx", True) and shot.get("auto_fx", True):
            for cid, (ch, st, lay, mat, wp) in order:
                if st.get("opacity", 1.0) > 0.5 and not ch.s.get("ghost"):
                    emofx.draw_char_fx(pen, ch, st, wp, gt)
        # world fx
        for i, f in enumerate(shot.get("fx") or []):
            if f["type"] in FX.SCREEN_FX:
                continue
            d = f.get("dur", FX.DEFAULT_DUR.get(f["type"], 0.8))
            if f["t"] <= tl <= f["t"] + d:
                ff = dict(f)
                if "on" in f and f["on"] in chars:
                    wp = chars[f["on"]][4]
                    anchor = f.get("at", "head_top")
                    p = wp.get(anchor, wp["head_top"])
                    ff["x"] = p[0] + f.get("dx", 0)
                    ff["y"] = p[1] + f.get("dy", 0)
                ff.setdefault("x", 500)
                ff.setdefault("y", 700)
                FX.draw_world_fx(pen, ff, (tl - f["t"]) / d, gt, rng_seed=i * 31 + idx)
        # downscale
        out = img.resize((W, H), Image.LANCZOS) if self.ss != 1.0 else img
        od = ImageDraw.Draw(out, "RGBA")
        for i, f in enumerate(shot.get("fx") or []):
            if f["type"] not in FX.SCREEN_FX:
                continue
            d = f.get("dur", FX.DEFAULT_DUR.get(f["type"], 0.8))
            if f["t"] <= tl <= f["t"] + d:
                FX.draw_screen_fx(od, (W, H), f, (tl - f["t"]) / d, gt, rng_seed=i)
        # overlays
        to_screen = lambda p: ((cam_m.apply(p)[0]) / self.ss, (cam_m.apply(p)[1]) / self.ss)
        self._bubbles(out, shot, chars, tl, to_screen, top=0.08)
        self._texts(out, shot, tl, gt)
        return out.convert("RGB")

    def _draw_char(self, pen, ch, st, lay, mat, gt):
        pen.push(mat)
        world_from_char = mat

        def hand_cb(side, hp):
            h = st.get("hold_" + side)
            if not h:
                return
            pen.push(M())  # keep matrix; compute world point
            wpos = world_from_char.apply(hp)
            pen.pop()
            saved = pen.stack
            pen.stack = saved[:1]  # camera only
            fs = st["face"] if st["face"] else 1
            draw_prop(pen, h["prop"], wpos[0] + h.get("dx", 0) * fs, wpos[1] + h.get("dy", 0),
                      h.get("scale", 1.0) * st.get("scale", 1.0), h.get("rot", 0) * fs, gt, flip=fs,
                      text=h.get("text"), font_fn=lambda px: font("bold", px), grip=True)
            pen.stack = saved

        ch.draw(pen, lay, st, hand_cb)
        pen.pop()

    def _props(self, pen, props, tl, gt, front):
        for p in props:
            if bool(p.get("front", False)) != front:
                continue
            x, y = p.get("x", 500), p.get("y", GROUND)
            rot, sc, op = p.get("rot", 0), p.get("scale", 1.0), p.get("opacity", 1.0)
            prev = dict(t=0.0, x=x, y=y, rot=rot, scale=sc, opacity=op)
            for k in sorted(p.get("keys", []), key=lambda k: k["t"]):
                if tl < k["t"]:
                    t0 = prev["t"]
                    if k.get("tween", True) and k["t"] > t0:
                        u = ease(k.get("ease", "inout"))((tl - t0) / (k["t"] - t0))
                        if tl < t0:
                            u = 0
                        x = lerp(prev["x"], k.get("x", prev["x"]), u)
                        y = lerp(prev["y"], k.get("y", prev["y"]), u)
                        if k.get("arc"):
                            y -= k["arc"] * 4 * u * (1 - u)
                        rot = lerp(prev["rot"], k.get("rot", prev["rot"]), u)
                        sc = lerp(prev["scale"], k.get("scale", prev["scale"]), u)
                        op = lerp(prev["opacity"], k.get("opacity", prev["opacity"]), u)
                    break
                prev = dict(t=k["t"], x=k.get("x", prev["x"]), y=k.get("y", prev["y"]), rot=k.get("rot", prev["rot"]),
                            scale=k.get("scale", prev["scale"]), opacity=k.get("opacity", prev["opacity"]))
                x, y, rot, sc, op = prev["x"], prev["y"], prev["rot"], prev["scale"], prev["opacity"]
            if tl < p.get("from", -1) or tl > p.get("until", 1e9) or op <= 0.01:
                continue
            pen.alpha = op
            draw_prop(pen, p["type"], x, y, sc, rot, gt, flip=p.get("flip", 1), text=p.get("text"),
                      font_fn=lambda px: font("bold", px))
            pen.alpha = 1.0

    # ------------------------------------------------------------- overlays
    def _bubbles(self, img, shot, chars, tl, to_screen, top=0.08):
        items = list(shot.get("bubbles") or [])
        for cid, beats in (shot.get("chars") or {}).items():
            for b in beats:
                if "say" in b:
                    items.append({"t": b.get("t", 0), "dur": max(0.9, b["say_dur"] + 0.3) if "say_dur" in b else max(0.9, len(b["say"]) * 0.07),
                                  "on": cid, "text": b["say"], "kind": b.get("bubble", "say")})
        for bb in items:
            t0, d = bb.get("t", 0), bb.get("dur", 1.2)
            if not (t0 <= tl <= t0 + d) or bb.get("on") not in chars:
                continue
            wp = chars[bb["on"]][4]
            ax, ay = to_screen(wp["head_top"])
            hx, hy = to_screen(wp["head"])
            avoid = []
            for oc, ov in chars.items():
                if oc == bb["on"]:
                    continue
                ox, oy = to_screen(ov[4]["head"])
                otx, oty = to_screen(ov[4]["head_top"])
                r = max(abs(oy - oty), 10)
                avoid.append((ox - r * 1.05, oty - r * 0.45, ox + r * 1.05, oy + r * 0.9))
            draw_bubble(img, bb["text"], (ax, ay), (tl - t0), bb.get("kind", "say"), self.W, self.H,
                        side=bb.get("side"), size=bb.get("size", 1.0), head_x=hx, top=top, head_y=hy, avoid=avoid)

    def _texts(self, img, shot, tl, gt):
        story = self.story
        W, H = self.W, self.H
        for tx in shot.get("text") or []:
            t0, d = tx.get("t", 0), tx.get("dur", shot["dur"])
            if t0 <= tl <= t0 + d:
                draw_caption(img, tx["text"], tx.get("pos", "top"), tl - t0, W, H,
                             style=tx.get("style", "outline"), size=tx.get("size", 1.0), color=tx.get("color"))
        for c in story.get("captions") or []:
            if c["t0"] <= gt <= c["t1"]:
                draw_caption(img, c["text"], c.get("pos", "lower"), gt - c["t0"], W, H, style="outline", size=0.85, pop=False)
        brand = story.get("brand", {})
        outro = story.get("outro")
        if outro and outro.get("text"):
            od = outro.get("dur", 3.0)
            if gt >= self.total - od:
                draw_outro(img, outro, gt - (self.total - od), W, H, brand.get("handle", ""))
        if brand.get("handle") and brand.get("watermark", True):
            f = font("bold", int(W * 0.03))
            d = ImageDraw.Draw(img, "RGBA")
            d.text((W / 2, H * brand.get("watermark_y", 0.725)), brand["handle"], font=f, fill=(255, 255, 255, 170),
                   anchor="mm", stroke_width=max(2, int(W * 0.003)), stroke_fill=(40, 36, 30, 150))


# ================================================================ text boxes
import re as _re
_EMOJI = _re.compile("[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D\u2B00-\u2BFF]+")


def clean_text(s):
    return _re.sub(r"\s{2,}", " ", _EMOJI.sub("", str(s))).strip()


def wrap(text, f, maxw, draw):
    text = clean_text(text)
    lines = _greedy(text, f, maxw, draw)
    if len(lines) > 1:
        lo, hi = maxw * 0.4, maxw
        for _ in range(12):
            mid = (lo + hi) / 2
            if len(_greedy(text, f, mid, draw)) <= len(lines):
                hi = mid
            else:
                lo = mid
        lines = _greedy(text, f, hi + 1, draw)
    return lines


def _greedy(text, f, maxw, draw):
    lines = []
    for para in str(text).split("\n"):
        words = para.split(" ")
        cur = ""
        for w in words:
            test = (cur + " " + w).strip()
            if draw.textlength(test, font=f) <= maxw or not cur:
                cur = test
            else:
                lines.append(cur)
                cur = w
        lines.append(cur)
    return lines


def draw_caption(img, text, pos, t, W, H, style="box", size=1.0, color=None, pop=True):
    d = ImageDraw.Draw(img, "RGBA")
    sc = ease_out_back(clamp(t / 0.22)) if pop else 1.0
    if sc <= 0.02:
        return
    px = int(W * 0.064 * size * (0.85 + 0.15 * sc))
    f = font("bold", px)
    lines = wrap(text, f, W * 0.82, d)
    lh = px * 1.18
    ys = {"top": 0.17, "upper": 0.27, "center": 0.45, "lower": 0.78, "bottom": 0.8}.get(pos, 0.17) * H
    total = lh * len(lines)
    y0 = ys - total / 2
    if style == "box":
        wmax = max(d.textlength(l, font=f) for l in lines)
        pad = px * 0.45
        box = (W / 2 - wmax / 2 - pad, y0 - pad * 0.7, W / 2 + wmax / 2 + pad, y0 + total + pad * 0.5)
        d.rounded_rectangle((box[0] + 6, box[1] + 8, box[2] + 6, box[3] + 8), radius=int(px * 0.5), fill=(40, 36, 30, 60))
        d.rounded_rectangle(box, radius=int(px * 0.5), fill=(255, 255, 255, 245), outline=(30, 28, 25, 255), width=max(3, px // 14))
        for i, l in enumerate(lines):
            d.text((W / 2, y0 + lh * i + lh / 2), l, font=f, fill=hexc(color or "#1e1c19"), anchor="mm")
    else:
        for i, l in enumerate(lines):
            d.text((W / 2, y0 + lh * i + lh / 2), l, font=f, fill=hexc(color or "#ffffff"), anchor="mm",
                   stroke_width=max(4, px // 9), stroke_fill=(25, 22, 20, 255))


def draw_bubble(img, text, anchor, t, kind, W, H, side=None, size=1.0, head_x=None, top=0.08, head_y=None,
                avoid=None):
    d = ImageDraw.Draw(img, "RGBA")
    sc = ease_out_back(clamp(t / 0.16))
    if sc <= 0.05:
        return
    px = int(W * 0.06 * size * (1.25 if kind == "shout" else 1.0))
    f = font("bold", max(8, int(px * sc)))
    lines = wrap(text, f, W * 0.5, d)
    lh = f.size * 1.16
    tw = max(d.textlength(l, font=f) for l in lines)
    th = lh * len(lines)
    pad = f.size * 0.6
    bw, bh = tw + pad * 2, th + pad * 1.4
    ax, ay = anchor
    if side is None:
        side = 1 if ax < W / 2 else -1
    bx = ax + side * bw * 0.25 - bw / 2
    by = ay - bh - H * 0.035
    bx = max(W * 0.04, min(W * 0.96 - bw, bx))
    pad_top = bh * 0.25 if kind == "shout" else 0
    if by < H * top + pad_top and head_x is not None and head_y is not None:
        # no room above the head: park the bubble beside it, tail pointing at the face
        hr = max(abs(head_y - ay), 20)
        side_x = 1 if head_x < W / 2 else -1
        bx = head_x + side_x * (hr * 0.95) - (0 if side_x > 0 else bw)
        by = max(H * top + pad_top, head_y - hr * 0.9 - bh * 0.3)
        ax, ay = head_x + side_x * hr * 0.6, head_y - hr * 0.2
        if bx < W * 0.03 or bx + bw > W * 0.97:
            bx = max(W * 0.03, min(W * 0.97 - bw, bx))
    by = max(H * top + pad_top, min(H * 0.8 - bh, by))
    if avoid:
        # keep other characters' faces visible: move the bubble to the nearest free spot
        def hits(x, y):
            return any(x < o[2] and x + bw > o[0] and y < o[3] and y + bh > o[1] for o in avoid)
        if hits(bx, by):
            xs = [bx] + [o[2] + W * 0.012 for o in avoid] + [o[0] - bw - W * 0.012 for o in avoid]
            ys = [by] + [o[1] - bh - H * 0.012 for o in avoid] + [o[3] + H * 0.012 for o in avoid]
            ylo, yhi = H * top + pad_top, H * 0.8 - bh
            best = None
            for x in xs:
                for y in ys:
                    if not (W * 0.03 <= x <= W * 0.97 - bw and ylo <= y <= yhi) or hits(x, y):
                        continue
                    if head_x is not None and head_y is not None and \
                            x < head_x + 1 and x + bw > head_x - 1 and y < head_y and y + bh > ay:
                        continue  # don't cover the speaker's own face either
                    dist = abs(x - bx) + abs(y - by) * 1.2
                    if best is None or dist < best[0]:
                        best = (dist, x, y)
            if best:
                bx, by = best[1], best[2]
    box = (bx, by, bx + bw, by + bh)
    ink = (30, 28, 25, 255)
    lw = max(3, int(W * 0.005))
    tail_base_x = min(max(ax, box[0] + bw * 0.2), box[2] - bw * 0.2)
    if kind == "think":
        d.ellipse((box[0] - pad * 0.3, box[1] - pad * 0.3, box[2] + pad * 0.3, box[3] + pad * 0.3), fill=(255, 255, 255, 250), outline=ink, width=lw)
        for i, r in enumerate((pad * 0.45, pad * 0.3)):
            cxp = lerp(tail_base_x, ax, 0.4 + i * 0.3)
            cyp = lerp(box[3] + pad * 0.3, ay, 0.4 + i * 0.3)
            d.ellipse((cxp - r, cyp - r, cxp + r, cyp + r), fill=(255, 255, 255, 250), outline=ink, width=lw)
    elif kind == "shout":
        cx, cy = (box[0] + box[2]) / 2, (box[1] + box[3]) / 2
        pts = []
        n = 22
        for i in range(n):
            a = 2 * math.pi * i / n
            r = 1.0 if i % 2 == 0 else 0.82
            pts.append((cx + math.cos(a) * bw * 0.62 * r, cy + math.sin(a) * bh * 0.75 * r))
        tail = [(tail_base_x - 18, box[3] - 4), (ax, ay - 6), (tail_base_x + 18, box[3] - 4)]
        d.polygon(tail, fill=(255, 255, 255, 255), outline=ink)
        d.polygon(pts, fill=(255, 250, 225, 255), outline=ink, width=lw)
    else:
        tail = [(tail_base_x - bw * 0.07, box[3] - 2), (lerp(tail_base_x, ax, 0.75), ay - H * 0.008), (tail_base_x + bw * 0.07, box[3] - 2)]
        d.polygon(tail, fill=(255, 255, 255, 255))
        d.line([tail[0], tail[1], tail[2]], fill=ink, width=lw, joint="curve")
        d.rounded_rectangle(box, radius=int(f.size * 0.7), fill=(255, 255, 255, 255), outline=ink, width=lw)
        d.polygon([(tail[0][0] + lw, tail[0][1] - lw * 1.5), (tail[1][0], tail[1][1] - lw * 2), (tail[2][0] - lw, tail[2][1] - lw * 1.5)], fill=(255, 255, 255, 255))
    for i, l in enumerate(lines):
        d.text(((box[0] + box[2]) / 2, box[1] + pad * 0.7 + lh * i + lh / 2), l, font=f, fill=ink, anchor="mm")


def draw_outro(img, outro, t, W, H, handle):
    """End-card CTA: fades in once (0.2s), then stays perfectly still until the last frame."""
    d = ImageDraw.Draw(img, "RGBA")
    k = clamp(t / 0.2)
    a = int(255 * k)
    px = int(W * 0.05 * outro.get("size", 1.0))
    f = font("bold", px)
    text = outro["text"].replace("{handle}", handle)
    lines = wrap(text, f, W * 0.8, d)
    lh = px * 1.22
    tag = outro.get("tag")
    tf = font("bold", int(px * 0.78))
    tw = max(d.textlength(l, font=f) for l in lines)
    pad = px * 0.55
    box_h = lh * len(lines) + pad * 1.3 + (px * 1.25 if tag else 0)
    cy = H * outro.get("y", 0.80)
    x0, x1 = W / 2 - tw / 2 - pad, W / 2 + tw / 2 + pad
    y0 = cy - box_h / 2
    ink = (30, 28, 25, a)
    d.rounded_rectangle((x0 + 6, y0 + 8, x1 + 6, y0 + box_h + 8), radius=int(px * 0.5), fill=(0, 0, 0, int(40 * k)))
    d.rounded_rectangle((x0, y0, x1, y0 + box_h), radius=int(px * 0.5), fill=(255, 255, 255, int(245 * k)),
                        outline=ink, width=max(3, int(W * 0.005)))
    y = y0 + pad * 0.65 + lh / 2
    for i, l in enumerate(lines):
        d.text((W / 2, y + i * lh), l, font=f, fill=ink, anchor="mm")
    if tag:
        tw2 = d.textlength(tag, font=tf)
        ty = y + len(lines) * lh - lh / 2 + px * 0.75
        d.rounded_rectangle((W / 2 - tw2 / 2 - px * 0.45, ty - px * 0.5, W / 2 + tw2 / 2 + px * 0.45, ty + px * 0.5),
                            radius=int(px * 0.3), fill=(226, 72, 60, a))
        d.text((W / 2, ty), tag, font=tf, fill=(255, 255, 255, a), anchor="mm")
