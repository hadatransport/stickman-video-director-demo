#!/usr/bin/env python3
"""Render a doodle comedy short from a story JSON.

    python3 render.py story.json                 # final 1080x1920 MP4 + cover + QA sheet
    python3 render.py story.json --quality draft  # fast half-res preview
    python3 render.py story.json --stills         # only the QA contact sheet (no video)
    python3 render.py story.json --check          # validate the story only
    python3 render.py story.json --voices         # make/collect the voice lines, print their timing

Outputs go to --out (default: <story folder>/out/<story name>/).
Needs: python3 with Pillow + numpy, and ffmpeg on PATH.
"""
from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
import unicodedata
from multiprocessing import Pool

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

from doodle.story import StoryError, load_story  # noqa: E402

_R = None


def _init(story, quality):
    global _R
    from doodle.scene import Renderer
    _R = Renderer(story, quality)


def _frame(i):
    return _R.render(i / _R.fps).tobytes()


def slugify(s):
    s = unicodedata.normalize("NFD", s or "doodle")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn").replace("đ", "d").replace("Đ", "D")
    s = re.sub(r"[^A-Za-z0-9]+", "-", s).strip("-").lower()
    return s[:60] or "doodle"


def contact_sheet(R, path, cols=4, extra_times=None):
    from PIL import Image, ImageDraw
    from doodle.fonts import font
    times = []
    for i, st in enumerate(R.starts):
        d = R.story["shots"][i]["dur"]
        times.append((st + d * 0.15, i))
        times.append((st + d * 0.7, i))
    if extra_times:
        times += [(t, -1) for t in extra_times]
    tw = 270
    th = int(tw * R.H / R.W)
    rows = math.ceil(len(times) / cols)
    sheet = Image.new("RGB", (cols * tw, rows * (th + 34)), (30, 30, 30))
    d = ImageDraw.Draw(sheet)
    f = font("bold", 20)
    for k, (t, i) in enumerate(times):
        im = R.render(min(t, R.total - 1e-3)).resize((tw, th), Image.LANCZOS)
        x, y = (k % cols) * tw, (k // cols) * (th + 34)
        sheet.paste(im, (x, y + 34))
        d.text((x + 8, y + 6), f"shot {i + 1}  t={t:.2f}s" if i >= 0 else f"t={t:.2f}s", font=f, fill=(255, 255, 255))
    sheet.save(path, quality=88)


def pick_cover_time(story, starts):
    if "cover_t" in story:
        return float(story["cover_t"])
    best = None
    for i, sh in enumerate(story["shots"]):
        fr = (sh.get("cam") or {}).get("frame", "wide")
        score = {"xclose": 3, "close": 2, "medium": 1}.get(fr, 0)
        if best is None or score > best[0]:
            best = (score, starts[i] + sh["dur"] * 0.6)
    return best[1]


def write_publish(story, path, video_name, duration):
    pub = story.get("publish") or {}
    title = pub.get("title") or story.get("title", "")
    tags = pub.get("hashtags") or []
    tagline = " ".join(t if t.startswith("#") else "#" + t for t in tags)
    lines = [f"# {title}", "", f"- File: `{video_name}` ({duration:.1f}s, 1080x1920, H.264/AAC, -14 LUFS)", ""]
    plats = pub.get("platforms") or {}
    caption = pub.get("caption", "")
    for name, key in (("TikTok", "tiktok"), ("Facebook Reels", "facebook"), ("YouTube Shorts", "youtube")):
        p = plats.get(key, {})
        lines += [f"## {name}", ""]
        if key == "youtube":
            lines += ["**Tiêu đề:**", "", "```", (p.get("title") or title)[:95] + (" #shorts" if "#shorts" not in (p.get("title") or title) else ""), "```", ""]
        lines += ["**Caption:**", "", "```", (p.get("caption") or caption) + ("\n\n" + tagline if tagline else ""), "```", ""]
    if pub.get("pinned_comment"):
        lines += ["## Bình luận ghim (cả 3 nền tảng)", "", "```", pub["pinned_comment"], "```", ""]
    if pub.get("notes"):
        lines += ["## Ghi chú đăng", "", pub["notes"], ""]
    with open(path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def loudness(path):
    p = subprocess.run(["ffmpeg", "-hide_banner", "-i", path, "-af", "ebur128", "-f", "null", "-"],
                       capture_output=True, text=True)
    m = re.findall(r"I:\s+(-?[\d.]+) LUFS", p.stderr)
    return float(m[-1]) if m else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("story")
    ap.add_argument("--out", help="output folder")
    ap.add_argument("--quality", default="final", choices=["final", "draft", "preview"])
    ap.add_argument("--workers", type=int, default=max(1, (os.cpu_count() or 2)))
    ap.add_argument("--stills", action="store_true", help="only render the QA contact sheet + cover")
    ap.add_argument("--check", action="store_true", help="validate only")
    ap.add_argument("--no-audio", action="store_true")
    ap.add_argument("--voices", action="store_true", help="prepare voice lines and print the timing table only")
    ap.add_argument("--voice-engine", choices=["auto", "edge", "gibberish"], help="override story.voice.engine")
    ap.add_argument("--frame", type=float, action="append", help="also save a PNG still at time T (repeatable)")
    a = ap.parse_args()

    try:
        story = load_story(a.story)
    except StoryError as e:
        print(str(e), file=sys.stderr)
        sys.exit(2)
    except json.JSONDecodeError as e:
        print(f"Story JSON is invalid: {e}", file=sys.stderr)
        sys.exit(2)
    warnings = story.pop("_warnings", [])
    for w in warnings:
        print("WARN:", w)
    if a.check:
        total = sum(s["dur"] for s in story["shots"])
        print(f"OK: {len(story['shots'])} shots, {total:.1f}s")
        return

    from doodle.scene import Renderer
    from doodle.voice import prepare_voices, print_table
    base_dir = os.path.dirname(os.path.abspath(a.story))
    name = slugify(story.get("slug") or story.get("title") or os.path.splitext(os.path.basename(a.story))[0])
    out = a.out or os.path.join(base_dir, "out", name)
    os.makedirs(out, exist_ok=True)
    # voices first: their real length drives bubbles and lip-sync
    tv0 = time.time()
    vtable, vwarn = prepare_voices(story, base_dir, os.path.join(out, "_voice_cache"),
                                   engine=a.voice_engine or ("gibberish" if a.no_audio else None))
    if a.voices or vwarn:
        print_table(vtable, vwarn)
    warnings += vwarn
    if a.voices:
        print(f"Voices ready in {time.time() - tv0:.1f}s")
        return
    R = Renderer(story, a.quality)
    total = R.total
    nfr = int(round(total * R.fps))
    print(f"Story: {story.get('title', name)} | {len(story['shots'])} shots | {total:.2f}s | {R.W}x{R.H}@{R.fps} | {a.quality}")

    t0 = time.time()
    contact = os.path.join(out, "qa_contact.jpg")
    contact_sheet(R, contact)
    cover_t = pick_cover_time(story, R.starts)
    cover = os.path.join(out, "cover.jpg")
    R.render(cover_t).save(cover, quality=92)
    for t in a.frame or []:
        R.render(t).save(os.path.join(out, f"frame_{t:.2f}.png"))
    print(f"QA sheet: {contact}")
    if a.stills:
        return

    wav = os.path.join(out, "_audio.wav")
    if not a.no_audio:
        from doodle.audio import build_mix, write_wav
        ta = time.time()
        mix = build_mix(story, R.starts, total, base_dir=base_dir, seed=sum(map(ord, story.get("title", "x"))))
        write_wav(wav, mix)
        print(f"Audio: {time.time() - ta:.1f}s")

    mp4 = os.path.join(out, f"{name}.mp4")
    tmp = os.path.join(out, "_video.mp4")
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{R.W}x{R.H}",
           "-r", str(R.fps), "-i", "-"]
    cmd += ["-c:v", "libx264", "-preset", "medium" if a.quality == "final" else "veryfast", "-crf", "18",
            "-pix_fmt", "yuv420p", "-movflags", "+faststart", tmp]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    tv = time.time()
    with Pool(a.workers, initializer=_init, initargs=(story, a.quality)) as pool:
        for k, buf in enumerate(pool.imap(_frame, range(nfr), chunksize=4)):
            p.stdin.write(buf)
            if k % 48 == 0:
                print(f"  frame {k}/{nfr}", flush=True)
    p.stdin.close()
    if p.wait() != 0:
        sys.exit("ffmpeg video encode failed")
    print(f"Video frames: {time.time() - tv:.1f}s")
    if a.no_audio:
        shutil.move(tmp, mp4)
    else:
        r = subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", tmp, "-i", wav, "-map", "0:v", "-map", "1:a",
                            "-c:v", "copy", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-ar", "48000",
                            "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", mp4])
        if r.returncode != 0:
            sys.exit("ffmpeg mux failed")
        os.remove(tmp)
        os.remove(wav)
    lufs = loudness(mp4) if not a.no_audio else None
    write_publish(story, os.path.join(out, "publish.md"), os.path.basename(mp4), total)
    report = {"video": mp4, "cover": cover, "qa_contact": contact, "duration": round(total, 2),
              "shots": len(story["shots"]), "size": [R.W, R.H], "fps": R.fps, "lufs": lufs,
              "warnings": warnings, "voices": [{k: v[k] for k in ("char", "text", "src", "start", "dur")} for v in vtable],
              "render_seconds": round(time.time() - t0, 1)}
    with open(os.path.join(out, "report.json"), "w", encoding="utf-8") as f:
        json.dump(report, f, ensure_ascii=False, indent=2)
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
