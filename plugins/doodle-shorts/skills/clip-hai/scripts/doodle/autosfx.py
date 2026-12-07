"""Derive sound effects from what actually happens in the story.

Reads every shot and produces timed SFX events for: pose changes (slip, fall,
jump, throw, sit...), footsteps synced to walk/run cycles, props flying and
landing, animals entering, camera cuts to close-ups, camera shakes, speech
bubbles, visual fx and outro. Explicit ``sfx`` in the story always win:
auto events too close to a stronger event are dropped so nothing stacks.

Turn it off per story with ``"auto_sfx": false``, per shot with
``"auto_sfx": false`` on the shot, per beat with ``"sfx": false``, per prop or
fx with ``"sfx": false`` (or ``"sfx": "name"`` to pick the sound).
"""
from __future__ import annotations

import math

# pose entered -> (sfx, volume, delay)
POSE_SFX = {
    "slip": ("slip", 0.7, 0.0), "fall_fwd": ("thud", 0.85, 0.18), "lie": ("thud", 0.8, 0.05),
    "lie_front": ("thud", 0.8, 0.05), "faint": ("thud", 0.7, 0.25), "sit_ground": ("thud_soft", 0.7, 0.04),
    "jump": ("boing", 0.45, 0.0), "throw": ("whoosh", 0.6, 0.0), "throw_windup": ("swish", 0.35, 0.0),
    "kick": ("whoosh_short", 0.6, 0.0), "slap": ("slap", 0.85, 0.06), "push": ("whoosh_short", 0.45, 0.0),
    "stomp": ("thud", 0.6, 0.05), "hands_up": ("swish", 0.22, 0.0), "cower": ("swish", 0.25, 0.0),
    "crouch": ("swish", 0.3, 0.0), "pick_up": ("swish", 0.2, 0.0), "eat": ("chomp", 0.5, 0.15),
    "stunned": ("bonk", 0.35, 0.0), "flex": ("swish", 0.25, 0.0), "bow": ("swish", 0.2, 0.0),
    "point": ("swish", 0.15, 0.0), "point_laugh": ("swish", 0.15, 0.0), "dance": ("swish", 0.2, 0.0),
}
SHOCK_EXPR = {"shock", "surprised", "scared", "panic"}
STRIDE_HZ = {"walk": 1.6, "run": 2.6, "panic_run": 3.0, "sneak": 1.1}
# prop landing/hit sounds
PROP_HIT = {
    "poop": "splat", "egg": "splat", "cake": "splat", "ice_cream": "splat", "burger": "splat",
    "water_splash": "water_splash", "pan": "pan_hit", "pot": "pan_hit", "rock": "thud", "book": "thud",
    "shoe": "bonk", "slipper": "slap", "ball": "boing", "banana_peel": "slip", "glass": "glass",
    "bottle": "glass", "hammer": "bonk", "phone": "thud", "bomb": "explosion", "coin": "cash",
    "money": "cash", "balloon": "pop", "gift": "thud", "chair": "thud", "toilet_paper": "swish",
    "banana": "splat",
}
ANIMAL = {"dog": ("bark", "paw"), "cat": ("meow", None), "bird": ("tweet", "flap"), "chicken": ("cluck", None)}
FX_SFX = {
    "impact": "punch", "text_pop": "pop", "dust": "poof", "poof": "poof", "smoke": "poof", "sparkle": "sparkle",
    "stars": "tweet", "splash": "water_splash", "flash": "whoosh_short", "lightbulb": "ding", "confetti": "tada",
    "fart_cloud": "fart", "exclaim": "shock", "question": "blip", "hearts": "sparkle", "shock_lines": "shock",
    "dollar": "cash", "anger": "bonk", "skull": "bonk", "ghost": "slide_up", "motion_lines": "whoosh_short",
    "speed_lines": "swish", "sweat_fly": "swish", "zzz": "snore", "fire": "whoosh",
}
FX_VOL = {"text_pop": 0.4, "stars": 0.35, "sparkle": 0.4, "hearts": 0.35, "exclaim": 0.5, "question": 0.4,
          "speed_lines": 0.4, "sweat_fly": 0.25, "motion_lines": 0.4}

PRIO = {"explicit": 4, "fx": 3, "hit": 3, "pose": 2, "cam": 1, "foley": 0}


def _pk(p):
    """Custom dict poses get a name that matches no table (no auto sound, no footsteps)."""
    return "custom:" + str(p.get("base", "")) if isinstance(p, dict) else p


def _pan(x):
    return max(-0.6, min(0.6, (x - 500) / 800))


def _prop_track(p):
    """List of (t, x, y) keyframes including the base position."""
    pts = [(0.0, p.get("x", 500), p.get("y", 1000))]
    for k in sorted(p.get("keys", []), key=lambda k: k["t"]):
        pts.append((k["t"], k.get("x", pts[-1][1]), k.get("y", pts[-1][2])))
    return pts


def auto_events(story, starts):
    if not story.get("auto_sfx", True):
        return []
    ev = []

    def add(t, name, vol, pan=0.0, kind="pose", **kw):
        ev.append(dict(t=t, name=name, vol=vol, pan=pan, kind=kind, **kw))

    shots = story["shots"]
    prev_frame = None
    for si, sh in enumerate(shots):
        T0, D = starts[si], sh["dur"]
        cam = sh.get("cam") or {}
        frame = cam.get("frame", "wide")
        for s in sh.get("sfx") or []:
            add(T0 + s.get("t", 0), s["name"], 0, kind="explicit")  # marker only (placed by build_mix)
        if sh.get("auto_sfx", True) is False:
            prev_frame = frame
            continue
        # ---- camera
        if si > 0 and frame != prev_frame:
            if frame in ("close", "xclose"):
                add(T0 - 0.05, "swish", 0.32, kind="cam")
            elif prev_frame in ("close", "xclose"):
                add(T0 - 0.04, "swish", 0.2, kind="cam")
        if frame == "xclose" and sh.get("cut_sfx", True):
            add(T0, "boom", 0.4, kind="cam")
        for sk in cam.get("shake") or []:
            if isinstance(sk, (list, tuple)) and sk and sk[0] > 0.02:
                add(T0 + sk[0], "thud_soft", 0.35, kind="cam")
        prev_frame = frame
        # ---- characters
        for cid, beats in (sh.get("chars") or {}).items():
            pose, expr, x = None, None, 500.0
            # carry previous shot state so a held pose at t=0 is not re-triggered
            if si > 0:
                for b in (shots[si - 1].get("chars") or {}).get(cid, []):
                    pose = _pk(b.get("pose")) or pose
                    expr = b.get("expr", expr)
            bs = sorted(beats, key=lambda b: b.get("t", 0))
            for bi, b in enumerate(bs):
                t = b.get("t", 0.0)
                x = b.get("x", x)
                if b.get("sfx") is False:
                    pose = _pk(b.get("pose")) or pose
                    expr = b.get("expr", expr)
                    continue
                np_ = _pk(b.get("pose"))
                if np_ and np_ != pose and np_ in POSE_SFX and not (t == 0 and si == 0 and np_ in ("eat", "point")):
                    nm, v, dl = POSE_SFX[np_]
                    if not (t == 0 and np_ in ("hands_up", "swish", "point", "point_laugh", "bow", "dance", "eat")):
                        add(T0 + t + dl, nm, v, _pan(x))
                ne = b.get("expr")
                if ne in SHOCK_EXPR and expr not in SHOCK_EXPR and t > 0.01 and not b.get("vocal"):
                    add(T0 + t, "shock", 0.4, _pan(x))
                if b.get("bounce") and np_ not in POSE_SFX:
                    add(T0 + t, "thud_soft", 0.3, _pan(x))
                # footsteps
                cyc = np_ or pose
                if cyc in STRIDE_HZ:
                    t_end = D
                    for nb in bs[bi + 1:]:
                        if nb.get("pose") and _pk(nb["pose"]) != cyc:
                            t_end = nb.get("t", D)
                            break
                    if "move_to" in b:
                        t_end = min(t_end, t + float(b.get("dur", 0.6)))
                    hz = STRIDE_HZ[cyc] * float(b.get("speed", 1.0))
                    period = 1.0 / (2 * hz)
                    g0 = T0 + t
                    k = math.ceil(g0 / period)
                    while k * period < T0 + t_end - 0.02:
                        tt = k * period
                        if cyc == "sneak":
                            add(tt, "tip", 0.35, _pan(x), kind="foley", f=880 if k % 2 else 740)
                        else:
                            add(tt, "step", 0.28 if cyc == "walk" else 0.34, _pan(x), kind="foley")
                        k += 1
                    if cyc in ("run", "panic_run") and "move_to" in b:
                        tx = b["move_to"][0]
                        if tx is not None and abs(tx - x) > 250:
                            add(T0 + t, "zip", 0.35, _pan(x))
                pose = np_ or pose
                expr = ne or expr
                if b.get("say"):
                    add(T0 + t - 0.02, "blip", 0.16, _pan(x), kind="foley")
        # ---- props
        for p in sh.get("props") or []:
            if p.get("sfx") is False:
                continue
            kind = p.get("type")
            pts = _prop_track(p)
            t_from = max(p.get("from", 0.0), 0.0)
            if kind in ANIMAL:
                call, move = ANIMAL[kind]
                if "call_at" in p:
                    t_call = float(p["call_at"])
                elif t_from > 0:
                    t_call = t_from
                else:  # first moment the animal is on screen
                    t_call = 0.0
                    for (ta, xa, _), (tb, xb, _) in zip(pts, pts[1:]):
                        if not (-60 <= xa <= 1060) and tb > ta:
                            for i in range(1, 21):
                                u = i / 20
                                if -60 <= xa + (xb - xa) * u <= 1060:
                                    t_call = ta + (tb - ta) * u
                                    break
                            break
                add(T0 + max(0.0, t_call), call, 0.55, _pan(pts[0][1]), kind="hit")
                if move:
                    for (ta, xa, ya), (tb, xb, yb) in zip(pts, pts[1:]):
                        if tb - ta > 0.05 and math.hypot(xb - xa, yb - ya) / (tb - ta) > 300:
                            if move == "flap":
                                add(T0 + ta, "flap", 0.3, _pan(xa), kind="foley", dur=min(1.2, tb - ta))
                            else:
                                k = ta
                                while k < tb:
                                    add(T0 + k, "paw", 0.3, _pan(xa), kind="foley")
                                    k += 0.11
                continue
            moved = False
            for (ta, xa, ya), (tb, xb, yb) in zip(pts, pts[1:]):
                if tb - ta < 0.04 or ta < t_from - 0.01:
                    continue
                v = math.hypot(xb - xa, yb - ya) / (tb - ta)
                if v > 600:
                    moved = True
                    add(T0 + ta, "whoosh" if tb - ta > 0.3 else "whoosh_short", 0.45, _pan(xa), kind="pose")
            if moved and isinstance(p.get("sfx"), str):
                land = p["sfx"]
            else:
                land = PROP_HIT.get(kind)
            if moved and land:
                t_land = p.get("until", pts[-1][0])
                if t_land < D:
                    add(T0 + t_land, land, 0.7, _pan(pts[-1][1]), kind="hit")
        # ---- visual fx
        for f in sh.get("fx") or []:
            nm = f.get("sfx") if isinstance(f.get("sfx"), str) else FX_SFX.get(f["type"])
            if f.get("sfx") is False or not nm:
                continue
            add(T0 + f.get("t", 0), nm, FX_VOL.get(f["type"], 0.6), _pan(f.get("x", 500)), kind="fx")
        for bb in sh.get("bubbles") or []:
            add(T0 + bb.get("t", 0), "blip", 0.2, kind="foley")
    # ---- hook / outro
    total = sum(s["dur"] for s in shots)
    if story.get("outro", {}).get("text"):
        add(total - story["outro"].get("dur", 3.0), "ding", 0.28, kind="fx")
    return dedupe(ev)


def dedupe(ev, win=0.07):
    """Drop auto events that would stack on top of a stronger/equal one."""
    ev = sorted(ev, key=lambda e: (-PRIO[e["kind"]], e["t"]))
    kept = []
    for e in ev:
        w = 0.11 if e["kind"] == "foley" else win
        clash = any(abs(e["t"] - k["t"]) < w and PRIO[k["kind"]] >= PRIO[e["kind"]]
                    and (k["kind"] != "foley" or e["kind"] == "foley") for k in kept)
        if e["kind"] == "explicit" or not clash:
            kept.append(e)
    return sorted([e for e in kept if e["kind"] != "explicit"], key=lambda e: e["t"])
