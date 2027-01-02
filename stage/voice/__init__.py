"""Voice: providers can be swapped, the output is always the same (SPEC-007).

Input for one line: {teks, suara, emosi, tempo, ejaan, tekan}. Output: (audio, sr, words, warnings),
with words = [{"teks", "mulai", "selesai"}] in seconds and the text exactly as in the script.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from ..environment import ROOT
from ..suggest import choices
from .timing import split

CACHE = ROOT / "out/cache-suara"
SR = 44100
PROVIDERS = ["dalang", "elevenlabs", "kenari"]


class VoiceError(RuntimeError):
    """The message is safe to show: it never contains the key or the raw request."""


def provider(name: str = "dalang"):
    if name == "dalang":
        from .dalang_ import Dalang
        return Dalang()
    if name == "elevenlabs":
        from .elevenlabs import ElevenLabs
        return ElevenLabs()
    if name == "kenari":
        from .kenari import Kenari
        return Kenari()
    raise VoiceError(f'penyedia suara "{name}" tidak ada. {choices(name, PROVIDERS)}')


def fingerprint(p, b: dict) -> str:
    content = [p.name, p.version(), b["text"], b["voice"], b.get("emotion", "neutral"), b.get("tempo", "normal"), b.get("spelling") or {}, b.get("stress") or []]
    return hashlib.sha256(json.dumps(content, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]


def _cached(s: str):
    w, j = CACHE / f"{s}.wav", CACHE / f"{s}.json"
    if not (w.is_file() and j.is_file()):
        return None
    x, sr = sf.read(w, dtype="float32")
    d = json.loads(j.read_text("utf8"))
    return x, sr, d["words"], d["warnings"]


def cost_plan(p, lines: list[dict]) -> dict:
    """How many characters will really be sent; cached lines do not count."""
    new = {fingerprint(p, b): len(b["text"]) for b in lines if not _cached(fingerprint(p, b))}
    return {"provider": p.name, "paid": p.paid, "lines": len(lines), "new_lines": len(new), "new_characters": sum(new.values())}


def create(name: str, lines: list[dict], char_limit: int = 2000, report=print) -> list[tuple]:
    """Create every line. Finished ones are stored at once, so a failure midway does not throw results away."""
    p = provider(name)
    cost = cost_plan(p, lines)
    if p.paid:
        report(f"{p.name}: {cost['new_characters']} karakter baru akan dikirim (batas {char_limit})")
        if cost["new_characters"] > char_limit:
            raise VoiceError(f"{cost['new_characters']} karakter melebihi batas {char_limit} per video. Minta izin pemilik, lalu naikkan voice.character_limit di arahan")
    CACHE.mkdir(parents=True, exist_ok=True)
    missing, seen = [], set()
    for b in lines:
        s = fingerprint(p, b)
        if s not in seen and not _cached(s):
            missing.append((s, b))
            seen.add(s)
    for (s, b), (x, sr, words, warnings) in zip(missing, p.create([b for _, b in missing])):
        if [k["text"] for k in words] != split(b["text"])["shown"]:
            raise VoiceError(f"{p.name}: kata yang kembali tidak sama dengan naskah")
        sf.write(CACHE / f"{s}.wav", x, sr, subtype="PCM_16")
        (CACHE / f"{s}.json").write_text(json.dumps({"words": words, "warnings": warnings}, ensure_ascii=False), "utf8")
    return [_cached(fingerprint(p, b)) for b in lines]


def resample(x: np.ndarray, from_sr: int, to_sr: int = SR) -> np.ndarray:
    if from_sr == to_sr or not len(x):
        return x.astype(np.float32)
    n = round(len(x) * to_sr / from_sr)
    F = np.fft.rfft(x)
    G = np.zeros(n // 2 + 1, complex)
    m = min(len(F), len(G))
    G[:m] = F[:m]
    return (np.fft.irfft(G, n) * (n / len(x))).astype(np.float32)
