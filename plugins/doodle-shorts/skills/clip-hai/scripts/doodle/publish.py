"""Posting kit for YouTube Shorts, Facebook Reels and TikTok.

For each platform the kit has: title, description, hashtags and tags
(keywords). Values come from ``story.publish.<platform>``; anything missing is
derived from the shared fields (``title``, ``caption``, ``hashtags``, ``tags``)
plus ``channel.json`` defaults, then cleaned and checked against each
platform's limits. Outputs ``publish.md`` (copy-paste blocks) and
``publish.json``.
"""
from __future__ import annotations

import json
import os
import re
import unicodedata

PLATFORMS = [
    ("youtube", "YouTube Shorts"),
    ("facebook", "Facebook Reels"),
    ("tiktok", "TikTok"),
]
# platform rules
LIMITS = {
    "youtube": {"title": 100, "description": 5000, "tags_chars": 500, "hashtags": (3, 5)},
    "facebook": {"title": 255, "description": 2200, "tags_chars": 500, "hashtags": (3, 5)},
    "tiktok": {"title": 90, "description": 2200, "tags_chars": 300, "hashtags": (4, 6)},
}
MUST_HASHTAG = {"youtube": ["shorts"], "facebook": ["reels"], "tiktok": ["xuhuong", "fyp"]}
CTA = {
    "youtube": "Đăng ký {handle} để xem tập mới mỗi ngày! 🔔",
    "facebook": "Theo dõi {handle} để xem tập mới mỗi ngày nhé! 👉",
    "tiktok": "Follow {handle} xem tập sau nha!",
}
EMOJI = re.compile("[\U0001F000-\U0001FAFF☀-➿️‍]")


def _plain(s):
    s = unicodedata.normalize("NFD", s or "")
    s = "".join(c for c in s if unicodedata.category(c) != "Mn")
    return s.replace("đ", "d").replace("Đ", "D")


def hashtag(t):
    """'#Hoạt hình' -> 'hoathinh' (no accents, no spaces: works on every platform)."""
    t = _plain(str(t)).lower()
    return re.sub(r"[^a-z0-9_]", "", t)


def _uniq(seq):
    out, seen = [], set()
    for x in seq:
        k = x.lower()
        if x and k not in seen:
            seen.add(k)
            out.append(x)
    return out


def find_channel(start):
    d = os.path.abspath(start)
    for _ in range(4):
        p = os.path.join(d, "channel.json")
        if os.path.exists(p):
            try:
                with open(p, encoding="utf-8") as f:
                    return json.load(f)
            except Exception:
                return {}
        d = os.path.dirname(d)
    return {}


def build(story, channel=None, duration=0.0):
    """Return {platform: {title, description, hashtags[], tags[]}, 'pinned_comment': str, 'warnings': []}."""
    channel = channel or {}
    pub = story.get("publish") or {}
    legacy = pub.get("platforms") or {}
    handle = (story.get("brand") or {}).get("handle") or channel.get("handle", "")
    base_title = pub.get("title") or story.get("title", "")
    base_desc = pub.get("description") or pub.get("caption", "")
    base_tags = list(pub.get("hashtags") or []) + list(channel.get("default_hashtags") or [])
    base_kw = list(pub.get("tags") or pub.get("keywords") or [])
    series = channel.get("series_name", "")
    kit, warns = {}, []
    for key, name in PLATFORMS:
        p = dict(legacy.get(key) or {})
        p.update(pub.get(key) or {})
        lim = LIMITS[key]
        # ---- hashtags
        hs = [hashtag(h) for h in (p.get("hashtags") or base_tags)]
        hs = _uniq(MUST_HASHTAG[key] + [h for h in hs if h])
        lo, hi = lim["hashtags"]
        hs = hs[:hi]
        if len(hs) < lo:
            warns.append(f"{name}: only {len(hs)} hashtags (aim for {lo}-{hi})")
        tagline = " ".join("#" + h for h in hs)
        # ---- title
        title = (p.get("title") or base_title).strip()
        if key == "youtube":
            title = re.sub(r"\s*#shorts\b", "", title, flags=re.I).strip()
            if len(title) + 8 <= lim["title"]:
                title += " #shorts"
        if len(title) > lim["title"]:
            warns.append(f"{name}: title is {len(title)} chars, trimmed to {lim['title']}")
            title = title[: lim["title"] - 1].rstrip() + "…"
        # ---- description
        desc = (p.get("description") or p.get("caption") or base_desc).strip()
        cta = p.get("cta", CTA[key]).replace("{handle}", handle) if handle else ""
        parts = [desc]
        if cta and cta not in desc:
            parts.append(cta)
        if key == "youtube" and series and series not in desc:
            parts.append(f"Series: {series}")
        body = "\n\n".join(x for x in parts if x)
        # hashtags go at the end of the description on every platform
        desc_full = body + ("\n\n" + tagline if tagline else "")
        if len(desc_full) > lim["description"]:
            warns.append(f"{name}: description is {len(desc_full)} chars (max {lim['description']})")
        if key == "tiktok" and len(body) > 150:
            warns.append("TikTok: keep the caption before hashtags under ~150 chars (only that shows without 'more')")
        # ---- tags (keywords)
        kw = [str(t).strip().lstrip("#") for t in (p.get("tags") or base_kw)]
        kw = _uniq([t for t in kw if t])
        if key in ("youtube", "facebook"):
            # add accent-free twins: people search both ways
            twins = [_plain(t) for t in kw if _plain(t) != t]
            kw = _uniq(kw + twins)
        cap = lim["tags_chars"]
        out_kw, used = [], 0
        for t in kw:
            cost = len(t) + (2 if " " in t else 0) + (1 if out_kw else 0)  # YouTube counts quotes + commas
            if used + cost > cap:
                break
            out_kw.append(t)
            used += cost
        if len(out_kw) < 5:
            warns.append(f"{name}: only {len(out_kw)} tags/keywords (aim for 8-15)")
        kit[key] = {"name": name, "title": title, "description": desc_full, "hashtags": ["#" + h for h in hs],
                    "tags": out_kw, "tags_chars": used}
    kit["pinned_comment"] = pub.get("pinned_comment", "")
    kit["duration"] = round(duration, 1)
    kit["warnings"] = warns
    return kit


def render_md(kit, video_name):
    L = [f"# Gói đăng bài — `{video_name}`", "",
         f"Video {kit['duration']}s · 1080×1920 · H.264/AAC · -14 LUFS — đăng cùng một file lên cả 3 nền tảng.", ""]
    for key, name in PLATFORMS:
        p = kit[key]
        L += [f"## {name}", ""]
        L += [f"**Tiêu đề** ({len(p['title'])}/{LIMITS[key]['title']} ký tự)", "", "```", p["title"], "```", ""]
        L += ["**Mô tả** (đã gồm hashtag ở cuối)", "", "```", p["description"], "```", ""]
        L += ["**Hashtag**", "", "```", " ".join(p["hashtags"]), "```", ""]
        label = {"youtube": "Thẻ tags (YouTube Studio → Thêm → Thẻ, dán nguyên dòng)",
                 "facebook": "Thẻ tags (Meta Business Suite → Tuỳ chọn → Thẻ)",
                 "tiktok": "Từ khoá / tags (dùng trong tiêu đề + SEO tìm kiếm TikTok)"}[key]
        L += [f"**{label}** ({p['tags_chars']}/{LIMITS[key]['tags_chars']} ký tự)", "", "```", ", ".join(p["tags"]),
              "```", ""]
    if kit.get("pinned_comment"):
        L += ["## Bình luận ghim (cả 3 nền tảng)", "", "```", kit["pinned_comment"], "```", ""]
    L += ["## Mẹo đăng", "",
          "- Giờ vàng (VN): 11:30–12:30 và 19:30–22:30. Ảnh bìa: `cover.jpg`.",
          "- YouTube: chọn đúng 'Không dành cho trẻ em' nếu khán giả chính không phải trẻ em.",
          "- Ghim bình luận ngay khi đăng; trả lời 10 bình luận đầu tiên trong 30 phút.", ""]
    if kit.get("warnings"):
        L += ["## Cảnh báo", ""] + [f"- {w}" for w in kit["warnings"]] + [""]
    return "\n".join(L)


def write(story, out_dir, video_name, duration, base_dir="."):
    kit = build(story, find_channel(base_dir), duration)
    with open(os.path.join(out_dir, "publish.md"), "w", encoding="utf-8") as f:
        f.write(render_md(kit, video_name))
    with open(os.path.join(out_dir, "publish.json"), "w", encoding="utf-8") as f:
        json.dump(kit, f, ensure_ascii=False, indent=2)
    return kit
