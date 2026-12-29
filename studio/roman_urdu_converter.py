"""Offline adapter extracted from production roman_urdu_converter. Use app.py."""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent
DEFAULT_MAPPING = ROOT / "studio/config/roman_urdu_mapping.json"


def _load_json(path: Path) -> Any:
    return json.loads(Path(path).read_text(encoding="utf-8-sig"))


def load_mapping(path: str | Path = DEFAULT_MAPPING) -> dict[str, Any]:
    """Load and validate a persisted Roman Urdu mapping JSON document."""
    path = Path(path)
    doc = _load_json(path)
    if not isinstance(doc, dict):
        raise ValueError(f"Mapping file must be a JSON object: {path}")
    token_map = doc.get("token_map")
    if not isinstance(token_map, dict) or not token_map:
        raise ValueError("Mapping file requires a non-empty 'token_map' object")
    clean_map: dict[str, str] = {}
    for token, roman in token_map.items():
        if not isinstance(token, str) or not token.strip():
            raise ValueError(f"Invalid token key in mapping: {token!r}")
        if not isinstance(roman, str) or not roman.strip():
            raise ValueError(f"Invalid Roman mapping for {token!r}: {roman!r}")
        clean_map[token.strip()] = roman.strip().upper()

    rules = doc.get("phrase_rules", [])
    if not isinstance(rules, list):
        raise ValueError("'phrase_rules' must be a list")
    clean_rules = []
    for idx, rule in enumerate(rules):
        if not isinstance(rule, dict):
            raise ValueError(f"phrase_rules[{idx}] must be an object")
        tokens = rule.get("tokens")
        roman = rule.get("roman")
        if not isinstance(tokens, list) or not tokens or not all(isinstance(t, str) and t.strip() for t in tokens):
            raise ValueError(f"phrase_rules[{idx}] has invalid 'tokens'")
        if not isinstance(roman, list) or not roman or not all(isinstance(t, str) and t.strip() for t in roman):
            raise ValueError(f"phrase_rules[{idx}] has invalid 'roman'")
        if len(roman) > len(tokens):
            raise ValueError(f"phrase_rules[{idx}] cannot expand tokens into more Roman words")
        clean_rules.append({
            "tokens": tuple(t.strip() for t in tokens),
            "roman": [r.strip().upper() for r in roman],
            "note": str(rule.get("note", "")),
            "max_gap_seconds": float(rule.get("max_gap_seconds", 0.75)),
        })
    clean_rules.sort(key=lambda r: len(r["tokens"]), reverse=True)
    return {
        "path": str(path.resolve()),
        "token_map": clean_map,
        "phrase_rules": clean_rules,
        "raw": doc,
    }


def _num(value: Any, *, field: str, index: int) -> float:
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"Input word {index}: field '{field}' must be numeric, got {value!r}")
    return float(value)


def _extract_token(obj: dict[str, Any]) -> str | None:
    for key in ("urdu", "w", "word", "source_text", "source"):
        value = obj.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    # Accept 'text' only for raw ASR/transcript inputs where it is source script;
    # Roman output files should be fed with 'urdu'/'w' instead.
    value = obj.get("text")
    if isinstance(value, str) and value.strip():
        return value.strip()
    return None


def normalize_input(data: Any, *, source_label: str = "input") -> list[dict[str, Any]]:
    """Return source words from supported transcript JSON shapes."""
    raw_words: list[dict[str, Any]] = []
    base_meta: dict[str, Any] = {}

    if isinstance(data, list):
        raw_words = data
    elif isinstance(data, dict):
        base_meta = {k: v for k, v in data.items() if k not in ("segments", "words")}
        if isinstance(data.get("segments"), list):
            for seg_i, seg in enumerate(data["segments"]):
                if not isinstance(seg, dict):
                    raise ValueError(f"{source_label}: segment {seg_i} is not an object")
                words = seg.get("words")
                if not isinstance(words, list):
                    raise ValueError(f"{source_label}: segment {seg_i} has no word-level 'words' list")
                seg_meta = {k: v for k, v in seg.items() if k in ("reel",)}
                for w in words:
                    if isinstance(w, dict):
                        merged = dict(seg_meta)
                        merged.update(w)
                        raw_words.append(merged)
                    else:
                        raise ValueError("Malformed segment word")
        elif isinstance(data.get("words"), list):
            raw_words = data["words"]
        else:
            raise ValueError(
                f"{source_label}: expected a JSON list, or an object with 'segments[].words' or 'words'"
            )
    else:
        raise ValueError(f"{source_label}: top-level JSON must be a list or object")

    if not raw_words:
        raise ValueError(f"{source_label}: no word entries found")

    out: list[dict[str, Any]] = []
    seen_ids: set[Any] = set()
    for i, obj in enumerate(raw_words):
        if not isinstance(obj, dict):
            raise ValueError(f"Input word {i} is not an object")
        token = _extract_token(obj)
        if not token:
            raise ValueError(f"Input word {i} has no source token field (urdu/w/word/text)")
        start_raw = obj["start"] if "start" in obj else obj.get("s")
        end_raw = obj["end"] if "end" in obj else obj.get("e")
        if start_raw is None or end_raw is None:
            raise ValueError(f"Input word {i} ({token!r}) is missing word-level start/end timing")
        start = _num(start_raw, field="start/s", index=i)
        end = _num(end_raw, field="end/e", index=i)
        if end <= start:
            raise ValueError(f"Input word {i} ({token!r}) has end <= start ({start}..{end})")
        word_id = obj.get("id", i)
        if isinstance(word_id, bool) or not isinstance(word_id, (int, str)):
            raise ValueError(f"Input word {i} has invalid id {word_id!r}")
        if word_id in seen_ids:
            raise ValueError(f"Duplicate source word id {word_id!r}")
        seen_ids.add(word_id)

        norm: dict[str, Any] = {
            "id": word_id,
            "input_index": i,
            "urdu": token,
            "start": start,
            "end": end,
        }
        for key in ("reel", "source_start", "source_end", "source_clip", "confidence"):
            if key in obj and obj[key] is not None:
                norm[key] = obj[key]
            elif key == "confidence" and "p" in obj and obj["p"] is not None:
                norm[key] = obj["p"]
        # Segment metadata (reel) may be inherited if not set on each word.
        for key, value in base_meta.items():
            if key in ("reel",) and key not in norm and value is not None:
                norm[key] = value
        out.append(norm)
    return out


def _validate_roman_text(text: str, index: int) -> None:
    if not isinstance(text, str) or not text:
        raise ValueError(f"Roman word {index}: empty text")
    if text != text.strip():
        raise ValueError(f"Roman word {index}: leading/trailing whitespace in {text!r}")
    if "  " in text:
        raise ValueError(f"Roman word {index}: double space in {text!r}")
    bad = [ch for ch in text if not (0x20 <= ord(ch) <= 0x7E)]
    if bad:
        raise ValueError(f"Roman word {index}: non-ASCII/non-Latin characters {bad!r} in {text!r}")
    if text != text.upper():
        raise ValueError(f"Roman word {index}: Roman text must be uppercase: {text!r}")


def _same_reel(chunk: list[dict[str, Any]]) -> bool:
    reels = [w.get("reel") for w in chunk if w.get("reel") is not None]
    return len(set(map(str, reels))) <= 1


def convert_words(source_words: list[dict[str, Any]], mapping: dict[str, Any]) -> list[dict[str, Any]]:
    """Convert normalized source words into Roman caption words with timing."""
    token_map: dict[str, str] = mapping["token_map"]
    phrase_rules = mapping.get("phrase_rules", [])
    roman: list[dict[str, Any]] = []
    i = 0
    while i < len(source_words):
        raw = source_words[i]
        rule_used = None
        for rule in phrase_rules:
            tokens = rule["tokens"]
            n = len(tokens)
            if i + n > len(source_words):
                continue
            chunk = source_words[i:i + n]
            if tuple(w["urdu"] for w in chunk) != tokens:
                continue
            if not _same_reel(chunk):
                continue
            # Adjacent source tokens are required; reject a phrase across a long silence.
            gaps = [chunk[j + 1]["start"] - chunk[j]["end"] for j in range(n - 1)]
            if any(g > rule["max_gap_seconds"] or g < -1e-6 for g in gaps):
                continue
            rule_used = (chunk, rule["roman"])
            break

        if rule_used is None:
            token = raw["urdu"]
            if token not in token_map:
                raise KeyError(f"Missing transliteration for token {token!r} at source id {raw['id']}")
            chunk = [raw]
            roman_words = [token_map[token]]
        else:
            chunk, roman_words = rule_used

        if len(roman_words) == 1:
            out = {
                "id": len(roman),
                "start": min(float(w["start"]) for w in chunk),
                "end": max(float(w["end"]) for w in chunk),
                "text": roman_words[0],
                "source_word_ids": [w["id"] for w in chunk],
            }
            if any("reel" in w for w in chunk):
                out["reel"] = chunk[0].get("reel")
            for key in ("source_start", "source_end", "source_clip", "confidence"):
                vals = [w[key] for w in chunk if key in w]
                if vals and len(vals) == len(chunk):
                    if key == "source_start":
                        out[key] = min(float(v) for v in vals)
                    elif key == "source_end":
                        out[key] = max(float(v) for v in vals)
                    elif key == "confidence":
                        out[key] = min(float(v) for v in vals)
                    else:
                        out[key] = vals[0]
            _validate_roman_text(out["text"], out["id"])
            roman.append(out)
        else:
            if len(roman_words) != len(chunk):
                raise ValueError(f"Phrase rule length mismatch for {[w['urdu'] for w in chunk]}")
            for w, text in zip(chunk, roman_words):
                out = {
                    "id": len(roman),
                    "start": float(w["start"]),
                    "end": float(w["end"]),
                    "text": text,
                    "source_word_ids": [w["id"]],
                }
                if "reel" in w:
                    out["reel"] = w["reel"]
                for key in ("source_start", "source_end", "source_clip", "confidence"):
                    if key in w:
                        out[key] = w[key]
                _validate_roman_text(out["text"], out["id"])
                roman.append(out)
        i += len(chunk)
    return roman


def transliterate_file(
    input_path: str | Path,
    mapping_path: str | Path = DEFAULT_MAPPING,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, Any]]:
    """Convenience API: return (normalized_source_words, roman_words, mapping)."""
    mapping = load_mapping(mapping_path)
    source_words = normalize_input(_load_json(Path(input_path)), source_label=str(input_path))
    roman = convert_words(source_words, mapping)
    return source_words, roman, mapping


def _find_missing(source_words: list[dict[str, Any]], mapping: dict[str, Any]) -> list[str]:
    tokens_in_rules = {t for r in mapping.get("phrase_rules", []) for t in r["tokens"]}
    missing = []
    for w in source_words:
        token = w["urdu"]
        if token not in mapping["token_map"] and token not in tokens_in_rules:
            missing.append(token)
    # Tokens in phrase rules still need a default unless only ever used inside a rule.
    # Report missing tokens that are actually not in token_map to make policy explicit.
    missing = [w["urdu"] for w in source_words if w["urdu"] not in mapping["token_map"]]
    return sorted(set(missing))


