"""Efek suara, suara ruangan, dan campuran akhir. Efek disintesis dari kode; musik dimainkan music.py."""
import math
import subprocess
from pathlib import Path

import numpy as np
import soundfile as sf

from .music import musik
from .voice import SR, ubah_sr

BUNYI: dict[str, tuple] = {}


def bunyi(nama, guna):
    def simpan(f):
        BUNYI[nama] = (f, guna)
        return f
    return simpan


def _t(d):
    return np.arange(int(d * SR)) / SR


def _bising(n, r, rendah=0.0, tinggi=20000.0):
    """Bising yang disaring lewat spektrum."""
    F = np.fft.rfft(r.normal(0, 1, n))
    f = np.fft.rfftfreq(n, 1 / SR)
    F *= 1 / (1 + (f / tinggi) ** 4) * (1 - 1 / (1 + (f / max(rendah, 1e-3)) ** 4) if rendah else 1)
    x = np.fft.irfft(F, n)
    return x / (np.abs(x).max() + 1e-9)


def _padam(t, cepat, serang=0.002):
    return np.exp(-t * cepat) * np.clip(t / serang, 0, 1)


def _mode(t, r, daftar):
    """Benda padat dipukul: beberapa nada yang padam sendiri-sendiri."""
    return sum(a * np.sin(2 * np.pi * f * t + r.uniform(0, 6)) * np.exp(-t * d) for f, a, d in daftar) * np.clip(t / 0.0008, 0, 1)


@bunyi("langkah", "satu langkah kaki; otomatis dari gerak jalan")
def langkah(r):
    t, k = _t(0.18), r.uniform(0.88, 1.14)
    return _mode(t, r, [(95 * k, 1, 38), (190 * k, 0.4, 60)]) + _bising(len(t), r, 400, 2600) * _padam(t, 75) * 0.35


@bunyi("taruh", "benda diletakkan di meja; otomatis")
def taruh(r):
    t = _t(0.25)
    return _mode(t, r, [(310, 0.8, 45), (720, 0.5, 60), (1450, 0.25, 90)]) + _bising(len(t), r, 800, 5000) * _padam(t, 120) * 0.5


@bunyi("ambil", "gesekan kecil saat benda diambil; otomatis")
def ambil(r):
    t = _t(0.16)
    return _bising(len(t), r, 1500, 6000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.4


@bunyi("duduk", "badan jatuh ke kursi; otomatis")
def duduk(r):
    t = _t(0.3)
    return _mode(t, r, [(80, 1, 25), (140, 0.4, 30)]) * 0.8 + _bising(len(t), r, 300, 1800) * _padam(t, 22, 0.02) * 0.3


@bunyi("gelas", "denting gelas")
def gelas(r):
    t = _t(0.9)
    return _mode(t, r, [(2210, 1, 7), (3480, 0.6, 10), (5320, 0.35, 15), (7100, 0.15, 22)]) * 0.5


@bunyi("sendok", "sendok mengaduk gelas")
def sendok(r):
    x = np.zeros(int(1.5 * SR))
    for i in range(7):
        a = int((0.05 + i * 0.19 + r.uniform(-0.02, 0.02)) * SR)
        y = _mode(_t(0.3), r, [(2600 * r.uniform(0.95, 1.05), 1, 22), (4100, 0.5, 30)]) * r.uniform(0.2, 0.45)
        x[a:a + len(y)] += y[:len(x) - a]
    return x


@bunyi("pintu", "pintu dibuka lalu tertutup")
def pintu(r):
    t = _t(0.9)
    derit = np.sin(2 * np.pi * np.cumsum(330 + 140 * np.sin(t * 5) + 60 * r.normal(0, 1, len(t)).cumsum() / 90) / SR)
    x = np.sign(derit) * 0.05 * np.sin(np.pi * np.clip(t / 0.6, 0, 1)) ** 2 * (0.6 + 0.4 * np.sin(2 * np.pi * 27 * t))
    a = int(0.64 * SR)
    y = _mode(_t(0.25), r, [(85, 1, 22), (170, 0.6, 30), (420, 0.3, 55)])
    x[a:a + len(y)] += y[:len(x) - a]
    return x


@bunyi("ketuk", "tiga ketukan di pintu")
def ketuk(r):
    x = np.zeros(int(0.85 * SR))
    for i in range(3):
        y = _mode(_t(0.2), r, [(180, 1, 32), (410, 0.6, 45), (900, 0.25, 80)])
        a = int((i * 0.19 + r.uniform(0, 0.012)) * SR)
        x[a:a + len(y)] += y
    return x


@bunyi("telepon", "dering ponsel dua kali")
def telepon(r):
    t = _t(1.7)
    p = ((t % 0.85) < 0.5) * 1.0
    return np.convolve((np.sin(2 * np.pi * 1318 * t) * ((t % 0.1) < 0.05) + np.sin(2 * np.pi * 1568 * t) * ((t % 0.1) >= 0.05)) * p * 0.35, np.ones(40) / 40, "same")


@bunyi("notif", "bunyi pesan masuk")
def notif(r):
    t = _t(0.6)
    return (np.sin(2 * np.pi * 1047 * t) * _padam(t, 11) + np.where(t > 0.1, np.sin(2 * np.pi * 1568 * t) * np.exp(-np.maximum(t - 0.1, 0) * 9), 0)) * 0.4


@bunyi("desing", "gerak cepat, cocok untuk kamera atau tangan")
def desing(r):
    t = _t(0.38)
    return _bising(len(t), r, 500, 3800) * np.sin(np.pi * (t / t[-1]) ** 0.7) ** 3 * 0.7


@bunyi("jatuh", "benda berat jatuh")
def jatuh(r):
    t = _t(0.7)
    return _mode(t, r, [(62, 1.2, 12), (118, 0.7, 18), (260, 0.4, 30)]) + _bising(len(t), r, 200, 3000) * _padam(t, 24) * 0.5


@bunyi("kertas", "kertas dibuka atau diremas")
def kertas(r):
    t = _t(0.55)
    letup = (r.random(len(t)) < 0.006) * r.normal(0, 1, len(t))
    return np.convolve(letup, np.exp(-np.arange(200) / 30), "same") * np.sin(np.pi * t / t[-1]) * 0.5 + _bising(len(t), r, 2500, 9000) * np.sin(np.pi * t / t[-1]) ** 2 * 0.16


@bunyi("jeng", "hentakan dramatis, pakai hemat")
def jeng(r):
    t = _t(1.8)
    return sum(np.sin(2 * np.pi * f * t + 0.6 * np.sin(2 * np.pi * f * t)) * a for f, a in ((98, 1), (116.5, 0.8), (147, 0.6), (196, 0.35))) * _padam(t, 2.4, 0.005) * 0.4


@bunyi("plop", "muncul lucu")
def plop(r):
    t = _t(0.16)
    return np.sin(2 * np.pi * np.cumsum(260 + 900 * (t / t[-1]) ** 2) / SR) * np.sin(np.pi * t / t[-1]) ** 0.7 * 0.6


@bunyi("guntur", "guntur dari jauh")
def guntur(r):
    t = _t(3.2)
    return _bising(len(t), r, 25, 160) * (_padam(t, 1.1, 0.12) + 0.5 * np.exp(-((t - 0.9) / 0.35) ** 2))


@bunyi("klakson", "klakson motor")
def klakson(r):
    t = _t(0.55)
    p = ((t < 0.16) | (t > 0.24)) * 1.0
    return np.convolve(np.sign(np.sin(2 * np.pi * 415 * t) + np.sin(2 * np.pi * 523 * t)) * p * 0.22, np.ones(18) / 18, "same")


@bunyi("sirene", "tanda bahaya kapal atau gedung")
def sirene(r):
    t = _t(2.4)
    return np.sin(2 * np.pi * np.cumsum(520 + 170 * np.sign(np.sin(2 * np.pi * 1.25 * t))) / SR) * 0.3


# ------------------------------------------------------------- suara ruangan
def ruangan(nama: str, suasana: str, d: float, r) -> np.ndarray:
    """Alas bunyi tipis sesuai tempat; hening total terdengar palsu."""
    n = int(d * SR)
    t = np.arange(n) / SR
    x = _bising(n, r, 40, 420) * 0.30

    def titik(tiap, buat, kuat):
        q = r.exponential(tiap)
        while q < d - 0.3:
            y = buat() * kuat * r.uniform(0.4, 1)
            a = int(q * SR)
            x[a:a + len(y)] += y[:n - a]
            q += r.exponential(tiap)

    def burung():
        q = _t(r.uniform(0.08, 0.2))
        f = r.uniform(2600, 4200)
        return np.tile(np.sin(2 * np.pi * np.cumsum(f + 700 * np.sin(q * r.uniform(30, 70))) / SR) * np.sin(np.pi * q / q[-1]) ** 2, r.integers(1, 4))
    dasar = nama.split("@")[0]
    if suasana == "malam" and dasar != "kapal":
        x += np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0.2) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.31 * t)) * 0.05  # jangkrik
    if dasar in ("warkop", "pasar"):
        gumam = sum(_bising(n, r, 180, 900) * np.clip(np.interp(t, np.arange(0, d + 1, 0.17), r.normal(0.1, 0.5, len(np.arange(0, d + 1, 0.17)))), 0, 1) for _ in range(3))
        x += gumam * (0.45 if dasar == "pasar" else 0.2)
        titik(6 if dasar == "warkop" else 9, lambda: gelas(r), 0.07)
    if dasar in ("taman", "pasar") and suasana != "malam":
        titik(1.8, burung, 0.09)
    if dasar == "taman":
        x += _bising(n, r, 300, 2200) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.13 * t + 1)) * 0.14
    if dasar in ("kantor", "kapal"):
        f = 100 if dasar == "kantor" else 58
        x += (np.sin(2 * np.pi * f * t) + 0.4 * np.sin(2 * np.pi * 2 * f * t)) * (0.05 if dasar == "kantor" else 0.16)
    if dasar == "kapal":
        titik(3.2, lambda: np.sin(2 * np.pi * r.choice([880, 1175, 1480]) * _t(0.09)) * np.hanning(len(_t(0.09))), 0.05)
    return x


# ------------------------------------------------------------- campuran
def _rata(x, lebar: int) -> np.ndarray:
    """Rata-rata berjalan terpusat; waktunya tidak bergantung pada lebar jendela."""
    c = np.concatenate([[0.0], np.cumsum(x, dtype=float)])
    i = np.arange(len(x))
    a, b = np.maximum(0, i - lebar // 2), np.minimum(len(x), i + lebar // 2 + 1)
    return (c[b] - c[a]) / (b - a)


def _mulus(x, naik: float, turun: float) -> np.ndarray:
    """Selubung 0..1 yang mendahului dialog dan lepas pelan; jeda pendek antar kalimat tidak membuat musik memompa."""
    k = 441
    y = x[:len(x) // k * k].reshape(-1, k).max(1).astype(float)
    for lebar, f in ((int(0.9 * SR / k), np.max), (int(0.9 * SR / k), np.min)):  # jeda di bawah 0,9 detik ditutup
        y = f(np.lib.stride_tricks.sliding_window_view(np.pad(y, (lebar // 2, lebar - 1 - lebar // 2), mode="edge"), lebar), 1)
    a, b, v, h = 1 / (naik * SR / k), 1 / (turun * SR / k), 0.0, np.zeros(len(y))
    dulu = int(naik * SR / k)
    y = np.concatenate([y[dulu:], np.repeat(y[-1:], dulu)])
    for i, t in enumerate(y):
        v = min(1.0, v + a) if t else max(0.0, v - b)
        h[i] = v
    h = h * h * (3 - 2 * h)
    return np.interp(np.arange(len(x)), np.arange(len(h)) * k, h)


def _campur_musik(m: np.ndarray, dialog: np.ndarray, kuat: float = 1.0) -> tuple[np.ndarray, float | None]:
    """Musik 10 dB di bawah dialog saat kosong dan 19 dB di bawahnya saat ada yang bicara; daerah suara manusia diberi ruang lebih."""
    ada = np.abs(dialog) > 0.01
    bicara = _rata(ada, SR // 5) > 0.02
    tingkat = np.sqrt(np.mean(dialog[bicara] ** 2)) if bicara.sum() > SR // 4 else 0.08
    n = len(m)
    F, f = np.fft.rfft(m, axis=0), np.fft.rfftfreq(n, 1 / SR)
    lengkung = np.exp(-(np.log2(np.maximum(f, 1) / 1300) / 1.35) ** 2)  # kira-kira 400-4000 Hz
    vokal = np.fft.irfft(F * lengkung[:, None], n, axis=0)
    sisa = m - vokal
    e = _mulus(bicara, 0.35, 0.9)[:, None]
    m = (sisa * 10 ** (-7.5 * e / 20) + vokal * 10 ** (-(1 + 11 * e) / 20)) * tingkat * 10 ** (-10 / 20) / 0.1 * kuat
    if bicara.sum() <= SR // 4:
        return m, None
    s = m[bicara]
    return m, round(float(20 * math.log10((np.sqrt(np.mean(s ** 2)) + 1e-9) / tingkat)), 1)


def campur(R: dict, suara: dict, peristiwa: list[dict], keluar: Path) -> dict:
    """Gabungkan dialog, efek, ruangan, dan musik. Musik turun saat ada dialog; akhir -14 LUFS."""
    n = int(R["durasi"] * SR) + 1
    r = np.random.default_rng(int.from_bytes(R["id"].encode()[:8].ljust(8, b"0"), "big"))
    dialog, efek, alas = np.zeros(n), np.zeros(n), np.zeros(n)
    for k in R["klip"]:
        x, sr, *_ = suara[tuple(k["kunci"])]
        y = ubah_sr(x, sr)
        a = int(k["t"] * SR)
        dialog[a:a + len(y)] += y[:n - a]
    kuat = {"langkah": 0.16, "duduk": 0.2, "taruh": 0.2, "ambil": 0.14}
    for e in [*peristiwa, *R["bunyi"]]:
        if e["nama"] not in BUNYI:
            continue
        y = BUNYI[e["nama"]][0](r)
        y = y / (np.abs(y).max() + 1e-9) * kuat.get(e["nama"], 0.34) * e.get("kuat", 1.0)
        a = int(e["t"] * SR)
        if 0 <= a < n:
            efek[a:a + len(y)] += y[:n - a]
    for q in R["ruang"]:
        a, b = int(q["mulai"] * SR), min(n, int(q["sampai"] * SR))
        y = ruangan(q["set"], q["suasana"], (b - a) / SR + 0.01, r)[:b - a]
        u = np.minimum(1, np.minimum(np.arange(len(y)), np.arange(len(y))[::-1]) / (0.12 * SR))
        alas[a:a + len(y)] += y * u * 0.02
    m, lagu = musik(R)
    jarak = None
    if lagu:
        m, jarak = _campur_musik(m[:n], dialog)
    x = (dialog + efek + alas)[:, None] + m
    x = x / max(1.0, np.abs(x).max() / 0.98)
    mentah = keluar.with_suffix(".mentah.wav")
    sf.write(mentah, x.astype(np.float32), SR, subtype="FLOAT")
    hasil = normalkan(mentah, keluar)
    mentah.unlink()
    return {**hasil, "musik": [{"lagu": p["lagu"], "dari": round(p["dari"], 2), "sampai": round(p["sampai"], 2)} for p in lagu], "musik_saat_dialog_db": jarak, "efek": len(peristiwa) + len(R["bunyi"])}


def ukur(jalur: Path) -> dict:
    p = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", str(jalur), "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True)
    e = p.stderr[p.stderr.rfind("Summary"):]
    ambil = lambda a: float(e.split(a)[1].split()[0])
    return {"lufs": ambil("I:"), "puncak_db": ambil("Peak:")}


def normalkan(masuk: Path, keluar: Path, target=-14.0, puncak=-1.2) -> dict:
    """Ratakan dinamika ringan, lalu naikkan sampai target. Pembatas memakai sampel rapat supaya puncak sebenarnya ikut terjaga."""
    naik = target - ukur(masuk)["lufs"]
    for _ in range(8):
        rantai = f"volume={naik:.2f}dB,acompressor=threshold=-18dB:ratio=2.5:attack=6:release=120:makeup=1,aresample=176400,alimiter=limit={10 ** ((puncak - 0.2) / 20):.4f}:attack=3:release=60:level=false,aresample={SR}"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(masuk), "-af", rantai, "-c:a", "pcm_s16le", str(keluar)], check=True)
        h = ukur(keluar)
        if abs(h["lufs"] - target) <= 0.3:
            break
        naik += (target - h["lufs"]) * 1.1
    return h
