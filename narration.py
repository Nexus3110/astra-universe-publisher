"""Neural narration for the existing educational Reel pipeline (no paid API)."""
from __future__ import annotations

import hashlib
import math
import os
import subprocess
import urllib.request
import wave
from pathlib import Path

from editorial import STORY_KEYS

VOICE = "en_US-john-medium"
VOICE_SOURCE = "https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/john/medium"
BASE_URL = "https://huggingface.co/rhasspy/piper-voices/resolve/c6f97394e50f7b497d4c739188a49a0f1b532767/en/en_US/john/medium/"
# Verify known model/config bytes before loading. Model card documents a public-domain LibriVox dataset.
CHECKSUMS = {
    VOICE + ".onnx": "789c6c875726e627ddee93d51d8727859abe9c091c3d141591f4b83c2072e988",
    VOICE + ".onnx.json": "af60f177b6b550f3d7a302720c0fb89e7f94a82b5dca464775ef63b1c69ba09a",
}


def voice_model(work: Path) -> Path:
    directory = Path(os.environ.get("ASTRA_VOICE_DIR", str(work / "voice-model")))
    directory.mkdir(parents=True, exist_ok=True)
    for filename, digest in CHECKSUMS.items():
        path = directory / filename
        if not path.exists():
            temp = path.with_suffix(path.suffix + ".part")
            req = urllib.request.Request(BASE_URL + filename, headers={"User-Agent": "AstraUniverseEditorial/1.0"})
            with urllib.request.urlopen(req, timeout=60) as response, temp.open("wb") as out:
                remaining = 80_000_000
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
    return directory / (VOICE + ".onnx")


def speech_text(item: dict, key: str) -> str:
    text = item["story"][key]
    # Keep the precise chemical name on screen; say the explanation naturally.
    if item.get("diagram") == "onion" and key == "how":
        text = text.replace("syn-propanethial-S-oxide", "a volatile chemical")
        text = text.replace("a volatile chemical, a volatile irritant", "a volatile irritant")
    return text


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
    from piper_tts import PiperVoice, SynthesisConfig

    voice = PiperVoice.load(str(voice_model(work)))
    config = SynthesisConfig(length_scale=.98, sentence_silence=.15)
    originals, lengths = [], []
    for i, key in enumerate(STORY_KEYS):
        raw = work / f"speech-{i}.wav"
        with wave.open(str(raw), "wb") as wav:
            voice.synthesize_wav(speech_text(item, key), wav, syn_config=config)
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
