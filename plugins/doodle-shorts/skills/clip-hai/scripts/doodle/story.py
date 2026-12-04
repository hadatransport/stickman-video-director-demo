"""Load, normalise and validate a story JSON. Errors are written so that the
agent writing the story can fix them directly."""
from __future__ import annotations

import json

from .character import EXPR, POSES, PRESETS
from .fx import DEFAULT_DUR
from .props import DRAW
from .settings import SETTINGS

DEFAULTS = {
    "fps": 24,
    "size": [1080, 1920],
    "setting": "plain",
    "style": "vivid",
    "lang": "vi",
    "brand": {"handle": "", "watermark": True},
    "music": [{"from": 0, "mood": "bouncy"}],
}

CAM_FRAMES = {"wide", "full", "medium", "close", "xclose"}


class StoryError(ValueError):
    pass


def load_story(path_or_dict):
    if isinstance(path_or_dict, dict):
        story = json.loads(json.dumps(path_or_dict))
    else:
        with open(path_or_dict, encoding="utf-8") as f:
            story = json.load(f)
    for k, v in DEFAULTS.items():
        story.setdefault(k, json.loads(json.dumps(v)))
    if isinstance(story.get("brand"), str):
        story["brand"] = {"handle": story["brand"], "watermark": True}
    for spec in (story.get("cast") or {}).values():
        if isinstance(spec, dict):
            spec.setdefault("style", story["style"])
    errors, warnings = validate(story)
    if errors:
        raise StoryError("Story has errors:\n- " + "\n- ".join(errors))
    story["_warnings"] = warnings
    return story


def validate(story):
    from .audio import SFX_NAMES, VOCALS, MOODS
    E, W = [], []
    cast = story.get("cast") or {}
    if not cast:
        E.append("'cast' is empty: define at least one character, e.g. {\"teo\": {\"preset\": \"kid\"}}")
    for cid, spec in cast.items():
        if spec.get("preset", "adult") not in PRESETS:
            E.append(f"cast.{cid}: unknown preset '{spec.get('preset')}' (use: {', '.join(PRESETS)})")
    shots = story.get("shots") or []
    if not shots:
        E.append("'shots' is empty")
    total = 0.0
    for i, sh in enumerate(shots):
        tag = f"shots[{i}]"
        d = sh.get("dur")
        if not isinstance(d, (int, float)) or d <= 0:
            E.append(f"{tag}: 'dur' must be a positive number of seconds")
            continue
        total += d
        if d > 3.2:
            W.append(f"{tag}: {d:.1f}s is long for this format (keep most shots 0.6-2.0s)")
        cam = sh.get("cam") or {}
        if cam.get("frame", "wide") not in CAM_FRAMES:
            E.append(f"{tag}.cam.frame '{cam.get('frame')}' invalid (use: {', '.join(sorted(CAM_FRAMES))})")
        on = cam.get("on")
        ids = on if isinstance(on, list) else ([on] if on else [])
        for o in ids:
            if isinstance(o, str) and o not in (sh.get("chars") or {}):
                E.append(f"{tag}.cam.on '{o}' is not in this shot's chars")
        st = sh.get("setting", story.get("setting", "plain"))
        if st not in SETTINGS:
            E.append(f"{tag}: unknown setting '{st}' (use: {', '.join(SETTINGS)})")
        for cid, beats in (sh.get("chars") or {}).items():
            if cid not in cast:
                E.append(f"{tag}.chars: '{cid}' is not defined in cast")
                continue
            if not isinstance(beats, list) or not beats:
                E.append(f"{tag}.chars.{cid}: must be a non-empty list of beats")
                continue
            if "x" not in beats[0]:
                E.append(f"{tag}.chars.{cid}[0]: first beat needs 'x' (position on stage 0..1000)")
            for j, b in enumerate(beats):
                bt = f"{tag}.chars.{cid}[{j}]"
                p = b.get("pose")
                if p is not None and not isinstance(p, dict) and p not in POSES:
                    E.append(f"{bt}: unknown pose '{p}' (use: {', '.join(sorted(POSES))})")
                ex = b.get("expr")
                if ex is not None and ex not in EXPR:
                    E.append(f"{bt}: unknown expr '{ex}' (use: {', '.join(sorted(EXPR))})")
                for hk in ("hold", "hold_b"):
                    h = b.get(hk)
                    if h:
                        name = h if isinstance(h, str) else h.get("prop")
                        if name != "none" and name not in DRAW:
                            E.append(f"{bt}.{hk}: unknown prop '{name}'")
                v = b.get("vocal")
                if v and v not in VOCALS:
                    E.append(f"{bt}.vocal: unknown '{v}' (use: {', '.join(sorted(VOCALS))})")
                if b.get("t", 0) > d + 1e-6:
                    W.append(f"{bt}: t={b.get('t')} is after the shot ends ({d}s) and will never play")
        for j, p in enumerate(sh.get("props") or []):
            if p.get("type") not in DRAW:
                E.append(f"{tag}.props[{j}]: unknown prop type '{p.get('type')}' (use: {', '.join(sorted(DRAW))})")
        for j, f in enumerate(sh.get("fx") or []):
            if f.get("type") not in DEFAULT_DUR:
                E.append(f"{tag}.fx[{j}]: unknown fx '{f.get('type')}' (use: {', '.join(sorted(DEFAULT_DUR))})")
            if "t" not in f:
                f["t"] = 0.0
            if f.get("on") and f["on"] not in (sh.get("chars") or {}):
                E.append(f"{tag}.fx[{j}].on '{f['on']}' is not in this shot")
        for j, s in enumerate(sh.get("sfx") or []):
            if s.get("name") not in SFX_NAMES:
                E.append(f"{tag}.sfx[{j}]: unknown sfx '{s.get('name')}' (use: {', '.join(sorted(SFX_NAMES))})")
        for j, b in enumerate(sh.get("bubbles") or []):
            if b.get("on") not in (sh.get("chars") or {}):
                E.append(f"{tag}.bubbles[{j}].on must be a character in this shot")
    for j, m in enumerate(story.get("music") or []):
        if m.get("mood") not in MOODS:
            E.append(f"music[{j}].mood '{m.get('mood')}' invalid (use: {', '.join(sorted(MOODS))})")
    if total and total < 6:
        W.append(f"total {total:.1f}s is very short; 8-20s performs best for gag shorts")
    if total > 60:
        W.append(f"total {total:.1f}s exceeds 60s; YouTube Shorts/Reels gag format works best under 30s")
    if story.pop("hook", None):
        W.append("'hook' (title text on the video) is no longer used: put the hook line in publish.*.title instead")
    return E, W
