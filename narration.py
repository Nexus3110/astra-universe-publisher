"""Neural narration for the existing educational Reel pipeline (no paid API)."""
from __future__ import annotations

import hashlib
import math
import os
import subprocess
import urllib.request
import wave
from pathlib import Path

from editorial import STORY_KEYS, valid_hi_narration

VOICE = "hf_alpha"
LANGUAGE = "hi"
VOICE_SOURCE = "https://huggingface.co/hexgrad/Kokoro-82M"
BASE_URL = "https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/"
# Verify the exact released quantized model and voice vectors before loading.
CHECKSUMS = {
    "kokoro-v1.0.int8.onnx": "6e742170d309016e5891a994e1ce1559c702a2ccd0075e67ef7157974f6406cb",
    "voices-v1.0.bin": "bca610b8308e8d99f32e6fe4197e7ec01679264efed0cac9140fe9c29f1fbf7d",
}


def voice_model(work: Path) -> Path:
    directory = Path(os.environ.get("ASTRA_KOKORO_DIR", str(work / "voice-model")))
    directory.mkdir(parents=True, exist_ok=True)
    for filename, digest in CHECKSUMS.items():
        path = directory / filename
        if not path.exists():
            temp = path.with_suffix(path.suffix + ".part")
            req = urllib.request.Request(BASE_URL + filename, headers={"User-Agent": "AstraUniverseEditorial/1.0"})
            with urllib.request.urlopen(req, timeout=60) as response, temp.open("wb") as out:
                remaining = 150_000_000
                while chunk := response.read(1024 * 1024):
                    remaining -= len(chunk)
                    if remaining < 0:
                        raise ValueError("Voice model exceeds download limit")
                    out.write(chunk)
            if hashlib.sha256(temp.read_bytes()).hexdigest() != digest:
                raise ValueError("Voice model checksum mismatch")
            temp.replace(path)
        if hashlib.sha256(path.read_bytes()).hexdigest() != digest:
            raise ValueError("Voice model checksum mismatch")
    return directory


def speech_text(item: dict, key: str) -> str:
    script = item.get("narration_hi")
    if not valid_hi_narration(script):
        raise ValueError("A complete Devanagari Hindi narration is required; no English fallback")
    return script[key]


def scene_timing(lengths: list[float], preferred: list[int]) -> tuple[list[int], float]:
    if len(lengths) != 7 or len(preferred) != 7 or any(x <= 0 for x in lengths):
        raise ValueError("Seven nonempty speech chapters required")
    # Adjust visual scene length to the spoken explanation, allowing a small
    # pause at both edges. Fit at most 60 seconds without cutting any words.
    for step in range(46):
        tempo = 1.0 + step / 100
        durations = [max(5, p, math.ceil(n / tempo + .75)) for n, p in zip(lengths, preferred)]
        if sum(durations) <= 60:
            return durations, tempo
    # For unusually long chapters, trade a little extra reading time for a
    # complete narration. Fail before reserving the slot if it still will not fit.
    for step in range(46):
        tempo = 1.0 + step / 100
        durations = [max(5, math.ceil(n / tempo + .75)) for n in lengths]
        if sum(durations) <= 60:
            return durations, tempo
    raise ValueError("Narration is too long for a one-minute Reel; shorten editorial copy")


def make_voice_track(item: dict, work: Path, preferred: list[int]) -> tuple[Path, list[int]]:
    from kokoro_onnx import Kokoro
    import numpy as np

    scripts = [speech_text(item, key) for key in STORY_KEYS]
    model = voice_model(work)
    voice = Kokoro(str(model / "kokoro-v1.0.int8.onnx"), str(model / "voices-v1.0.bin"))
    originals, lengths = [], []
    for i, script in enumerate(scripts):
        raw = work / f"speech-{i}.wav"
        audio, rate = voice.create(script, voice=VOICE, speed=1.02, lang=LANGUAGE)
        if audio.size == 0 or not np.isfinite(audio).all() or np.max(np.abs(audio)) < .001:
            raise ValueError("Hindi narration synthesis returned empty or invalid audio")
        with wave.open(str(raw), "wb") as wav:
            wav.setnchannels(1); wav.setsampwidth(2); wav.setframerate(rate)
            wav.writeframes((np.clip(audio, -1, 1) * 32767).astype("<i2").tobytes())
        with wave.open(str(raw), "rb") as wav:
            lengths.append(wav.getnframes() / wav.getframerate())
        originals.append(raw)
    durations, tempo = scene_timing(lengths, preferred)
    out = work / "narration.wav"
    with wave.open(str(out), "wb") as joined:
        joined.setnchannels(1)
        joined.setsampwidth(2)
        joined.setframerate(48000)
        for i, (raw, seconds) in enumerate(zip(originals, durations)):
            segment = work / f"spoken-{i}.wav"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(raw),
                            "-af", f"atempo={tempo:.2f},aresample=48000,adelay=250:all=1,asetpts=N/SR/TB,apad=whole_len={seconds*48000},atrim=end_sample={seconds*48000}",
                            "-ac", "1", "-ar", "48000", "-c:a", "pcm_s16le", str(segment)], check=True)
            with wave.open(str(segment), "rb") as part:
                frames = part.readframes(part.getnframes())
                expected = seconds * 48000 * 2
                if len(frames) != expected:
                    raise ValueError("Narration segment duration mismatch")
                joined.writeframes(frames)
    return out, durations
