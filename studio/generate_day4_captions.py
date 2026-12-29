"""Offline adapter extracted from production generate_day4_captions. Use app.py."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parent.parent
WORK = ROOT / "work"


import caption_text_validator as V

# Approved Day 3 caption style (identical to work/live_highlight_captions.py).
FPS = 30000 / 1001
FONT = Path(r"C:\Windows\Fonts\seguibli.ttf")
WIDTH, HEIGHT = 1080, 1920
MAX_FONT = 76
SPACING = 18
BASE_Y = 1440
ACTIVE_BG = "#EACC1C"
ACTIVE_FG = "#111111"
INACTIVE_FG = "#FFFFFF"
OUTLINE = "#080808"
OUTLINE_WIDTH = 6
MAX_GROUP_WORDS = 4
MAX_GAP = 0.40
MAX_GROUP_SPAN = 2.4
MAX_GROUP_CHARS = 30
MAX_TEXT_WIDTH = 920  # total + 24 <= 920, same as Day 3 generator
FRAME_MARGIN = 24

PREFIX = "RAZCAP_D4_"
TRACK = 6  # zero-based V7 caption track

DEFAULT_BASELINE = ROOT / "work/cache/day4_before.json"
DEFAULT_WORDS = ROOT / "outputs/day4/captions/roman_timeline_words.json"
DEFAULT_MAPPED = ROOT / "outputs/day4/captions/mapped_words.json"
DEFAULT_OUT = ROOT / "outputs/day4/captions"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def frame(t):
    return round(float(t) * FPS)


def build_groups(words):
    """Group Roman words with the exact Day 3 generator rules."""
    groups = []
    group = []
    for w in words:
        w = dict(w)
        w["text"] = str(w["text"]).strip().upper()
        if not w["text"]:
            continue
        if group and (
            len(group) >= MAX_GROUP_WORDS
            or float(w["start"]) - float(group[-1]["end"]) > MAX_GAP
            or float(w["end"]) - float(group[0]["start"]) > MAX_GROUP_SPAN
            or len(" ".join(x["text"] for x in group)) + len(w["text"]) > MAX_GROUP_CHARS
        ):
            groups.append(group)
            group = []
        group.append(w)
    if group:
        groups.append(group)
    return groups


def fit_group(draw, texts):
    """Automatic fitting identical to work/live_highlight_captions.generate()."""
    font = None
    boxes = widths = total = None
    size = None
    for size in range(MAX_FONT, 11, -1):
        font = ImageFont.truetype(str(FONT), size)
        boxes = [draw.textbbox((0, 0), t, font=font) for t in texts]
        widths = [b[2] - b[0] for b in boxes]
        total = sum(widths) + SPACING * (len(texts) - 1)
        if total + 24 <= MAX_TEXT_WIDTH:
            break
    if font is None or total + 24 > MAX_TEXT_WIDTH:
        raise RuntimeError(f"Caption group cannot fit the approved width: {texts}")
    return size, font, boxes, widths, total


def preflight_words(words_path, mapped_path):
    """Mandatory text/font/timing validation before any rendering."""
    if not FONT.is_file():
        raise RuntimeError(f"Approved caption font missing: {FONT}")
    cmap = V.font_codepoints(FONT)
    missing_ascii = [chr(c) for c in range(0x20, 0x7F) if c not in cmap]
    arabic = sum(1 for c in cmap if 0x0600 <= c <= 0x06FF)
    if missing_ascii or arabic:
        raise RuntimeError(
            f"Font gate failed: missing_ascii={missing_ascii[:10]} arabic_mapped={arabic}"
        )
    mapped_arg = str(mapped_path) if mapped_path and Path(mapped_path).is_file() else None
    errors, words = V.validate_words(str(words_path), mapped_arg, uppercase=True)
    if errors:
        print("FAIL - word file failed caption_text_validator; nothing rendered.")
        for e in errors[:30]:
            print("  FAIL", e)
        raise SystemExit(1)
    print(f"Font gate: {FONT} (ASCII mapped, Arabic-block mapped=0)")
    print(f"Word gate: {len(words)} words validated (Latin/ASCII only, timing preserved).")
    return words


def plan_records(groups, baseline_clips):
    """Compute caption frame ranges and verify no overlap with baseline V7."""
    records = []
    prev_end = None
    for gi, g in enumerate(groups):
        texts = [w["text"] for w in g]
        # Group-level mandatory text check immediately before planning render.
        for t in texts:
            issues = V.validate_text(t, uppercase=True)
            if issues:
                raise RuntimeError(f"Group {gi} failed text validation: {t!r} {issues}")
        for active, w in enumerate(g):
            start = frame(w["start"])
            end = frame(w["end"])
            if active + 1 < len(g) and float(g[active + 1]["start"]) - float(w["end"]) <= 0.25:
                end = frame(g[active + 1]["start"])
            if end <= start:
                continue
            if prev_end is not None and start < prev_end:
                start = prev_end
            if end <= start:
                continue
            records.append({
                "group": gi,
                "active": active,
                "startFrame": start,
                "endFrame": end,
                "text": " ".join(texts),
            })
            prev_end = end

    # Protect all pre-existing V7 clips from frame overlap.
    baseline_frames = []
    for c in baseline_clips:
        bs = round(float(c["start"]) * FPS)
        be = round(float(c["end"]) * FPS)
        baseline_frames.append((bs, be, c.get("name", "")))
    for r in records:
        sf, ef = r["startFrame"], r["endFrame"]
        for bs, be, name in baseline_frames:
            if sf < be and ef > bs:
                raise RuntimeError(
                    f"Generated caption {sf}-{ef} ({r['text']!r}) overlaps existing V7 clip "
                    f"{name!r} at {bs}-{be}"
                )
    return records


def render(groups, plan, out_dir):
    folder = Path(out_dir) / "v2_word_graphics"
    folder.mkdir(parents=True, exist_ok=True)
    by_group = {}
    for r in plan:
        by_group.setdefault(r["group"], []).append(r)

    manifest = []
    for gi, g in enumerate(groups):
        texts = [w["text"] for w in g]
        probe = Image.new("RGBA", (WIDTH, HEIGHT))
        probe_draw = ImageDraw.Draw(probe)
        size, font, boxes, widths, total = fit_group(probe_draw, texts)
        x0 = (WIDTH - total) / 2
        for r in by_group.get(gi, []):
            canvas = Image.new("RGBA", (WIDTH, HEIGHT))
            d = ImageDraw.Draw(canvas)
            x = x0
            for i, t in enumerate(texts):
                tx = x - boxes[i][0]
                y = BASE_Y
                b = d.textbbox((tx, y), t, font=font)
                if i == r["active"]:
                    d.rounded_rectangle(
                        (b[0] - 8, b[1] - 6, b[2] + 8, b[3] + 6),
                        radius=14,
                        fill=ACTIVE_BG,
                    )
                d.text(
                    (tx, y),
                    t,
                    font=font,
                    fill=ACTIVE_FG if i == r["active"] else INACTIVE_FG,
                    stroke_width=0 if i == r["active"] else OUTLINE_WIDTH,
                    stroke_fill=OUTLINE,
                )
                x += widths[i] + SPACING
            name = f"{PREFIX}{gi:05d}_{r['startFrame']}.png"
            path = folder / name
            with path.open('xb') as stream: canvas.save(stream,format='PNG',compress_level=2)
            manifest.append({
                "path": str(path.resolve()),
                "startFrame": r["startFrame"],
                "endFrame": r["endFrame"],
                "text": r["text"],
                "active": r["active"],
            })
    return manifest


