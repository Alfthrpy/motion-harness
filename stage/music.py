"""Plays songs.py with samples of real instruments and places it in the story: starts on the first beat, stops on a word, ends with a closing chord."""
import functools
import json
import subprocess
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

from .songs import SONGS, MOODS
from .environment import ROOT
from .voice import SR

SAMPLES_DIR = ROOT / "assets/music"
OWN_DIR = ROOT / "music"
COMMANDS = ("in", "stop", "up", "down")
PITCHES = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
CHORDS = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6)}
# strength, left-right position, tail after the note is released (seconds), centre pitch for chords
TOOLS = {"guitar": (1, -0.35, 0.5, 67), "cello_pluck": (1, 0.3, 0.6, 50), "bass": (1.1, 0.1, 0.35, 40), "tuba": (0.9, 0.25, 0.12, 43), "bassoon": (0.85, 0.2, 0.1, 55), "bassoon_long": (0.8, 0.2, 0.15, 55),
        "clarinet": (0.8, -0.1, 0.1, 64), "clarinet_long": (0.7, -0.1, 0.18, 64), "flute": (0.75, 0.12, 0.1, 76), "flute_long": (0.65, 0.12, 0.2, 76), "violin": (0.65, -0.3, 0.35, 70),
        "viola": (0.7, 0.1, 0.4, 62), "cello": (0.75, 0.3, 0.35, 48), "tremolo": (0.8, -0.2, 0.3, 62), "harp": (0.9, -0.25, 1.6, 62), "glockenspiel": (0.7, 0.4, 1.4, 86), "marimba": (0.95, -0.15, 0.9, 67),
        "vibraphone": (0.85, 0.15, 0.9, 67), "piano": (0.9, 0, 0.5, 60), "strings": (0.85, -0.3, 0.7, 64)}


@functools.cache
def _index() -> dict:
    return json.loads((SAMPLES_DIR / "index.json").read_text("utf8"))


@functools.cache
def _recording(instrument: str) -> np.ndarray:
    """All samples of one instrument; loudness is evened out between notes because the original player did not strike equally hard."""
    x = sf.read(SAMPLES_DIR / f"{instrument}.ogg", dtype="float32")[0].astype(np.float64)
    L = [(a, n) for m, _, a, n in _index()[instrument] if m >= 0]
    k = [np.sqrt(np.mean(x[a:a + min(n, SR // 2)] ** 2)) for a, n in L]
    for (a, n), v in zip(L, k):
        x[a:a + n] *= (np.median(k) / v) ** 0.75
    return x


@functools.lru_cache(600)
def _note(instrument: str, pitch: int, turn: int) -> np.ndarray:
    """The nearest sample, shifted to the requested pitch."""
    L = _index()[instrument]
    if pitch < 0:
        m, c, a, n = L[turn % len(L)]
        return _recording(instrument)[a:a + n]
    nearest = min(abs(m + c - pitch) for m, c, *_ in L)
    L = [x for x in L if abs(x[0] + x[1] - pitch) <= nearest + 0.9]
    m, c, a, n = L[turn % len(L)]
    x = _recording(instrument)[a:a + n]
    rate = 2 ** ((pitch - m - c) / 12)
    p = np.arange(1, int((n - 3) / rate)) * rate  # four-point Hermite interpolation
    i = p.astype(int)
    f = p - i
    w, x0, x1, y = x[i - 1], x[i], x[i + 1], x[i + 2]
    c1, c2, c3 = 0.5 * (x1 - w), w - 2.5 * x0 + 2 * x1 - 0.5 * y, 0.5 * (y - w) + 1.5 * (x0 - x1)
    return ((c3 * f + c2) * f + c1) * f + x0


def pitch(n: str) -> int:
    return PITCHES[n[:-1].upper()] + 12 * (int(n[-1]) + 1)


def chord(n: str) -> tuple[int, tuple]:
    k = n[:2] if n[1:2] == "#" else n[:1]
    return PITCHES[k], CHORDS[n[len(k):]]


def melody(text: str) -> list[list[tuple]]:
    """Per bar: (starting beat, pitch or None, duration)."""
    H = []
    for b in text.split("|"):
        t, L = 0.0, []
        for x in b.split():
            n, d = x.split(":")
            L.append((t, None if n == "r" else pitch(n), float(d)))
            t += float(d)
        H.append(L)
    return H


def _arrangement(n: int) -> list[tuple[str, int]]:
    """Which section and bar, for n bars including two closing bars."""
    body = max(0, n - 2)
    intro = 2 if body >= 10 else 0
    L = [("i", k) for k in range(intro)]
    order = ("A", "B", "A", "B")
    while len(L) < body:
        q = (len(L) - intro) // 8
        L.append((order[q % 4], (len(L) - intro) % 8))
    return L + [("ending", 0), ("ending", 1)][-min(n, 2):]


def play(name: str, duration: float, ending: bool, seed: int) -> tuple[np.ndarray, dict]:
    """Stereo over duration seconds (plus the tail). The tempo shifts slightly so the end falls exactly on a beat."""
    G = SONGS[name]
    beats, randoms = G.get("beat", 4), {}
    beat = 60 / G["tempo"]
    if ending:  # the first beat of the last bar falls before the video ends, then rings out
        ringing = min(1.9, duration * 0.3)
        candidates = range(1, max(3, int(duration / (beat * beats)) + 3))
        stretch = lambda n: (duration - ringing) / ((n - 1) * beats * beat) if n > 1 else 1.0
        measure = min(candidates, key=lambda n: abs(np.log(stretch(n))) + (0.03 if n % 2 else 0) + (0.02 if (n - 2) % 4 else 0) + (9 if n == 1 and duration > 3 else 0))
        beat *= min(1.22, max(0.82, stretch(measure)))
        sections = _arrangement(measure)
    else:
        n = max(1, round(duration / beat))
        beat = duration / n if 0.8 < duration / n / beat < 1.25 else beat
        measure = -(-n // beats)
        sections = _arrangement(measure + 2)[:-2]
    N = int((duration + 3) * SR)
    dry, wet = np.zeros((N, 2)), np.zeros((N, 2))
    swing, turn = G.get("swing", 0), {}
    sections_ = {k: (a.split(), melody(m)) for k, (a, m) in G["sections"].items()}
    limit = duration if not ending else N / SR

    def play_note(instrument, q0, q, d, n, strength, jitter=0.008, role="backing"):
        """q is the beat within the bar; d is the duration in beats."""
        r = randoms.setdefault((instrument, role), np.random.default_rng([seed, zlib.crc32(f"{instrument}{role}".encode())]))
        q += swing if abs(q % 1 - 0.5) < 1e-6 else 0
        t = max(0.0, (q0 + q) * beat + r.normal(0, jitter / 2))
        if t >= limit - 0.03:
            return
        g, pan, tail, _ = TOOLS.get(instrument, (1, 0.05, 2, 0))
        k = turn[instrument, role] = turn.get((instrument, role), int(r.integers(4))) + 1
        x = _note(instrument, n, k)
        if n >= 0:
            e = int(tail * SR)
            release = d * beat
            if ending and t + release > duration - 0.55 * ringing:  # the closing note is released before the video ends
                release, e = max(0.15, duration - 0.55 * ringing - t), int(max(tail, 0.5 * ringing) * SR)
            p = min(len(x), int(release * SR) + e)
            x = x[:p].copy()
            e = min(e, p)
            x[-e:] *= np.cos(np.linspace(0, np.pi / 2, e)) ** 2
        a = int(t * SR)
        x = x[:N - a] * g * strength * r.uniform(0.88, 1.08)
        y = x[:, None] * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.41
        dry[a:a + len(y)] += y
        wet[a:a + len(y)] += y * (0.35 if instrument in ("bass", "tuba", "bedug", "cajon_low", "timpani") else 1)

    for b, (part, k) in enumerate(sections):
        A, M = sections_["A" if part == "i" else part]
        root, intervals = chord(A[k])
        q0, closing = b * beats, part == "ending" and k == 1
        for instrument, kind, pattern, strength, where in G["backing"]:
            if where and part != "ending" and part not in where:
                continue
            if part == "ending" and where == "B":
                continue
            step = beats / len(pattern)
            if closing:  # everything stops together on one hit
                pattern = ("1" if kind == "bass" else "x") + "-" * (len(pattern) - 1)
            for i, h in enumerate(pattern):
                if h in ".-":
                    continue
                d = step * (1 + len(pattern[i + 1:]) - len(pattern[i + 1:].lstrip("-")))
                accent = strength * (1.0 if i == 0 else 0.88 if i * step % 1 == 0 else 0.76) * (1.1 if closing else 1)
                if kind == "hit":
                    play_note(instrument, q0, i * step, d, -1, accent * (0.55 if h == "o" else 1), 0.006)
                elif kind == "bass":
                    n = 28 + (root - 4) % 12 + {"1": 0, "3": intervals[1], "5": intervals[2], "8": 12}[h] + (12 if TOOLS[instrument][3] > 45 else 0)
                    play_note(instrument, q0, i * step, d, n, accent)
                else:
                    center = TOOLS[instrument][3]
                    S = sorted(center - 5 + (root + s - center + 5) % 12 for s in intervals)
                    for j, n in enumerate(S if h == "x" else [S[int(h) % len(S)] + 12 * (int(h) // len(S))]):
                        play_note(instrument, q0, i * step + (j * 0.012 / beat if h == "x" and instrument in ("strings", "harp", "piano") else 0), d, n, accent * (0.62 if h == "x" else 1))
        if part != "i":
            instrument = G.get("instrument_b", G["instrument"]) if part == "B" else G["instrument"]
            for q, n, d in M[k]:
                if n is not None:
                    play_note(instrument, q0, q, d * (0.95 if d > 0.5 else 0.8), n, 0.95 if q % 2 == 0 else 0.85, 0.012, "melodi")
                    if G.get("layer"):
                        play_note(G["layer"], q0, q, d, n + 12, 0.16, role="melodi")
    x = dry + _reverb(wet) * 0.24
    if ending:
        a, e = int((duration - 0.3 * ringing) * SR), int(0.3 * ringing * SR)
        x[a:a + e] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
        x[a + e:] = 0
    else:
        a, e = int(duration * SR), int(0.22 * SR)
        x[a:a + e] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
        x[a + e:] = 0
    return x, {"tempo": round(60 / beat, 1), "bars": len(sections), "beats": beat}


@functools.cache
def _room_impulse() -> np.ndarray:
    """Small room reverb: early reflections, then a tail whose high tones fade sooner."""
    r, n = np.random.default_rng(7), int(1.1 * SR)
    t = np.arange(n) / SR
    y = np.zeros((n, 2))
    for c in (0, 1):
        b = r.normal(0, 1, n)
        F = np.fft.rfft(b)
        f = np.fft.rfftfreq(n, 1 / SR)
        b = np.fft.irfft(F / (1 + (f / 5200) ** 2), n) * np.exp(-t * 7.5) + np.fft.irfft(F / (1 + (f / 1600) ** 2), n) * np.exp(-t * 4.5)
        y[:, c] = b * np.clip((t - 0.012) / 0.02, 0, 1) * 0.02
        for k in range(7):
            y[int(r.uniform(0.008, 0.05) * SR), c] += 0.35 * (-1) ** k * 0.8 ** k
    return y


def _reverb(x: np.ndarray) -> np.ndarray:
    h = _room_impulse()
    n = 2 ** int(np.ceil(np.log2(len(x) + len(h))))
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(h[:, c], n), n)[:len(x)] for c in (0, 1)], 1)


# ------------------------------------------------------------- the owner's own music
def owned() -> list[str]:
    return sorted(f"sendiri/{f.stem}" for f in OWN_DIR.glob("*") if f.suffix.lower() in (".mp3", ".wav", ".ogg", ".flac", ".m4a")) if OWN_DIR.is_dir() else []


def _play_owned(name: str, duration: float, ending: bool) -> tuple[np.ndarray, dict]:
    f = next((f for f in OWN_DIR.glob("*") if f.stem == name.split("/", 1)[1]), None)
    if not f:
        raise ValueError(f'musik "{name}" tidak ada lagi di folder music/')
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(p.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    if len(x) < SR:
        raise ValueError(f"{f.name} tidak bisa dibaca sebagai musik")
    n, s = int((duration + 3) * SR), int(1.5 * SR)
    y = x[:n].copy()
    while len(y) < n and len(x) > 2 * s:  # repeated with a smooth seam
        u = np.linspace(0, 1, s)[:, None]
        y = np.concatenate([y[:-s], y[-s:] * np.sqrt(1 - u) + x[:s] * np.sqrt(u), x[s:]])[:n]
    y = np.pad(y, ((0, n - len(y)), (0, 0)))
    a, e = int(duration * SR), int((1.6 if ending else 0.22) * SR)
    a = a - e if ending else a
    y[a:a + e] *= np.linspace(1, 0, e)[:, None] ** 2
    y[a + e:] = 0
    return y, {"tempo": None, "bars": None, "beats": None}


# ------------------------------------------------------------- choice and placement
def music_names() -> list[str]:
    return ["none", *MOODS, *SONGS, *owned()]


PICK_SEEDS = {"funny": "lucu", "relaxed": "santai", "cheerful": "riang", "tense": "tegang", "sad": "sedih", "touching": "haru", "mystery": "misteri"}  # seeds from before the rename, so existing videos keep their song


def pick_song(name: str, vid: str) -> str:
    """A mood name becomes one song, fixed for the same video."""
    if name in MOODS:
        L = [k for k, v in SONGS.items() if v["mood"] == name]
        return L[zlib.crc32(f"{vid}/{PICK_SEEDS.get(name, name)}".encode()) % len(L)]
    return name


def segments(R: dict) -> list[dict]:
    """The music segments across the video: from commands per scene and per word."""
    D = R["total_duration"]
    A = R.get("music") or []
    if isinstance(A, str):  # old plan
        A = [{"t": 0.0, "song": A}]
    L, current = [], None
    for e in sorted(A, key=lambda e: e["t"]):
        t = min(max(0.0, e["t"]), D)
        if "song" in e or e.get("do") == "in":
            song = pick_song(e.get("song") or (L[-1]["song"] if L else "none"), R["id"])
            if current and current["song"] == song:
                continue
            if current:
                current["until"], current["outro"] = t, True
            current = {"song": song, "from": t, "until": D, "outro": True, "stages": []} if song != "none" else None
            if current:
                L.append(current)
        elif e["do"] == "stop" and current:
            current["until"], current["outro"], current = t, False, None
        elif current and e["do"] in ("up", "down"):
            current["stages"].append([t, e["do"]])
    return [x for x in L if x["until"] - x["from"] > 0.4]


def _loudness(x: np.ndarray) -> float:
    """Loudness above 150 Hz; bass is not audible on a phone speaker."""
    F = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    F *= (f / np.sqrt(f ** 2 + 150 ** 2))[:, None]
    return float(np.sqrt((np.abs(F) ** 2).sum() * 2 / len(x) ** 2 / x.shape[1])) + 1e-9


def build_music(R: dict) -> tuple[np.ndarray, list[dict]]:
    """Music for the whole video, stereo, with loudness already matched between songs."""
    N = int(R["total_duration"] * SR) + 1
    X, L = np.zeros((N, 2)), segments(R)
    for p in L:
        d = p["until"] - p["from"]
        x, info = _play_owned(p["song"], d, p["outro"]) if p["song"].startswith("sendiri/") else play(p["song"], d, p["outro"], zlib.crc32(f"{R['id']}/{p['from']}".encode()))
        x *= 0.1 / _loudness(x[:max(SR, int(d * SR))])
        x = np.tanh(x * 1.2) / 1.2  # sharp peaks are rounded off
        a = int(p["from"] * SR)
        if p["until"] < R["total_duration"] - 0.1 and p["outro"]:  # the next song enters; this song's tail must not pile up on it
            e, s = int(d * SR), int(0.5 * SR)
            x[e:e + s] *= np.linspace(1, 0, s)[:, None]
            x[e + s:] = 0
        if p["stages"]:
            db, t = np.zeros(len(x)), np.arange(len(x)) / SR + p["from"]
            for w, j in p["stages"]:
                if info["beats"]:
                    w = p["from"] + round((w - p["from"]) / info["beats"]) * info["beats"]
                db += np.clip((t - w) / 0.4, 0, 1) * (5 if j == "up" else -5)
            x *= 10 ** (np.clip(db, -10, 8) / 20)[:, None]
        x = x[:N - a]
        X[a:a + len(x)] += x
        p |= info
    return X, L


def sample(name: str, output: Path, duration: float = 20) -> None:
    """A sample to listen to in the app."""
    x, _ = build_music({"id": "contoh", "total_duration": duration, "music": [{"t": 0, "song": name}]})
    output.parent.mkdir(parents=True, exist_ok=True)
    sf.write(output, (x / (np.abs(x).max() + 1e-9) * 0.7).astype(np.float32), SR, subtype="PCM_16")
