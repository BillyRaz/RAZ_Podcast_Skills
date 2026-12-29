"""Offline adapter extracted from production caption_text_validator. Use app.py."""
from __future__ import annotations

import argparse
import json
import struct
import sys
from collections import Counter
from pathlib import Path

FONT_PATH = Path(r"C:\Windows\Fonts\seguibli.ttf")

# Unicode blocks that must never reach a rendered caption.
NATIVE_SCRIPT_RANGES = [
    (0x0600, 0x06FF, "Arabic (incl. Urdu)"),
    (0x0750, 0x077F, "Arabic Supplement"),
    (0x08A0, 0x08FF, "Arabic Extended-A"),
    (0xFB50, 0xFDFF, "Arabic Presentation Forms-A"),
    (0xFE70, 0xFEFF, "Arabic Presentation Forms-B"),
    (0x0590, 0x05FF, "Hebrew"),
    (0x0900, 0x097F, "Devanagari"),
    (0x3000, 0x303F, "CJK punctuation"),
    (0x4E00, 0x9FFF, "CJK"),
    (0x1F000, 0x1FAFF, "Emoji / symbols"),
]

REPLACEMENT_CHARS = {"\uFFFD": "Unicode replacement character"}


# --------------------------------------------------------------------------
# Font coverage (TTF cmap parser - no fontTools required)
# --------------------------------------------------------------------------

def _u16(data, off):
    return struct.unpack(">H", data[off:off + 2])[0]


def _u32(data, off):
    return struct.unpack(">I", data[off:off + 4])[0]


def _parse_cmap_format4(data, base):
    seg_count = _u16(data, base + 6) // 2
    end_codes = base + 14
    start_codes = end_codes + 2 * seg_count + 2
    id_deltas = start_codes + 2 * seg_count
    id_range_offsets = id_deltas + 2 * seg_count
    cps = set()
    for i in range(seg_count):
        end = _u16(data, end_codes + 2 * i)
        start = _u16(data, start_codes + 2 * i)
        delta = _u16(data, id_deltas + 2 * i)
        range_off_pos = id_range_offsets + 2 * i
        range_off = _u16(data, range_off_pos)
        for cp in range(start, end + 1):
            if cp == 0xFFFF:
                continue
            if range_off == 0:
                glyph = (cp + delta) & 0xFFFF
            else:
                addr = range_off_pos + range_off + 2 * (cp - start)
                if addr + 2 > len(data):
                    continue
                glyph = _u16(data, addr)
                if glyph != 0:
                    glyph = (glyph + delta) & 0xFFFF
            if glyph != 0:
                cps.add(cp)
    return cps


def _parse_cmap_format12(data, base):
    n_groups = _u32(data, base + 12)
    cps = set()
    for i in range(n_groups):
        g = base + 16 + i * 12
        start, end, glyph = _u32(data, g), _u32(data, g + 4), _u32(data, g + 8)
        for cp in range(start, end + 1):
            if glyph + (cp - start) != 0:
                cps.add(cp)
    return cps


def font_codepoints(font_path=FONT_PATH):
    """Return the set of Unicode code points mapped to real glyphs by the font."""
    font_path = Path(font_path)
    data = font_path.read_bytes()
    num_tables = _u16(data, 4)
    cmap_off = None
    for i in range(num_tables):
        rec = 12 + i * 16
        tag = data[rec:rec + 4]
        if tag == b"cmap":
            cmap_off = _u32(data, rec + 8)
            break
    if cmap_off is None:
        raise RuntimeError(f"No cmap table in {font_path}")
    n_sub = _u16(data, cmap_off + 2)
    subtables = []
    for i in range(n_sub):
        rec = cmap_off + 4 + i * 8
        plat = _u16(data, rec)
        enc = _u16(data, rec + 2)
        sub = cmap_off + _u32(data, rec + 4)
        fmt = _u16(data, sub)
        subtables.append((plat, enc, sub, fmt))
    # Prefer full Unicode (format 12), otherwise Windows Unicode BMP (format 4).
    for plat, enc, sub, fmt in subtables:
        if fmt == 12 and (plat == 3 and enc == 10 or plat == 0):
            return _parse_cmap_format12(data, sub)
    for plat, enc, sub, fmt in subtables:
        if fmt == 4 and (plat == 3 and enc == 1 or plat == 0):
            return _parse_cmap_format4(data, sub)
    raise RuntimeError(f"No usable Unicode cmap in {font_path}")


_FONT_CMAP_CACHE = {}


def font_supported(ch, font_path=FONT_PATH):
    key = str(font_path)
    if key not in _FONT_CMAP_CACHE:
        _FONT_CMAP_CACHE[key] = font_codepoints(font_path)
    return ord(ch) in _FONT_CMAP_CACHE[key]


# --------------------------------------------------------------------------
# Text validation
# --------------------------------------------------------------------------

def _native_block(cp):
    for lo, hi, name in NATIVE_SCRIPT_RANGES:
        if lo <= cp <= hi:
            return name
    return None


def validate_text(text, *, font_path=FONT_PATH, uppercase=False,
                  allow_lowercase=False):
    """Return a list of issue dicts for one caption string (empty = valid)."""
    issues = []

    def add(code, msg, **extra):
        issues.append({"code": code, "message": msg, **extra})

    if not isinstance(text, str):
        add("NOT_STRING", f"caption text is {type(text).__name__}, not str")
        return issues
    if text == "":
        add("EMPTY", "caption text is empty")
        return issues
    if text != text.strip():
        add("WHITESPACE_EDGE", f"leading/trailing whitespace: {text!r}")
    if "  " in text:
        add("DOUBLE_SPACE", f"consecutive spaces: {text!r}")
    if "\uFFFD" in text:
        add("REPLACEMENT_CHAR", f"Unicode replacement character in {text!r}")

    seen = set()
    for ch in text:
        cp = ord(ch)
        if ch in seen:
            continue
        seen.add(ch)
        block = _native_block(cp)
        if block:
            add("NATIVE_SCRIPT",
                f"native/non-Latin character {ch!r} U+{cp:04X} ({block}) in {text!r}")
            continue
        if not (0x20 <= cp <= 0x7E):
            add("NON_ASCII",
                f"non-ASCII character {ch!r} U+{cp:04X} in {text!r}")
            continue
        if not font_supported(ch, font_path):
            add("FONT_UNSUPPORTED",
                f"character {ch!r} U+{cp:04X} is not mapped in {font_path.name}")

    if uppercase and not allow_lowercase and text != text.upper():
        add("LOWERCASE", f"rendered caption must be uppercase: {text!r}")
    return issues


# --------------------------------------------------------------------------
# File validators
# --------------------------------------------------------------------------

def _load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def validate_words(path, mapped_path=None, uppercase=True,
                   font_path=FONT_PATH):
    data = _load(path)
    if not isinstance(data, list):
        return [f"word file is not a list: {path}"], []
    mapped = None
    if mapped_path:
        mapped = _load(mapped_path)
        if not isinstance(mapped, list):
            return [f"mapped word file is not a list: {mapped_path}"], []
        if len(data) > len(mapped):
            return [f"roman words ({len(data)}) exceed mapped words ({len(mapped)})"], []

    errors = []
    prev_end = None
    mapped_by_id = {}
    if mapped is not None:
        mapped_by_id = {m.get("id"): m for m in mapped}
        if len(mapped_by_id) != len(mapped):
            return ["duplicate/missing ids in mapped_words.json"], []

    for i, w in enumerate(data):
        text = w.get("text")
        for issue in validate_text(text, font_path=font_path, uppercase=uppercase):
            errors.append(f"[{i}] {issue['code']}: {issue['message']}")
        for k in ("start", "end"):
            if not isinstance(w.get(k), (int, float)):
                errors.append(f"[{i}] MISSING_TIMING: {k} missing/non-numeric")
        if all(isinstance(w.get(k), (int, float)) for k in ("start", "end")):
            if w["end"] <= w["start"]:
                errors.append(f"[{i}] BAD_TIMING: end <= start ({w['start']}..{w['end']})")
            if prev_end is not None and w["start"] < prev_end - 1e-6:
                errors.append(f"[{i}] OUT_OF_ORDER/OVERLAP: start {w['start']} < prev end {prev_end}")
            prev_end = w["end"]
        if mapped is not None:
            ids = w.get("source_word_ids") or [w.get("id")]
            src = [mapped_by_id.get(k) for k in ids]
            if any(m is None for m in src):
                errors.append(f"[{i}] SOURCE_WORD_ID_MISSING: {ids}")
            else:
                exp_start = min(float(m["start"]) for m in src)
                exp_end = max(float(m["end"]) for m in src)
                if isinstance(w.get("start"), (int, float)) and abs(float(w["start"]) - exp_start) > 1e-6:
                    errors.append(
                        f"[{i}] TIMING_CHANGED: start roman={w.get('start')} mapped={exp_start} "
                        f"({src[0].get('urdu', '')})")
                if isinstance(w.get("end"), (int, float)) and abs(float(w["end"]) - exp_end) > 1e-6:
                    errors.append(
                        f"[{i}] TIMING_CHANGED: end roman={w.get('end')} mapped={exp_end} "
                        f"({src[0].get('urdu', '')})")
                if "urdu" in w and len(src) == 1 and w["urdu"] != src[0].get("urdu"):
                    errors.append(f"[{i}] SOURCE_WORD_CHANGED: {w['urdu']!r} vs {src[0].get('urdu')!r}")
    return errors, data


def validate_manifest(path, font_path=FONT_PATH):
    data = _load(path)
    if not isinstance(data, list):
        return [f"manifest is not a list: {path}"], []
    errors = []
    prev_end = None
    for i, r in enumerate(data):
        text = r.get("text")
        for issue in validate_text(text, font_path=font_path, uppercase=True):
            errors.append(f"[{i}] {issue['code']}: {issue['message']}")
        sf, ef = r.get("startFrame"), r.get("endFrame")
        if not isinstance(sf, int) or not isinstance(ef, int):
            errors.append(f"[{i}] BAD_FRAME: startFrame/endFrame not int")
        else:
            if ef <= sf:
                errors.append(f"[{i}] BAD_FRAME: endFrame <= startFrame ({sf}..{ef})")
            if prev_end is not None and sf < prev_end:
                errors.append(f"[{i}] OVERLAP: startFrame {sf} < prev endFrame {prev_end}")
            prev_end = ef
        active = r.get("active")
        words = (text or "").split()
        if not isinstance(active, int) or active < 0 or active >= len(words):
            errors.append(f"[{i}] BAD_ACTIVE: active={active!r} for {text!r}")
        p = Path(r.get("path", ""))
        if not p.is_file():
            errors.append(f"[{i}] MISSING_FILE: {p}")
        else:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    if im.size != (1080, 1920):
                        errors.append(f"[{i}] BAD_SIZE: {p.name} is {im.size}, expected 1080x1920")
                    if im.mode != "RGBA":
                        errors.append(f"[{i}] BAD_MODE: {p.name} is {im.mode}, expected RGBA")
            except Exception as e:  # pragma: no cover
                errors.append(f"[{i}] PNG_UNREADABLE: {p.name}: {e}")
    return errors, data


# --------------------------------------------------------------------------
# Read-only audit of existing artifacts
# --------------------------------------------------------------------------

def _has_native(s):
    return any(_native_block(ord(ch)) for ch in s)


def _walk_strings(x, loc, out, key=None):
    if isinstance(x, dict):
        for k, v in x.items():
            _walk_strings(v, loc + [str(k)], out, str(k))
    elif isinstance(x, list):
        for i, v in enumerate(x):
            _walk_strings(v, loc + [str(i)], out, key)
    elif isinstance(x, str) and _has_native(x):
        out.append(("/".join(loc[-4:]), key, x[:40]))


def audit_root(root, font_path=FONT_PATH):
    """Audit every JSON/text caption artifact under root for native script.

    Rendered-string fields ('captions[].text', 'text', v2 manifests) are
    failures. Metadata fields ('urdu' in ASR/word-mapping files) are reported
    as informational only because they are never rendered.
    """
    root = Path(root)
    failures, warnings, scanned = [], [], 0
    for p in sorted(root.rglob("*")):
        if not p.is_file() or "bulk_import_batches" in p.parts:
            continue
        suffix = p.suffix.lower()
        if suffix not in (".json", ".srt", ".ass", ".vtt", ".txt"):
            continue
        if suffix in (".txt",):
            if not any(k in p.name.lower() for k in ("caption", "roman", "transcript", "subtitle")):
                continue
            scanned += 1
            txt = p.read_text(encoding="utf-8-sig", errors="replace")
            if _has_native(txt):
                # ASR transcript review is source metadata, not rendered.
                if p.name == "transcript_review.txt":
                    warnings.append((str(p), "source ASR review text (metadata, never rendered)"))
                else:
                    failures.append((str(p), "text file contains native script"))
            continue
        scanned += 1
        try:
            data = json.loads(p.read_text(encoding="utf-8-sig"))
        except Exception:
            continue
        hits = []
        _walk_strings(data, [], hits)
        if not hits:
            continue
        # Classify hits
        rendered_hits = [h for h in hits if h[1] == "text" or "captions/" in h[0]]
        meta_hits = [h for h in hits if h[1] in ("urdu", "w")]
        if rendered_hits:
            failures.append((str(p), f"{len(rendered_hits)} rendered-string hit(s), e.g. {rendered_hits[:2]}"))
        if meta_hits and p.suffix.lower() == ".json":
            warnings.append((str(p), f"{len(meta_hits)} metadata field hit(s) (e.g. 'urdu'/'w'; not rendered)"))
    return scanned, failures, warnings


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------

def _print_issues(errors, limit=30):
    for e in errors[:limit]:
        print("  FAIL", e)
    if len(errors) > limit:
        print(f"  ... {len(errors) - limit} more failure(s)")


