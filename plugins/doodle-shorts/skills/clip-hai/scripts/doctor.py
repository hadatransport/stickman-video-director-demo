#!/usr/bin/env python3
"""Check that this machine can render doodle shorts."""
import shutil
import subprocess
import sys

ok = True


def check(name, cond, hint):
    global ok
    print(("OK   " if cond else "FAIL ") + name + ("" if cond else f"  ->  {hint}"))
    ok = ok and cond


check("python >= 3.9", sys.version_info >= (3, 9), "install Python 3.9+")
try:
    import PIL  # noqa: F401
    check("Pillow", True, "")
except ImportError:
    check("Pillow", False, "pip install pillow")
try:
    import numpy  # noqa: F401
    check("numpy", True, "")
except ImportError:
    check("numpy", False, "pip install numpy")
ff = shutil.which("ffmpeg")
check("ffmpeg on PATH", bool(ff), "macOS: brew install ffmpeg | Windows: winget install ffmpeg | Linux: apt install ffmpeg")
if ff:
    enc = subprocess.run([ff, "-hide_banner", "-encoders"], capture_output=True, text=True).stdout
    check("ffmpeg has libx264", "libx264" in enc, "install a full ffmpeg build (with libx264)")
# voices (optional): real Vietnamese dialogue
try:
    import edge_tts  # noqa: F401
    print("OK   edge-tts (free Vietnamese neural voices, needs internet)")
except ImportError:
    print("INFO edge-tts not installed -> optional: pip install edge-tts  (else ElevenLabs files or cartoon voices)")
if ok:
    import os
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from doodle.scene import Renderer
    from doodle.story import load_story
    ex = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "examples", "qua-bao-vo-chuoi.json")
    st = load_story(ex)
    st.pop("_warnings", None)
    Renderer(st, "preview").render(1.0)
    check("test frame render", True, "")
print("READY" if ok else "NOT READY")
sys.exit(0 if ok else 1)
