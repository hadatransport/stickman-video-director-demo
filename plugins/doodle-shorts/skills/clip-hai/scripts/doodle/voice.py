"""Real Vietnamese dialogue for the characters.

Every beat with ``say`` gets a voice line. Sources, best first:

1. ``voice_file`` on the beat (any audio file, relative to the story folder).
2. A file in ``<story>/voice/`` named after the line, e.g. ``voice/teo_con-lau-nhe-hehe.mp3``
   (that is how lines made with ElevenLabs are dropped in: ``voices.py --plan`` prints the names).
3. edge-tts (free Microsoft neural voices, needs internet + ``pip install edge-tts``).
4. Procedural gibberish that follows the Vietnamese tones (always works, offline).

Each line is cleaned (silence trimmed, cartoon speed/pitch, EQ, compression,
level-matched) and cached. Its real length becomes the bubble/mouth duration
and its loudness envelope drives the lip-sync, so mouths move with the words.
"""
from __future__ import annotations

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unicodedata

import numpy as np

SR = 44100
ENV_HZ = 50  # lip-sync envelope rate

# expression -> delivery hint (used for ElevenLabs audio tags and edge-tts style)
TONE_BY_EXPR = {
    "smug": "smug, teasing", "evil": "mischievously", "cheeky": "cheeky", "grin": "playful",
    "happy": "cheerful", "proud": "proud", "laugh": "laughing", "love": "dreamy",
    "starstruck": "amazed", "cry": "crying", "sad": "sad", "pain": "in pain", "angry": "angry",
    "rage": "furious shouting", "shock": "shocked", "surprised": "surprised", "panic": "panicking",
    "scared": "scared, trembling", "scream": "screaming", "worried": "worried", "confused": "confused",
    "embarrassed": "embarrassed", "disgust": "disgusted", "gross": "disgusted", "puke": "disgusted",
    "sleepy": "sleepy", "determined": "determined", "wink": "flirty", "dizzy": "dizzy",
    "blank": "flat, deadpan", "neutral": "",
}
LOUD_EXPR = {"rage", "scream", "panic", "angry", "shock", "laugh"}

# edge-tts Vietnamese neural voices
EDGE_FEMALE = "vi-VN-HoaiMyNeural"
EDGE_MALE = "vi-VN-NamMinhNeural"


def slug(s, n=32):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:n].strip("-") or "line"


def line_name(cid, text):
    return f"{cid}_{slug(text)}"


def default_voice_profile(spec, preset_voice):
    """Cartoon defaults from the character's preset pitch factor."""
    female = preset_voice >= 1.4
    kid = preset_voice >= 1.7
    prof = {
        "edge": EDGE_FEMALE if female else EDGE_MALE,
        "edge_rate": "+12%" if kid else "+6%",
        "edge_pitch": "+30Hz" if kid else ("+8Hz" if female else "-4Hz"),
        "speed": 1.08,                      # snappier delivery reads funnier in shorts
        "pitch": 2.0 if kid else 0.0,       # semitones, applied to every source
    }
    if preset_voice < 0.85:                  # big / old characters: lower and slower
        prof.update(edge_pitch="-12Hz", pitch=-1.0, speed=1.0)
    user = spec.get("tts") or {}
    prof.update({k: v for k, v in user.items() if v is not None})
    return prof


def lines_of(story):
    """Yield (shot_index, char_id, beat) for every spoken line, in time order."""
    out = []
    for si, sh in enumerate(story["shots"]):
        for cid, beats in (sh.get("chars") or {}).items():
            expr = "neutral"
            for b in sorted(beats, key=lambda b: b.get("t", 0)):
                expr = b.get("expr", expr)
                if b.get("say") and not b.get("mute"):
                    b["_expr"] = expr
                    out.append((si, cid, b))
    out.sort(key=lambda x: (x[0], x[2].get("t", 0)))
    return out


def tone_for(b):
    if b.get("tone"):
        return b["tone"]
    return TONE_BY_EXPR.get(b.get("_expr") or b.get("expr", ""), "")


def speak_text(b):
    return str(b.get("voice_text") or b["say"])


# ------------------------------------------------------------------ sources
def _ffmpeg_decode(path, extra_af=None):
    af = ["-af", extra_af] if extra_af else []
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", path, *af, "-f", "f32le", "-ac", "1", "-ar", str(SR), "-"],
                       capture_output=True)
    if p.returncode != 0:
        raise RuntimeError(p.stderr.decode(errors="ignore")[-300:])
    return np.frombuffer(p.stdout, dtype=np.float32).astype(np.float64)


def _edge_available():
    try:
        import edge_tts  # noqa: F401
        return True
    except Exception:
        return False


def _edge_tts(text, prof, dst):
    cmd = [sys.executable, "-m", "edge_tts", "--voice", prof["edge"], "--rate", prof["edge_rate"],
           "--pitch", prof["edge_pitch"], "--text", text, "--write-media", dst]
    try:
        r = subprocess.run(cmd, capture_output=True, timeout=25)
    except Exception:
        return False
    return r.returncode == 0 and os.path.exists(dst) and os.path.getsize(dst) > 1000


def _find_dropped_file(base_dir, cid, text):
    vdir = os.path.join(base_dir, "voice")
    if not os.path.isdir(vdir):
        return None
    stem = line_name(cid, text)
    for ext in (".mp3", ".wav", ".m4a", ".ogg", ".flac"):
        p = os.path.join(vdir, stem + ext)
        if os.path.exists(p):
            return p
    return None


# ------------------------------------------------------------------ processing
def _chain(prof, loud):
    st = float(prof.get("pitch", 0.0))
    sp = float(prof.get("speed", 1.0))
    f = ["silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.02",
         "areverse", "silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.06", "areverse"]
    if abs(st) > 0.01:
        r = 2 ** (st / 12)
        f += [f"asetrate={int(SR * r)}", f"aresample={SR}"]
        sp = sp / r  # asetrate already sped it up by r
    while sp > 2.0:
        f.append("atempo=2.0")
        sp /= 2.0
    while sp < 0.5:
        f.append("atempo=0.5")
        sp /= 0.5
    if abs(sp - 1) > 0.005:
        f.append(f"atempo={sp:.4f}")
    f += ["highpass=f=95", "equalizer=f=250:t=q:w=1.2:g=-2", "equalizer=f=3200:t=q:w=1.0:g=3.5",
          "acompressor=threshold=-20dB:ratio=3.5:attack=4:release=60:makeup=2"]
    return ",".join(f)


def _level(x, loud):
    if not len(x):
        return x
    k = int(0.02 * SR)
    fr = x[: len(x) // k * k].reshape(-1, k) if len(x) >= k else x.reshape(1, -1)
    rms = np.sqrt((fr ** 2).mean(axis=1))
    act = rms[rms > rms.max() * 0.15] if rms.max() > 0 else rms
    cur = float(np.sqrt((act ** 2).mean())) if len(act) else 1e-9
    target = 0.21 if loud else 0.17
    y = x * (target / max(cur, 1e-6))
    pk = np.max(np.abs(y))
    if pk > 0.97:
        y *= 0.97 / pk
    # tiny fades: no clicks
    n = min(len(y) // 4, int(0.008 * SR))
    if n > 1:
        y[:n] *= np.linspace(0, 1, n)
        y[-n:] *= np.linspace(1, 0, n)
    return y


def envelope(x):
    """Mouth-opening track (0..1) at ENV_HZ, from the speech loudness."""
    hop = SR // ENV_HZ
    n = max(1, len(x) // hop)
    fr = x[: n * hop].reshape(n, hop) if len(x) >= hop else np.pad(x, (0, hop - len(x))).reshape(1, hop)
    e = np.sqrt((fr ** 2).mean(axis=1))
    if e.max() > 0:
        e = e / np.percentile(e, 95).clip(1e-6)
    e = np.clip((e - 0.12) / 0.75, 0, 1)
    # fast attack, slower release looks like real speech
    out = np.zeros_like(e)
    v = 0.0
    for i, s in enumerate(e):
        v = s if s > v else v * 0.55 + s * 0.45
        out[i] = v
    return [round(float(v), 3) for v in out]


def _write_wav(path, x):
    import wave
    pcm = (np.clip(x, -1, 1) * 32767).astype("<i2")
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(SR)
        w.writeframes(pcm.tobytes())


def _read_wav(path):
    import wave
    with wave.open(path, "rb") as w:
        return np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float64) / 32767


def _channel_voices(base_dir):
    d = os.path.abspath(base_dir)
    for _ in range(4):
        p = os.path.join(d, "channel.json")
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f).get("voices") or {}
            except Exception:
                return {}
        d = os.path.dirname(d)
    return {}


# ------------------------------------------------------------------ main entry
def prepare_voices(story, base_dir, cache_dir, engine=None, log=print):
    """Resolve every spoken line to a processed WAV; annotate the beats in place.

    Adds to each spoken beat: ``_voice`` (wav path), ``say_dur`` (seconds),
    ``_mouth`` (lip-sync envelope) and ``_voice_src`` (file/edge/gibberish).
    Returns a list of dicts describing the lines (for the timing table).
    """
    from .character import Character
    vconf = story.get("voice") or {}
    engine = engine or vconf.get("engine", "auto")
    os.makedirs(cache_dir, exist_ok=True)
    cast = {cid: Character(cid, spec) for cid, spec in story["cast"].items()}
    chan_voices = _channel_voices(base_dir)
    for cid, spec in story["cast"].items():
        if cid in chan_voices:
            merged = dict(chan_voices[cid])
            merged.update(spec.get("tts") or {})
            spec["tts"] = merged
    edge_ok = engine in ("auto", "edge") and _edge_available()
    edge_failed = False
    table = []
    starts, acc = [], 0.0
    for sh in story["shots"]:
        starts.append(acc)
        acc += sh["dur"]
    for si, cid, b in lines_of(story):
        text = speak_text(b)
        spec = story["cast"][cid]
        prof = default_voice_profile(spec, cast[cid].s.get("voice", 1.0))
        loud = (b.get("_expr") or b.get("expr")) in LOUD_EXPR
        src, raw = None, None
        if engine != "gibberish":
            if b.get("voice_file"):
                p = b["voice_file"] if os.path.isabs(b["voice_file"]) else os.path.join(base_dir, b["voice_file"])
                if os.path.exists(p):
                    src, raw = "file", p
                else:
                    log(f"WARN: voice_file not found: {b['voice_file']}")
            if not src:
                p = _find_dropped_file(base_dir, cid, text)
                if p:
                    src, raw = "file", p
            if not src and edge_ok and not edge_failed:
                key = hashlib.sha1(json.dumps([text, prof.get("edge"), prof.get("edge_rate"),
                                               prof.get("edge_pitch")]).encode()).hexdigest()[:12]
                dst = os.path.join(cache_dir, f"edge_{key}.mp3")
                if os.path.exists(dst) or _edge_tts(text, prof, dst):
                    src, raw = "edge", dst
                else:
                    edge_failed = True
                    log("WARN: edge-tts unreachable (offline?) -> using cartoon gibberish voices")
        if src:
            # files from ElevenLabs etc. already have their own pitch: only apply what the story asks
            p2 = dict(prof)
            if src == "file":
                p2["pitch"] = float(prof.get("file_pitch", 0.0))
                p2["speed"] = float(prof.get("file_speed", 1.06))
            vfx = b.get("voice_fx") or {}
            p2["pitch"] = float(vfx.get("pitch", p2.get("pitch", 0.0)))
            p2["speed"] = float(vfx.get("speed", p2.get("speed", 1.0)))
            st = os.stat(raw)
            key = hashlib.sha1(json.dumps([raw, st.st_size, int(st.st_mtime), p2.get("pitch"), p2.get("speed"),
                                           loud]).encode()).hexdigest()[:12]
            wav = os.path.join(cache_dir, f"v_{key}.wav")
            if not os.path.exists(wav):
                try:
                    x = _level(_ffmpeg_decode(raw, _chain(p2, loud)), loud)
                except Exception as e:  # damaged file -> gibberish
                    log(f"WARN: could not process {raw}: {e}")
                    src = None
                else:
                    _write_wav(wav, x)
            if src:
                x = _read_wav(wav)
        if not src:
            from .audio import gibberish
            d = b.get("talk") if isinstance(b.get("talk"), (int, float)) else max(0.5, len(text) * 0.06)
            rng = np.random.default_rng(len(text) * 131 + si)
            x = gibberish(text, d, cast[cid].s.get("voice", 1.0), rng, excited=loud) * 0.9
            wav = os.path.join(cache_dir, f"g_{si}_{cid}_{int(b.get('t', 0) * 1000)}.wav")
            _write_wav(wav, x)
            src = "gibberish"
        dur = len(x) / SR
        b["_voice"] = wav
        b["_voice_src"] = src
        b["say_dur"] = round(dur, 3)
        b["_mouth"] = envelope(x)
        t0 = starts[si] + b.get("t", 0)
        table.append({"shot": si + 1, "char": cid, "text": b["say"], "src": src, "start": round(t0, 2),
                      "dur": round(dur, 2), "end": round(t0 + dur, 2),
                      "shot_end": round(starts[si] + story["shots"][si]["dur"], 2),
                      "file": line_name(cid, text)})
    # overlap / spill warnings
    warns = []
    for i, ln in enumerate(table):
        spill = ln["end"] - ln["shot_end"]
        if spill > 0.35:
            warns.append(f"line '{ln['text']}' (shot {ln['shot']}) runs {spill:.2f}s past its shot end: "
                         f"lengthen shot {ln['shot']} to >= {story['shots'][ln['shot'] - 1]['dur'] + spill:.1f}s "
                         f"or start it earlier")
        if i + 1 < len(table) and table[i + 1]["start"] < ln["end"] - 0.15:
            warns.append(f"line '{table[i + 1]['text']}' starts {ln['end'] - table[i + 1]['start']:.2f}s before "
                         f"'{ln['text']}' ends (voices overlap)")
    return table, warns


def print_table(table, warns, log=print):
    if not table:
        log("No spoken lines.")
        return
    log(f"{'#':>2} {'shot':>4} {'char':<8} {'start':>6} {'dur':>5} {'end':>6} {'shotEnd':>7} {'src':<9} text")
    for i, ln in enumerate(table):
        log(f"{i + 1:>2} {ln['shot']:>4} {ln['char']:<8} {ln['start']:>6.2f} {ln['dur']:>5.2f} {ln['end']:>6.2f} "
            f"{ln['shot_end']:>7.2f} {ln['src']:<9} {ln['text']}")
    for w in warns:
        log("WARN:", w)
