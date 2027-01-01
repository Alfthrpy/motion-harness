"""Take a small part of the CC0 samples (VSCO 2 CE and VCSL), tidy them, and store them in assets/music. Run once; the result ships with the repo.

Usage: uv run python tools/music_samples.py <temporary download folder>
"""
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.parse import quote

import numpy as np
import soundfile as sf

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "assets/music"
SR = 44100
SOURCES = {"vsco": ("https://github.com/sgossner/VSCO-2-CE.git", "52ceb8232052f43e60090dbdccc6eff7d0252ac2"), "vcsl": ("https://github.com/sgossner/VCSL.git", "7f9e4b50cf48d03092cbcb8091c77bc67cd81409")}
# name: (source, path pattern with the pitch, maximum duration)
PITCHES = {
    "petik": ("vsco", r"Violin Section/Pizz/.*_(A|B|C|D|E|F#|G)(\d)_v2_rr[12]\.wav", 1.0), "petik_selo": ("vsco", r"Cello Section/pizzT/.*_([A-G]#?)(\d)_v2_RR1\.wav", 1.4),
    "bas": ("vsco", r"Solo Contrabass/Pizz/.*_([A-G]#?)(\d)_v1_rr1\.wav", 1.8), "tuba": ("vsco", r"Tuba/stac/.*_([A-G]#?)(\d)_v2_rr[12]_Sum\.wav", 0.8),
    "fagot": ("vsco", r"Bassoon/stac/.*_([A-G]#?)(\d)_v2_rr[12]\.wav", 0.7), "fagot_panjang": ("vsco", r"Bassoon/vib/.*_([A-G]#?)(\d)_v2_1\.wav", 3.2),
    "klarinet": ("vsco", r"Clarinet/stac/.*_([A-G]#?)(\d)_v2_rr[12]_sum\.wav", 0.7), "klarinet_panjang": ("vsco", r"Clarinet/susLong/.*_([A-G]#?)(\d)_v2_rr1_sum\.wav", 3.6),
    "suling": ("vsco", r"Flute/stac/.*_([A-G]#?)(\d)_v2_rr1\.wav", 0.7), "suling_panjang": ("vsco", r"Flute/susvib/.*_([A-G]#?)(\d)_v1_1\.wav", 3.2),
    "gesek": ("vsco", r"Violin Section/susVib/.*_([A-G]#?)(\d)_v1\.wav", 4.5), "gesek_viola": ("vsco", r"Viola Section/susvib/.*_([A-G]#?)(\d)_v1_1\.wav", 4.5), "gesek_selo": ("vsco", r"Cello Section/susvib/.*_([A-G]#?)(\d)_v1_1\.wav", 4.5),
    "getar": ("vsco", r"Viola Section/trem/.*_([A-G]#?)(\d)_v1_rr1\.wav", 4.0), "harpa": ("vsco", r"Strings/Harp/.*_([A-G]#?)([1-6])_mf\.wav", 2.6),
    "lonceng": ("vcsl", r"/Glockenspiel/glock_medium_([A-G]#?)(\d)_\d+\.wav", 1.6), "marimba": ("vcsl", r"/Marimba/Marimba_hit_Outrigger_([A-G]#?)(\d)_med_01\.wav", 1.1),
    "vibra": ("vcsl", r"Vibraphone/Soft Mallets/.*_([A-G]#?)(\d)_v2_rr1_Main\.wav", 2.8), "piano": ("vcsl", r"Upright Piano, Knight/Sustains/Player_vl2_rr1_(A|C#|F)([1-5])\.wav", 3.2),
    "dawai": ("vcsl", r"Strumstick/Finger/Strumstick_Finger_Str\d_Main_([A-G]#?)(\d)_vl2_rr\d\.wav", 1.6)}
HITS = {
    "klaves": ("vcsl", r"/Claves/Claves1_Hit_v2_rr\d_Mid\.wav", 0.3), "goyang_turun": ("vcsl", r"Shaker, Small/Mid_ShakerLowFaster_Down_rr[12]\.wav", 0.25), "goyang_naik": ("vcsl", r"Shaker, Small/Mid_ShakerLowFaster_Up_rr[12]\.wav", 0.25),
    "simbal_tutup": ("vcsl", r"Hi-Hat Cymbal/HiHat_HitC_v2_rr\d_Mid\.wav", 0.25), "segitiga": ("vcsl", r"Triangles/Triangle1_Hit_v1_rr1_Mid\.wav", 1.8), "kerincing": ("vcsl", r"Tambourine 1/Tamb1_Hit_v1_rr\d_Mid\.wav", 0.5),
    "kajon_rendah": ("vcsl", r"Cajon/Cajon_hit1_(?:mp|f)_rr1\.wav", 0.5), "kajon_tinggi": ("vcsl", r"Cajon/Cajon_hit3_(?:mp|f)_rr1\.wav", 0.4), "snar": ("vsco", r"snare/OldSnare/snare_pp?2?\.wav", 0.4), "snar_pinggir": ("vsco", r"snare/OldSnare/snare_rim\.wav", 0.3),
    "tepuk": ("vcsl", r"Claps/Clap_rr[1-3]\.wav", 0.4), "bedug": ("vsco", r"Percussion/BDrumNewhit_v3_rr[12]_Sum\.wav", 1.3), "timpani": ("vsco", r"Percussion/Timpani/[^/]*\.wav", 1.8), "ratchet": ("vcsl", r"Ratchet/Ratchet1_Crank_rr1_Mid\.wav", 0.9),
    "kabasa": ("vcsl", r"Cabasa/Cabasa1_Hit_rr\d_Mid\.wav", 0.3)}
NAME = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}


def download(address: str, f: Path) -> None:
    if f.is_file():
        return
    f.parent.mkdir(parents=True, exist_ok=True)
    with urllib.request.urlopen(address, timeout=60) as h:
        t = f.with_suffix(".sebagian")
        t.write_bytes(h.read())
        t.replace(f)


def read(f: Path, duration: float) -> np.ndarray:
    x, sr = sf.read(f, always_2d=True)
    x = x.mean(1)
    strength = np.abs(x)
    a = max(0, int(np.argmax(strength > strength.max() * 0.03)) - int(0.004 * sr))
    x = x[a:a + int(duration * sr)]
    if sr != SR:
        n = int(len(x) * SR / sr)
        F = np.fft.rfft(x)
        k = n // 2 + 1
        x = np.fft.irfft(F[:k] if k <= len(F) else np.pad(F, (0, k - len(F))), n) * n / len(x)
    e = min(len(x), int(0.12 * SR))
    x[-e:] *= np.linspace(1, 0, e) ** 2
    return x


def pitch(x: np.ndarray, m: int) -> tuple[float, float]:
    """Periodic match at pitch m, and its deviation in semitones."""
    y = x[int(0.06 * SR):int(0.36 * SR)]
    y = y - y.mean()
    n = len(y)
    F = np.fft.rfft(y, 2 * n)
    r = np.fft.irfft(F * np.conj(F))[:n]
    lag = np.arange(n)
    p = SR / (440 * 2 ** ((m - 69) / 12))
    d = np.arange(int(p * 0.955), int(p * 1.047) + 2)
    if d[-1] >= n:
        return 0.0, 0.0
    c = np.array([r[k] / (np.sqrt((y[:n - k] ** 2).sum() * (y[k:] ** 2).sum()) + 1e-12) for k in d])
    i = int(np.argmax(c))
    g = 0.0 if i in (0, len(c) - 1) else 0.5 * (c[i - 1] - c[i + 1]) / (c[i - 1] - 2 * c[i] + c[i + 1] + 1e-15)
    return float(c[i]), 12 * np.log2(p / (lag[d[i]] + g))


def pitch_error(x: np.ndarray, m: int) -> float:
    """True pitch deviation from m in semitones, from the peaks of its overtone series."""
    y = x[int(0.05 * SR):int(0.9 * SR)]
    F = np.abs(np.fft.rfft(y * np.hanning(len(y)), 2 ** 19))
    c = np.arange(-1.3, 1.3, 0.01)
    f = 440 * 2 ** ((m + c - 69) / 12)
    score = sum(F[np.minimum((f * h * 2 ** 19 / SR).round().astype(int), len(F) - 1)] * (f * h < 9000) / h ** 0.5 for h in range(1, 6 if m < 84 else 2))
    return round(float(c[np.argmax(score * (1 - 0.08 * np.abs(c)))]), 2)


def main(work_dir: Path) -> None:
    items = {}
    for s, (address, version) in SOURCES.items():
        d = work_dir / s
        if not (d / ".git").is_dir():
            subprocess.run(["git", "clone", "-q", "--depth", "1", "--filter=blob:none", "--no-checkout", address, str(d)], check=True)
        assert subprocess.run(["git", "-C", str(d), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip() == version, f"{s} sudah berubah; periksa lagi isi dan lisensinya"
        all_labels = subprocess.run(["git", "-C", str(d), "-c", "core.quotepath=off", "ls-tree", "-r", "--name-only", "HEAD"], capture_output=True, text=True).stdout.splitlines()
        items[s] = {n: [f for f in all_labels if re.search(p, f)] for n, (q, p, _) in {**PITCHES, **HITS}.items() if q == s}
        downloads = [(f"{address.removesuffix('.git').replace('github.com', 'raw.githubusercontent.com')}/{version}/{quote(f)}", work_dir / s / f) for L in items[s].values() for f in L]
        with ThreadPoolExecutor(16) as pool:
            list(pool.map(lambda x: download(*x), downloads))
    OUTPUT.mkdir(parents=True, exist_ok=True)
    index = {}
    for n, (s, pattern, duration) in {**PITCHES, **HITS}.items():
        L = items[s][n]
        assert L, f"{n}: tidak ada berkas"
        X = [read(work_dir / s / f, duration) for f in L]
        if n in HITS:
            X = [x / (np.abs(x).max() + 1e-9) * 0.8 for x in X][:3]
            M = [[0, 0.0]] * len(X)
        else:
            M = []
            label = [NAME[m[1]] + 12 * (int(m[2]) + 1) for m in (re.search(pattern, f) for f in L)]
            k = max((-12, 0, 12, 24), key=lambda k: sum(pitch(x, m + k)[0] + (0.02 if k == 12 else 0) for x, m in zip(X, label)))
            for x, m in zip(X, label):
                c = pitch_error(x, m + k)
                M.append([m + k, c])
            X = [x / (np.sqrt(np.mean(x[:int(0.35 * SR)] ** 2)) + 1e-9) * 0.14 for x in X]
            X = [x / max(1, np.abs(x).max() / 0.95) for x in X]
            print(f"{n:17} geser {k:+d}  {len(X)} sampel, {min(M)[0]}-{max(M)[0]}, sumbang terbesar {max(abs(c) for _, c in M):.2f}", [f"{k:+d}:{sum(pitch(x, m + k)[0] for x, m in zip(X, label)) / len(X):.2f}" for k in (-12, 0, 12, 24)], [f"{m}{c:+}" for m, c in M if abs(c) > 0.3])
        # one file per instrument: faster to read and fewer files in the repo
        first, t = [], 0
        for x, (m, c) in zip(X, M):
            first.append([m, c, t, len(x)])
            t += len(x)
        with sf.SoundFile(OUTPUT / f"{n}.ogg", "w", SR, 1, format="OGG", subtype="VORBIS", compression_level=0.35) as h:
            x = np.concatenate(X).astype(np.float32)
            for i in range(0, len(x), SR):
                h.write(x[i:i + SR])
        index[n] = first
    (OUTPUT / "index.json").write_text(json.dumps(index, separators=(",", ":")), "utf8")
    print("total MB", round(sum(f.stat().st_size for f in OUTPUT.iterdir()) / 1e6, 1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
