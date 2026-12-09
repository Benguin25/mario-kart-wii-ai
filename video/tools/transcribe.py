"""Transcribe the video footage and voice-overs with faster-whisper (small.en, CPU, int8).

Writes footage/transcripts/<name>.txt ([mm:ss] per sentence), <name>.words.json
(word-level timestamps) and index.txt. Runs at below-normal priority so training
keeps the CPU. Files that already have both outputs are skipped, so it can be rerun.

    python video/tools/transcribe.py
"""
import json
import time
from datetime import datetime
from pathlib import Path

import psutil

# Drop priority first so training keeps the CPU; worker threads inherit the class.
psutil.Process().nice(psutil.BELOW_NORMAL_PRIORITY_CLASS)

import av
import av.audio.resampler
import numpy as np
from faster_whisper import WhisperModel

REPO = Path(__file__).resolve().parents[2]
HOME = Path.home()
OUT = REPO / "footage" / "transcripts"
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".mkv", ".avi", ".webm", ".3gp"}


def collect():
    files = []
    files += sorted(p for p in (REPO / "footage" / "phone").iterdir()
                    if p.is_file() and p.suffix.lower() in VIDEO_EXT)
    cutoff = datetime(2026, 12, 8).timestamp()
    # st_ctime is the creation time on Windows.
    files += sorted(p for p in (HOME / "Videos" / "raw").iterdir()
                    if p.is_file() and p.suffix.lower() == ".mp4" and p.stat().st_ctime >= cutoff)
    dl = HOME / "Downloads"
    for n in range(21, 27):
        files.append(dl / f"Record (online-voice-recorder.com) ({n}).mp3")
    return files


def probe(path):
    """Return (duration_seconds, has_audio)."""
    with av.open(str(path)) as c:
        has_audio = any(s.type == "audio" for s in c.streams)
        dur = c.duration / 1_000_000 if c.duration else None
        if dur is None:
            for s in c.streams:
                if s.duration and s.time_base:
                    dur = max(dur or 0, float(s.duration * s.time_base))
    return dur or 0.0, has_audio


def decode_audio(path, sr=16000):
    """Decode to 16 kHz mono float32. faster-whisper's own decoder passes an
    argument (metadata_errors) that the installed PyAV 19 no longer accepts."""
    resampler = av.audio.resampler.AudioResampler(format="s16", layout="mono", rate=sr)
    chunks = []
    with av.open(str(path)) as c:
        stream = next(s for s in c.streams if s.type == "audio")
        for frame in c.decode(stream):
            for out in resampler.resample(frame):
                chunks.append(out.to_ndarray().reshape(-1))
        for out in resampler.resample(None):
            chunks.append(out.to_ndarray().reshape(-1))
    if not chunks:
        return np.zeros(0, dtype=np.float32)
    return np.concatenate(chunks).astype(np.float32) / 32768.0


def mmss(t):
    t = int(t)
    return f"{t // 60:02d}:{t % 60:02d}"


def sentences(words):
    out, cur = [], []
    for w in words:
        cur.append(w)
        if w["word"].rstrip().endswith((".", "?", "!")):
            out.append(cur)
            cur = []
    if cur:
        out.append(cur)
    return [(s[0]["start"], "".join(w["word"] for w in s).strip()) for s in out]


def log(msg):
    print(msg, flush=True)


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    files = collect()
    log(f"{len(files)} files to process")
    model = WhisperModel("small.en", device="cpu", compute_type="int8")

    index, silent, failed = [], [], []
    for i, src in enumerate(files, 1):
        stem = src.stem
        txt_path, json_path = OUT / f"{stem}.txt", OUT / f"{stem}.words.json"
        try:
            dur, has_audio = probe(src)
        except Exception as e:
            failed.append((src, f"could not open: {e}"))
            index.append(f"{src.name} | ? | (unreadable: {e})")
            log(f"[{i}/{len(files)}] FAILED {src.name}: {e}")
            continue

        if json_path.exists() and txt_path.exists():
            data = json.loads(json_path.read_text(encoding="utf-8"))
            sents = sentences(data["words"])
            index.append(f"{src.name} | {mmss(dur)} | {sents[0][1]}")
            log(f"[{i}/{len(files)}] already done {src.name}")
            continue

        if not has_audio:
            silent.append((src, "no audio track"))
            index.append(f"{src.name} | {mmss(dur)} | (silent: no audio track)")
            log(f"[{i}/{len(files)}] silent (no audio) {src.name}")
            continue

        t0 = time.time()
        try:
            audio = decode_audio(src)
            segs, _ = model.transcribe(audio, language="en", word_timestamps=True,
                                       vad_filter=True, beam_size=5)
            words = []
            for seg in segs:
                # Whisper's own threshold for "this segment is not speech" (guards against hallucinations).
                if seg.no_speech_prob > 0.6 and seg.avg_logprob < -1.0:
                    continue
                for w in seg.words or []:
                    words.append({"word": w.word, "start": round(w.start, 2),
                                  "end": round(w.end, 2), "probability": round(w.probability, 3)})
        except Exception as e:
            failed.append((src, f"transcription failed: {e}"))
            index.append(f"{src.name} | {mmss(dur)} | (failed: {e})")
            log(f"[{i}/{len(files)}] FAILED {src.name}: {e}")
            continue

        if not any(w["word"].strip() for w in words):
            silent.append((src, "no speech detected"))
            index.append(f"{src.name} | {mmss(dur)} | (silent: no speech detected)")
            log(f"[{i}/{len(files)}] silent (no speech) {src.name} ({time.time() - t0:.0f}s)")
            continue

        sents = sentences(words)
        txt_path.write_text("".join(f"[{mmss(s)}] {t}\n" for s, t in sents), encoding="utf-8")
        json_path.write_text(json.dumps({"source": str(src), "duration": round(dur, 2), "words": words},
                                        ensure_ascii=False, indent=1), encoding="utf-8")
        index.append(f"{src.name} | {mmss(dur)} | {sents[0][1]}")
        log(f"[{i}/{len(files)}] ok {src.name} dur={mmss(dur)} words={len(words)} ({time.time() - t0:.0f}s)")

    (OUT / "index.txt").write_text(
        "file | duration (mm:ss) | first sentence\n" + "\n".join(index) + "\n", encoding="utf-8")
    log("\nSILENT:")
    for s, why in silent:
        log(f"  {s.name} ({why})")
    log("FAILED:")
    for s, why in failed:
        log(f"  {s.name} ({why})")
    log("DONE")


if __name__ == "__main__":
    main()
