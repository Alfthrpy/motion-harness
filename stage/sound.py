"""Sound effects, room tone, and the final mix. Effects are synthesised from code; music is played by music.py."""
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from .music import build_music
from .voice import SR, resample

SOUNDS: dict[str, tuple] = {}


def sound(name, purpose):
    def register(f):
        SOUNDS[name] = (f, purpose)
        return f
    return register


def _t(d):
    return np.arange(int(d * SR)) / SR


def _noise(n, r, low=0.0, height=20000.0):
    """Noise filtered through the spectrum."""
    F = np.fft.rfft(r.normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    F *= 1 / (1 + (f / height) ** 4) * (1 - 1 / (1 + (f / max(low, 1e-3)) ** 4) if low else 1)
    x = np.fft.irfft(F, n)
    return x / (np.abs(x).max() + 1e-9)


def _decay(t, fast, attack=0.002):
    return np.exp(-t * fast) * np.clip(t / attack, 0, 1)


def _modes(t, r, items):
    """A solid object being struck: several tones that decay independently."""
    return sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * d) for f, a, d in items) * np.clip(t / 0.0008, 0, 1)


@sound("langkah", "satu langkah kaki; otomatis dari gerak jalan")
def steps(r):
    t, k = _t(0.18), r.uniform(0.88, 1.14)
    return _modes(t, r, [(95 * k, 1, 38), (190 * k, 0.4, 60)]) + _noise(len(t), r, 400, 2600) * _decay(t, 75) * 0.35


@sound("taruh", "benda diletakkan di meja; otomatis")
def put(r):
    t = _t(0.25)
    return _modes(t, r, [(310, 0.8, 45), (720, 0.5, 60), (1450, 0.25, 90)]) + _noise(len(t), r, 800, 5000) * _decay(t, 120) * 0.5


@sound("ambil", "gesekan kecil saat benda diambil; otomatis")
def pick(r):
    t = _t(0.16)
    return _noise(len(t), r, 1500, 6000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.4


@sound("duduk", "badan jatuh ke kursi; otomatis")
def sit(r):
    t = _t(0.3)
    return _modes(t, r, [(80, 1, 25), (140, 0.4, 30)]) * 0.8 + _noise(len(t), r, 300, 1800) * _decay(t, 22, 0.02) * 0.3


@sound("gelas", "denting gelas")
def glass(r):
    t = _t(0.9)
    return _modes(t, r, [(2210, 1, 7), (3480, 0.6, 10), (5320, 0.35, 15), (7100, 0.15, 22)]) * 0.5


@sound("sendok", "sendok mengaduk gelas")
def spoon(r):
    x = np.zeros(int(1.5 * SR))
    for i in range(7):
        a = int((0.05 + i * 0.19 + r.uniform(-0.02, 0.02)) * SR)
        y = _modes(_t(0.3), r, [(2600 * r.uniform(0.95, 1.05), 1, 22), (4100, 0.5, 30)]) * r.uniform(0.2, 0.45)
        x[a:a + len(y)] += y[:len(x) - a]
    return x


@sound("pintu", "pintu dibuka lalu tertutup")
def door(r):
    t = _t(0.9)
    creak = np.sin(2 * np.pi * np.cumsum(330 + 140 * np.sin(t * 5) + 60 * r.normal(0, 1, len(t)).cumsum() / 90) / SR)
    x = np.sign(creak) * 0.05 * np.sin(np.pi * np.clip(t / 0.6, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 27 * t))
    a = int(0.64 * SR)
    y = _modes(_t(0.25), r, [(85, 1, 22), (170, 0.6, 30), (420, 0.3, 55)])
    x[a:a + len(y)] += y[:len(x) - a]
    return x


@sound("ketuk", "tiga ketukan di pintu")
def tap(r):
    x = np.zeros(int(0.85 * SR))
    for i in range(3):
        y = _modes(_t(0.2), r, [(180, 1, 32), (410, 0.6, 45), (900, 0.25, 80)])
        a = int((i * 0.19 + r.uniform(0, 0.012)) * SR)
        x[a:a + len(y)] += y
    return x


@sound("telepon", "dering ponsel dua kali")
def phone(r):
    t = _t(1.7)
    p = ((t % 0.85) < 0.5) * 1.0
    return np.convolve((np.sin(2 * np.pi * 1318 * t) * ((t % 0.1) < 0.05) + np.sin(2 * np.pi * 1568 * t) * ((t % 0.1) >= 0.05)) * p * 0.35, np.ones(40) / 40, "same")


@sound("notif", "bunyi pesan masuk")
def notification(r):
    t = _t(0.6)
    return (np.sin(2 * np.pi * 1047 * t) * _decay(t, 11) + np.where(t > 0.1, np.sin(2 * np.pi * 1568 * t) * np.exp(-np.maximum(t - 0.1, 0) * 9), 0)) * 0.4


@sound("desing", "gerak cepat, cocok untuk kamera atau tangan")
def whoosh(r):
    t = _t(0.38)
    return _noise(len(t), r, 500, 3800) * np.sin(np.pi * (t / t[-1]) ** 0.7) ** 3 * 0.7


@sound("jatuh", "benda berat jatuh")
def fall(r):
    t = _t(0.7)
    return _modes(t, r, [(62, 1.2, 12), (118, 0.7, 18), (260, 0.4, 30)]) + _noise(len(t), r, 200, 3000) * _decay(t, 24) * 0.5


@sound("kertas", "kertas dibuka atau diremas")
def paper(r):
    t = _t(0.55)
    pop = (r.random(len(t)) < 0.006) * r.normal(0, 1, len(t))
    return np.convolve(pop, np.exp(-np.arange(200) / 30), "same") * np.sin(np.pi * t / t[-1]) * 0.5 + _noise(len(t), r, 2500, 9000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.16


@sound("jeng", "hentakan dramatis, pakai hemat")
def sting(r):
    t = _t(1.8)
    return sum(np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t)) * a for f, a in ((98, 1), (116.5, 0.8), (147, 0.6), (196, 0.35))) * _decay(t, 2.4, 0.005) * 0.4


@sound("plop", "muncul lucu")
def plop(r):
    t = _t(0.16)
    return np.sin(2 * np.pi * np.cumsum(260 + 900 * (t / t[-1]) ** 2) / SR) * np.sin(np.pi * t / t[-1]) ** 0.7 * 0.6


@sound("guntur", "guntur dari jauh")
def thunder(r):
    t = _t(3.2)
    return _noise(len(t), r, 25, 160) * (_decay(t, 1.1, 0.12) + 0.5 * np.exp(-((t - 0.9) / 0.35) ** 2))


@sound("klakson", "klakson motor")
def horn(r):
    t = _t(0.55)
    p = ((t < 0.16) | (t > 0.24)) * 1.0
    return np.convolve(np.sign(np.sin(2 * np.pi * 415 * t) + np.sin(2 * np.pi * 523 * t)) * p * 0.22, np.ones(18) / 18, "same")


@sound("sirene", "tanda bahaya kapal atau gedung")
def siren(r):
    t = _t(2.4)
    return np.sin(2 * np.pi * np.cumsum(520 + 170 * np.sign(np.sin(2 * np.pi * 1.25 * t))) / SR) * 0.3


# ------------------------------------------------------------- room tone
def ambience(name: str, mood: str, d: float, r) -> np.ndarray:
    """A thin bed of sound that suits the place; total silence sounds fake."""
    n = int(d * SR)
    t = np.arange(n) / SR
    x = _noise(n, r, 40, 420) * 0.30

    def scatter(interval, make, strength):
        q = r.exponential(interval)
        while q < d - 0.3:
            y = make() * strength * r.uniform(0.4, 1)
            a = int(q * SR)
            x[a:a + len(y)] += y[:n - a]
            q += r.exponential(interval)

    def bird():
        q = _t(r.uniform(0.08, 0.2))
        f = r.uniform(2600, 4200)
        return np.tile(np.sin(2 * np.pi * np.cumsum(f + 700 * np.sin(q * r.uniform(30, 70))) / SR) * np.sin(np.pi * q / q[-1]) ** 2, r.integers(1, 4))
    place = name.split("@")[0]
    if mood == "night" and place != "kapal":
        x += np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0.2) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.31 * t)) * 0.05  # crickets
    if place in ("warkop", "pasar"):
        murmur = sum(_noise(n, r, 180, 900) * np.clip(np.interp(t, np.arange(0, d + 1, 0.17), r.normal(0.1, 0.5, len(np.arange(0, d + 1, 0.17)))), 0, 1) for _ in range(3))
        x += murmur * (0.45 if place == "pasar" else 0.2)
        scatter(6 if place == "warkop" else 9, lambda: glass(r), 0.07)
    if place in ("taman", "pasar") and mood != "night":
        scatter(1.8, bird, 0.09)
    if place == "taman":
        x += _noise(n, r, 300, 2200) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t + 1)) * 0.14
    if place in ("kantor", "kapal"):
        f = 100 if place == "kantor" else 58
        x += (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t)) * (0.05 if place == "kantor" else 0.16)
    if place == "kapal":
        scatter(3.2, lambda: np.sin(2 * np.pi * r.choice([880, 1175, 1480]) * _t(0.09)) * np.hanning(len(_t(0.09))), 0.05)
    return x


# ------------------------------------------------------------- mix
def _moving_average(x, width: int) -> np.ndarray:
    """Centred moving average; its running time does not depend on the window width."""
    c = np.concatenate([[0.0], np.cumsum(x, dtype=float)])
    i = np.arange(len(x))
    a, b = np.maximum(0, i - width // 2), np.minimum(len(x), i + width // 2 + 1)
    return (c[b] - c[a]) / (b - a)


def _envelope(x, rise: float, fall: float) -> np.ndarray:
    """Envelope 0..1 that leads the dialogue and releases slowly; short gaps between sentences do not make the music pump."""
    k = 441
    y = x[:len(x) // k * k].reshape(-1, k).max(1).astype(float)
    for width, f in ((int(0.9 * SR / k), np.max), (int(0.9 * SR / k), np.min)):  # gaps under 0.9 seconds are closed
        y = f(np.lib.stride_tricks.sliding_window_view(np.pad(y, (width // 2, width - 1 - width // 2), mode="edge"), width), 1)
    a, b, v, h = 1 / (rise * SR / k), 1 / (fall * SR / k), 0.0, np.zeros(len(y))
    lead = int(rise * SR / k)
    y = np.concatenate([y[lead:], np.repeat(y[-1:], lead)])
    for i, t in enumerate(y):
        v = min(1.0, v + a) if t else max(0.0, v - b)
        h[i] = v
    h = h * h * (3 - 2 * h)
    return np.interp(np.arange(len(x)), np.arange(len(h)) * k, h)


def _mix_music(m: np.ndarray, dialogue: np.ndarray, strength: float = 1.0) -> tuple[np.ndarray, float | None]:
    """Music sits 10 dB under the dialogue when idle and 19 dB under it while someone speaks; the human voice range gets extra room."""
    speaking = np.abs(dialogue) > 0.01
    speech = _moving_average(speaking, SR // 5) > 0.02
    level = np.sqrt(np.mean(dialogue[speech] ** 2)) if speech.sum() > SR // 4 else 0.08
    n = len(m)
    F, f = np.fft.rfft(m, axis=0), np.fft.rfftfreq(n, 1 / SR)
    curve = np.exp(-(np.log2(np.maximum(f, 1) / 1300) / 1.35) ** 2)  # roughly 400-4000 Hz
    vowels = np.fft.irfft(F * curve[:, None], n, axis=0)
    rest = m - vowels
    e = _envelope(speech, 0.35, 0.9)[:, None]
    m = (rest * 10 ** (-7.5 * e / 20) + vowels * 10 ** (-(1 + 11 * e) / 20)) * level * 10 ** (-10 / 20) / 0.1 * strength
    if speech.sum() <= SR // 4:
        return m, None
    s = m[speech]
    return m, round(float(20 * math.log10((np.sqrt(np.mean(s ** 2)) + 1e-9) / level)), 1)


def mix(R: dict, voices: dict, events: list[dict], output: Path) -> dict:
    """Combine dialogue, effects, room, and music. Music drops during dialogue; final -14 LUFS."""
    n = int(R["total_duration"] * SR) + 1
    r = np.random.default_rng(int.from_bytes(R["id"].encode()[:8].ljust(8, b"0"), "big"))
    dialogue, effect, ambience_track = np.zeros(n), np.zeros(n), np.zeros(n)
    for k in R["clips"]:
        x, sr, *_ = voices[tuple(k["keys"])]
        y = resample(x, sr)
        a = int(k["t"] * SR)
        dialogue[a:a + len(y)] += y[:n - a]
    strength = {"langkah": 0.16, "duduk": 0.2, "taruh": 0.2, "ambil": 0.14}
    for e in [*events, *R["sounds"]]:
        if e["name"] not in SOUNDS:
            continue
        y = SOUNDS[e["name"]][0](r)
        y = y / (np.abs(y).max() + 1e-9) * strength.get(e["name"], 0.34) * e.get("strength", 1.0)
        a = int(e["t"] * SR)
        if 0 <= a < n:
            effect[a:a + len(y)] += y[:n - a]
    for q in R["rooms"]:
        a, b = int(q["start"] * SR), min(n, int(q["until"] * SR))
        y = ambience(q["set"], q["mood"], (b - a) / SR + 0.01, r)[:b - a]
        u = np.minimum(1, np.minimum(np.arange(len(y)), np.arange(len(y))[::-1]) / (0.12 * SR))
        ambience_track[a:a + len(y)] += y * u * 0.02
    m, songs = build_music(R)
    gap_db = None
    if songs:
        m, gap_db = _mix_music(m[:n], dialogue)
    x = (dialogue + effect + ambience_track)[:, None] + m
    x = x / max(1.0, np.abs(x).max() / 0.98)
    raw = output.with_suffix(".mentah.wav")
    sf.write(raw, x.astype(np.float32), SR, subtype="FLOAT")
    result = normalise(raw, output)
    raw.unlink()
    return {**result, "music": [{"song": p["song"], "from": round(p["from"], 2), "until": round(p["until"], 2)} for p in songs], "music_under_dialogue_db": gap_db, "effects": len(events) + len(R["sounds"])}


def measure(path: Path) -> dict:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(path), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    e = p.stderr[p.stderr.rfind("Summary"):]
    pick = lambda a: float(e.split(a)[1].split()[0])
    return {"lufs": pick("I:"), "peak_db": pick("Peak:")}


def normalise(source: Path, output: Path, target=-14.0, peak=-1.2) -> dict:
    """Even out the dynamics lightly, then raise to the target. The limiter oversamples so true peaks are held too."""
    rise = target - measure(source)["lufs"]
    for _ in range(8):
        chain = f"volume={rise:.2f}dB,acompressor=threshold=-18dB:ratio=2.5:attack=6:release=120:makeup=1,aresample=176400,alimiter=limit={10 ** ((peak - 0.2) / 20):.4f}:attack=3:release=60:level=false,aresample={SR}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(source), "-af", chain, "-c:a", "pcm_s16le", str(output)], check=True)
        h = measure(output)
        if abs(h["lufs"] - target) <= 0.3:
            break
        rise += (target - h["lufs"]) * 1.1
    return h
