"""Local word timestamps, with an explicit separate model download."""
import argparse, json
from pathlib import Path

def main():
    p = argparse.ArgumentParser()
    p.add_argument("media", nargs="*", type=Path)
    p.add_argument("--model", type=Path, default=Path("models/turbo"))
    p.add_argument("--download", action="store_true")
    p.add_argument("--language", default="ur")
    p.add_argument("--device", choices=["cpu", "cuda"], default="cpu")
    p.add_argument("--out", type=Path, default=Path("private/asr.json"))
    a = p.parse_args()
    if a.download:
        from huggingface_hub import snapshot_download
        snapshot_download("dropbox-dash/faster-whisper-large-v3-turbo", local_dir=str(a.model))
        if not a.media:
            return
    if not a.media or not all(x.is_file() for x in a.media):
        p.error("Supply existing source recordings")
    if len({x.name.casefold() for x in a.media}) != len(a.media):
        p.error("Duplicate source filenames cannot be mapped safely")
    if a.out.exists() or not (a.model / "model.bin").exists():
        p.error("Choose a new output path and install a local CTranslate2 model")
    from faster_whisper import WhisperModel
    model = WhisperModel(str(a.model), device=a.device, local_files_only=True,
                         compute_type="int8" if a.device=="cpu" else "int8_float16")
    rows = []
    for src in a.media:
        segments, _ = model.transcribe(str(src), language=a.language, word_timestamps=True,
                                       condition_on_previous_text=False, beam_size=4)
        for s in segments:
            rows.append(dict(text=s.text, words=[dict(w=w.word, s=w.start, e=w.end,
                        p=w.probability, source_clip=src.name) for w in s.words or []]))
    if not any(row["words"] for row in rows):
        p.error("No speech detected")
    a.out.parent.mkdir(parents=True, exist_ok=True)
    with a.out.open("x", encoding="utf8") as f:
        json.dump(dict(segments=rows), f, ensure_ascii=False)

if __name__ == "__main__":
    main()

