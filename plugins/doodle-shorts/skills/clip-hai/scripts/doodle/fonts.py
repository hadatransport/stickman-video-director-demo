"""Bundled fonts (all OFL, Vietnamese-capable)."""
import os
from functools import lru_cache

from PIL import ImageFont

FONT_DIR = os.path.join(os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))), "assets", "fonts")
FILES = {"bold": "Nunito.ttf", "display": "Anton.ttf", "regular": "NotoSans.ttf"}


@lru_cache(maxsize=256)
def font(kind: str, px: int):
    return ImageFont.truetype(os.path.join(FONT_DIR, FILES.get(kind, kind)), max(6, int(px)))
