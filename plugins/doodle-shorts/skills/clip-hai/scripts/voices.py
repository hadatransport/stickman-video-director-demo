#!/usr/bin/env python3
"""Plan the voice lines of a story (for ElevenLabs or any recorded voice).

    python3 voices.py story.json            # table: line, voice id, prompt, file name, status
    python3 voices.py story.json --json     # same, machine-readable

For every spoken beat it prints the exact ElevenLabs prompt (emotion tag +
text), the voice_id to use (cast.<id>.tts.eleven, else channel.json voices,
else a default by character type) and the file name to save it as:
<story folder>/voice/<file>.mp3. render.py picks those files up automatically;
lines without a file fall back to edge-tts, then to the cartoon voice.
"""
from __future__ import annotations

import argparse
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from doodle.character import Character  # noqa: E402
from doodle.story import load_story  # noqa: E402
from doodle.voice import _find_dropped_file, line_name, lines_of, speak_text, tone_for  # noqa: E402

# Vietnamese ElevenLabs library voices that suit cartoon dialogue (checked 2026-12)
DEFAULT_ELEVEN = {
    "kid": ("vYnMuinClqfOOpN98jlU", "Miu - Playful & Expressive (nữ trẻ, miền Nam, hợp trẻ con)"),
    "young_male": ("wTJvwlFAK7sKSnLggHpF", "Bin - Playful, Friendly (nam trẻ, miền Nam)"),
    "female": ("pJN0JrgGn3lXPoDMQTIR", "Vy - Warm Southern (nữ)"),
    "male": ("SdmGnkViMeeyj8437zXa", "Nam - Deep, Versatile (nam, Hà Nội)"),
    "old_male": ("XolLxOOJgILOYLdPPksM", "Nguyen Vu - Calm (nam trầm, lớn tuổi)"),
}


def default_voice(preset, voice_factor):
    if preset in ("kid", "baby", "girl"):
        return DEFAULT_ELEVEN["kid"]
    if preset in ("elder", "grandpa", "boss", "dad"):
        return DEFAULT_ELEVEN["old_male"] if preset in ("elder", "grandpa") else DEFAULT_ELEVEN["male"]
    if voice_factor >= 1.4:
        return DEFAULT_ELEVEN["female"]
    return DEFAULT_ELEVEN["young_male"]


def find_channel(start):
    d = os.path.abspath(start)
    for _ in range(4):
        p = os.path.join(d, "channel.json")
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                return json.load(f)
        d = os.path.dirname(d)
    return {}


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--json", action="store_true")
    a = ap.parse_args()
    story = load_story(a.story)
    story.pop("_warnings", None)
    base = os.path.dirname(os.path.abspath(a.story))
    chan = find_channel(base)
    chan_voices = chan.get("voices") or {}
    rows = []
    for si, cid, b in lines_of(story):
        spec = story["cast"][cid]
        ch = Character(cid, spec)
        vid = (spec.get("tts") or {}).get("eleven") or (chan_voices.get(cid) or {}).get("eleven")
        vname = (chan_voices.get(cid) or {}).get("name", "")
        if not vid:
            vid, vname = default_voice(spec.get("preset", ""), ch.s.get("voice", 1.0))
        text = speak_text(b)
        tone = tone_for(b)
        prompt = (f"[{tone}] " if tone else "") + text
        have = _find_dropped_file(base, cid, text)
        rows.append({"shot": si + 1, "t": b.get("t", 0), "char": cid, "voice_id": vid, "voice_name": vname,
                     "prompt": prompt, "file": f"voice/{line_name(cid, text)}.mp3",
                     "status": "OK" if have else "MISSING"})
    if a.json:
        print(json.dumps(rows, ensure_ascii=False, indent=2))
        return
    if not rows:
        print("No spoken lines (beats with \"say\").")
        return
    for i, r in enumerate(rows, 1):
        print(f"{i:>2}. shot {r['shot']} {r['char']:<6} [{r['status']}] {r['file']}")
        print(f"    voice_id: {r['voice_id']}  {r['voice_name']}")
        print(f"    prompt:   {r['prompt']}")
    miss = sum(r["status"] == "MISSING" for r in rows)
    print(f"\n{len(rows)} lines, {miss} missing. Save each as <story folder>/<file>.")


if __name__ == "__main__":
    main()
