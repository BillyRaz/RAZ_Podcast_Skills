"""Offline adapter extracted from production map_day4_words. Use app.py."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


import roman_urdu_converter as converter

DEFAULT_BASELINE = ROOT / "work/cache/day4_before.json"
DEFAULT_ASR = ROOT / "work/cache/asr/full_turbo.json"
DEFAULT_MAPPING = ROOT / "studio/config/roman_urdu_mapping.json"
DEFAULT_OUT = ROOT / "outputs/day4/captions"


def load(path):
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def parse_runs(spec, total):
    runs = []
    for part in spec.split(","):
        part = part.strip()
        if not part:
            continue
        if "-" in part:
            lo, hi = part.split("-", 1)
            lo, hi = int(lo), int(hi)
            if lo > hi:
                raise ValueError(f"bad run range: {part}")
            runs.extend(range(lo, hi + 1))
        else:
            runs.append(int(part))
    runs = sorted(set(runs))
    if not runs or any(r < 1 or r > total for r in runs):
        raise ValueError(f"runs {runs} must be within 1..{total}")
    return runs


def audio_runs(baseline):
    clips = sorted(baseline["audioTracks"][0]["clips"], key=lambda c: float(c["start"]))
    runs = []
    for c in clips:
        if not runs or float(c["start"]) > max(float(x["end"]) for x in runs[-1]) + 0.15:
            runs.append([c])
        else:
            runs[-1].append(c)
    return runs


def v7_covers(v7, t):
    for c in v7:
        if float(c["start"]) <= t < float(c["end"]):
            return True
    return False


def map_raw_words(baseline, asr, runs_spec, skip, track):
    runs = audio_runs(baseline)
    selected_runs = parse_runs(runs_spec, len(runs))
    asr_words = [w for seg in asr["segments"] for w in seg.get("words", []) if w.get("w", "").strip()]
    v7 = baseline["videoTracks"][track-1]["clips"]

    selected_names={c['name'] for i in selected_runs for c in runs[i-1]}
    if len(selected_names)>1 and any(not w.get('source_clip') for w in asr_words):
        raise ValueError('Separate source labels required for multiple recordings')
    mapped = []
    for ri in selected_runs:
        run_words = []
        for clip in runs[ri - 1]:
            ts, te = float(clip["start"]), float(clip["end"])
            si, so = float(clip["inPoint"]), float(clip["outPoint"])
            for w in asr_words:
                if w.get("source_clip") and w["source_clip"] != clip["name"]: continue
                ws, we = float(w["s"]), float(w["e"])
                mid = (ws + we) / 2
                if not (si <= mid < so):
                    continue
                st = ts + max(ws, si) - si
                en = ts + min(we, so) - si
                if en <= st:
                    continue
                run_words.append({
                    "reel": ri,
                    "start": round(st, 6),
                    "end": round(en, 6),
                    "source_start": ws,
                    "source_end": we,
                    "source_clip": clip["name"],
                    "urdu": w["w"].strip(),
                    "confidence": w.get("p"),
                })
        run_words.sort(key=lambda x: (x["start"], x["end"]))
        if ri in skip:
            run_words=[w for w in run_words if not v7_covers(v7,(w["start"]+w["end"])/2)]
        if not run_words:
            raise ValueError(f"No uncovered words in run {ri}")
        mapped.extend(run_words)

    mapped.sort(key=lambda x: (x["start"], x["end"]))
    for i, w in enumerate(mapped):
        w["id"] = i
    return mapped, selected_runs, runs


