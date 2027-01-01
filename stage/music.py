"""Memainkan songs.py dengan sampel alat asli, dan menempatkannya di cerita: mulai di ketukan pertama, berhenti di kata, ditutup dengan akor penutup."""
import functools
import json
import subprocess
import zlib
from pathlib import Path

import numpy as np
import soundfile as sf

from .songs import LAGU, SUASANA
from .environment import AKAR
from .voice import SR

SAMPEL = AKAR / "assets/music"
SENDIRI = AKAR / "music"
PERINTAH = ("masuk", "henti", "naik", "turun")
NADA = {n: i for i, n in enumerate("C C# D D# E F F# G G# A A# B".split())}
AKOR = {"": (0, 4, 7), "m": (0, 3, 7), "7": (0, 4, 7, 10), "m7": (0, 3, 7, 10), "maj7": (0, 4, 7, 11), "dim": (0, 3, 6)}
# kuat, posisi kiri-kanan, ekor setelah nada dilepas (detik), nada tengah untuk akor
ALAT = {"petik": (1, -0.35, 0.5, 67), "petik_selo": (1, 0.3, 0.6, 50), "bas": (1.1, 0.1, 0.35, 40), "tuba": (0.9, 0.25, 0.12, 43), "fagot": (0.85, 0.2, 0.1, 55), "fagot_panjang": (0.8, 0.2, 0.15, 55),
        "klarinet": (0.8, -0.1, 0.1, 64), "klarinet_panjang": (0.7, -0.1, 0.18, 64), "suling": (0.75, 0.12, 0.1, 76), "suling_panjang": (0.65, 0.12, 0.2, 76), "gesek": (0.65, -0.3, 0.35, 70),
        "gesek_viola": (0.7, 0.1, 0.4, 62), "gesek_selo": (0.75, 0.3, 0.35, 48), "getar": (0.8, -0.2, 0.3, 62), "harpa": (0.9, -0.25, 1.6, 62), "lonceng": (0.7, 0.4, 1.4, 86), "marimba": (0.95, -0.15, 0.9, 67),
        "vibra": (0.85, 0.15, 0.9, 67), "piano": (0.9, 0, 0.5, 60), "dawai": (0.85, -0.3, 0.7, 64)}


@functools.cache
def _indeks() -> dict:
    return json.loads((SAMPEL / "index.json").read_text("utf8"))


@functools.cache
def _rekaman(alat: str) -> np.ndarray:
    """Seluruh sampel satu alat; kenyaringan antarnada diratakan karena pemain aslinya tidak memukul sama keras."""
    x = sf.read(SAMPEL / f"{alat}.ogg", dtype="float32")[0].astype(np.float64)
    L = [(a, n) for m, _, a, n in _indeks()[alat] if m >= 0]
    k = [np.sqrt(np.mean(x[a:a + min(n, SR // 2)] ** 2)) for a, n in L]
    for (a, n), v in zip(L, k):
        x[a:a + n] *= (np.median(k) / v) ** 0.75
    return x


@functools.lru_cache(600)
def _bunyi(alat: str, nada: int, giliran: int) -> np.ndarray:
    """Sampel terdekat, digeser ke nada yang diminta."""
    L = _indeks()[alat]
    if nada < 0:
        m, c, a, n = L[giliran % len(L)]
        return _rekaman(alat)[a:a + n]
    dekat = min(abs(m + c - nada) for m, c, *_ in L)
    L = [x for x in L if abs(x[0] + x[1] - nada) <= dekat + 0.9]
    m, c, a, n = L[giliran % len(L)]
    x = _rekaman(alat)[a:a + n]
    laju = 2 ** ((nada - m - c) / 12)
    p = np.arange(1, int((n - 3) / laju)) * laju  # interpolasi Hermite empat titik
    i = p.astype(int)
    f = p - i
    w, x0, x1, y = x[i - 1], x[i], x[i + 1], x[i + 2]
    c1, c2, c3 = 0.5 * (x1 - w), w - 2.5 * x0 + 2 * x1 - 0.5 * y, 0.5 * (y - w) + 1.5 * (x0 - x1)
    return ((c3 * f + c2) * f + c1) * f + x0


def nada(n: str) -> int:
    return NADA[n[:-1].upper()] + 12 * (int(n[-1]) + 1)


def akor(n: str) -> tuple[int, tuple]:
    k = n[:2] if n[1:2] == "#" else n[:1]
    return NADA[k], AKOR[n[len(k):]]


def melodi(teks: str) -> list[list[tuple]]:
    """Per birama: (ketukan mulai, nada atau None, lama)."""
    H = []
    for b in teks.split("|"):
        t, L = 0.0, []
        for x in b.split():
            n, d = x.split(":")
            L.append((t, None if n == "r" else nada(n), float(d)))
            t += float(d)
        H.append(L)
    return H


def _susunan(n: int) -> list[tuple[str, int]]:
    """Bagian dan birama ke berapa, untuk n birama termasuk dua birama penutup."""
    isi = max(0, n - 2)
    buka = 2 if isi >= 10 else 0
    L = [("i", k) for k in range(buka)]
    urut = ("A", "B", "A", "B")
    while len(L) < isi:
        q = (len(L) - buka) // 8
        L.append((urut[q % 4], (len(L) - buka) % 8))
    return L + [("akhir", 0), ("akhir", 1)][-min(n, 2):]


def mainkan(nama: str, lama: float, penutup: bool, seed: int) -> tuple[np.ndarray, dict]:
    """Stereo sepanjang lama detik (ditambah ekor). Tempo digeser sedikit supaya akhir jatuh tepat di ketukan."""
    G = LAGU[nama]
    ketuk, acakan = G.get("ketuk", 4), {}
    ket = 60 / G["tempo"]
    if penutup:  # ketukan pertama birama terakhir jatuh sebelum video habis, lalu berdering
        dering = min(1.9, lama * 0.3)
        calon = range(1, max(3, int(lama / (ket * ketuk)) + 3))
        ubah = lambda n: (lama - dering) / ((n - 1) * ketuk * ket) if n > 1 else 1.0
        birama = min(calon, key=lambda n: abs(np.log(ubah(n))) + (0.03 if n % 2 else 0) + (0.02 if (n - 2) % 4 else 0) + (9 if n == 1 and lama > 3 else 0))
        ket *= min(1.22, max(0.82, ubah(birama)))
        susun = _susunan(birama)
    else:
        n = max(1, round(lama / ket))
        ket = lama / n if 0.8 < lama / n / ket < 1.25 else ket
        birama = -(-n // ketuk)
        susun = _susunan(birama + 2)[:-2]
    N = int((lama + 3) * SR)
    kering, basah = np.zeros((N, 2)), np.zeros((N, 2))
    ayun, giliran = G.get("ayun", 0), {}
    bagian = {k: (a.split(), melodi(m)) for k, (a, m) in G["bagian"].items()}
    batas = lama if not penutup else N / SR

    def bunyikan(alat, q0, q, d, n, kuat, acak=0.008, peran="iring"):
        """q ketukan di dalam birama; d lama dalam ketukan."""
        r = acakan.setdefault((alat, peran), np.random.default_rng([seed, zlib.crc32(f"{alat}{peran}".encode())]))
        q += ayun if abs(q % 1 - 0.5) < 1e-6 else 0
        t = max(0.0, (q0 + q) * ket + r.normal(0, acak / 2))
        if t >= batas - 0.03:
            return
        g, pan, ekor, _ = ALAT.get(alat, (1, 0.05, 2, 0))
        k = giliran[alat, peran] = giliran.get((alat, peran), int(r.integers(4))) + 1
        x = _bunyi(alat, n, k)
        if n >= 0:
            e = int(ekor * SR)
            lepas = d * ket
            if penutup and t + lepas > lama - 0.55 * dering:  # nada penutup dilepas sebelum video habis
                lepas, e = max(0.15, lama - 0.55 * dering - t), int(max(ekor, 0.5 * dering) * SR)
            p = min(len(x), int(lepas * SR) + e)
            x = x[:p].copy()
            e = min(e, p)
            x[-e:] *= np.cos(np.linspace(0, np.pi / 2, e)) ** 2
        a = int(t * SR)
        x = x[:N - a] * g * kuat * r.uniform(0.88, 1.08)
        y = x[:, None] * np.array([np.cos((pan + 1) * np.pi / 4), np.sin((pan + 1) * np.pi / 4)]) * 1.41
        kering[a:a + len(y)] += y
        basah[a:a + len(y)] += y * (0.35 if alat in ("bas", "tuba", "bedug", "kajon_rendah", "timpani") else 1)

    for b, (bag, k) in enumerate(susun):
        A, M = bagian["A" if bag == "i" else bag]
        dasar, selang = akor(A[k])
        q0, tutup = b * ketuk, bag == "akhir" and k == 1
        for alat, jenis, pola, kuat, di in G["iring"]:
            if di and bag != "akhir" and bag not in di:
                continue
            if bag == "akhir" and di == "B":
                continue
            langkah = ketuk / len(pola)
            if tutup:  # semua berhenti bersama di satu pukulan
                pola = ("1" if jenis == "bas" else "x") + "-" * (len(pola) - 1)
            for i, h in enumerate(pola):
                if h in ".-":
                    continue
                d = langkah * (1 + len(pola[i + 1:]) - len(pola[i + 1:].lstrip("-")))
                tekan = kuat * (1.0 if i == 0 else 0.88 if i * langkah % 1 == 0 else 0.76) * (1.1 if tutup else 1)
                if jenis == "pukul":
                    bunyikan(alat, q0, i * langkah, d, -1, tekan * (0.55 if h == "o" else 1), 0.006)
                elif jenis == "bas":
                    n = 28 + (dasar - 4) % 12 + {"1": 0, "3": selang[1], "5": selang[2], "8": 12}[h] + (12 if ALAT[alat][3] > 45 else 0)
                    bunyikan(alat, q0, i * langkah, d, n, tekan)
                else:
                    pusat = ALAT[alat][3]
                    S = sorted(pusat - 5 + (dasar + s - pusat + 5) % 12 for s in selang)
                    for j, n in enumerate(S if h == "x" else [S[int(h) % len(S)] + 12 * (int(h) // len(S))]):
                        bunyikan(alat, q0, i * langkah + (j * 0.012 / ket if h == "x" and alat in ("dawai", "harpa", "piano") else 0), d, n, tekan * (0.62 if h == "x" else 1))
        if bag != "i":
            alat = G.get("alat_B", G["alat"]) if bag == "B" else G["alat"]
            for q, n, d in M[k]:
                if n is not None:
                    bunyikan(alat, q0, q, d * (0.95 if d > 0.5 else 0.8), n, 0.95 if q % 2 == 0 else 0.85, 0.012, "melodi")
                    if G.get("tebal"):
                        bunyikan(G["tebal"], q0, q, d, n + 12, 0.16, peran="melodi")
    x = kering + _gema(basah) * 0.24
    if penutup:
        a, e = int((lama - 0.3 * dering) * SR), int(0.3 * dering * SR)
        x[a:a + e] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
        x[a + e:] = 0
    else:
        a, e = int(lama * SR), int(0.22 * SR)
        x[a:a + e] *= (np.cos(np.linspace(0, np.pi / 2, e)) ** 2)[:, None]
        x[a + e:] = 0
    return x, {"tempo": round(60 / ket, 1), "birama": len(susun), "ketukan": ket}


@functools.cache
def _ruang() -> np.ndarray:
    """Gema ruangan kecil: pantulan awal lalu ekor yang makin redup nada tingginya."""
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


def _gema(x: np.ndarray) -> np.ndarray:
    h = _ruang()
    n = 2 ** int(np.ceil(np.log2(len(x) + len(h))))
    return np.stack([np.fft.irfft(np.fft.rfft(x[:, c], n) * np.fft.rfft(h[:, c], n), n)[:len(x)] for c in (0, 1)], 1)


# ------------------------------------------------------------- musik milik pemilik
def milik() -> list[str]:
    return sorted(f"sendiri/{f.stem}" for f in SENDIRI.glob("*") if f.suffix.lower() in (".mp3", ".wav", ".ogg", ".flac", ".m4a")) if SENDIRI.is_dir() else []


def _putar_milik(nama: str, lama: float, penutup: bool) -> tuple[np.ndarray, dict]:
    f = next((f for f in SENDIRI.glob("*") if f.stem == nama.split("/", 1)[1]), None)
    if not f:
        raise ValueError(f'musik "{nama}" tidak ada lagi di folder music/')
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-f", "f32le", "-ac", "2", "-ar", str(SR), "-"], capture_output=True)
    x = np.frombuffer(p.stdout, np.float32).reshape(-1, 2).astype(np.float64)
    if len(x) < SR:
        raise ValueError(f"{f.name} tidak bisa dibaca sebagai musik")
    n, s = int((lama + 3) * SR), int(1.5 * SR)
    y = x[:n].copy()
    while len(y) < n and len(x) > 2 * s:  # diulang dengan sambungan halus
        u = np.linspace(0, 1, s)[:, None]
        y = np.concatenate([y[:-s], y[-s:] * np.sqrt(1 - u) + x[:s] * np.sqrt(u), x[s:]])[:n]
    y = np.pad(y, ((0, n - len(y)), (0, 0)))
    a, e = int(lama * SR), int((1.6 if penutup else 0.22) * SR)
    a = a - e if penutup else a
    y[a:a + e] *= np.linspace(1, 0, e)[:, None] ** 2
    y[a + e:] = 0
    return y, {"tempo": None, "birama": None, "ketukan": None}


# ------------------------------------------------------------- pilihan dan penempatan
def nama_musik() -> list[str]:
    return ["tanpa", *SUASANA, *LAGU, *milik()]


def pilih(nama: str, vid: str) -> str:
    """Nama suasana menjadi satu lagu, tetap untuk video yang sama."""
    if nama in SUASANA:
        L = [k for k, v in LAGU.items() if v["suasana"] == nama]
        return L[zlib.crc32(f"{vid}/{nama}".encode()) % len(L)]
    return nama


def potongan(R: dict) -> list[dict]:
    """Bagian-bagian musik sepanjang video: dari perintah per adegan dan per kata."""
    D = R["durasi"]
    A = R.get("musik") or []
    if isinstance(A, str):  # rencana lama
        A = [{"t": 0.0, "lagu": A}]
    L, kini = [], None
    for e in sorted(A, key=lambda e: e["t"]):
        t = min(max(0.0, e["t"]), D)
        if "lagu" in e or e.get("lakukan") == "masuk":
            lagu = pilih(e.get("lagu") or (L[-1]["lagu"] if L else "tanpa"), R["id"])
            if kini and kini["lagu"] == lagu:
                continue
            if kini:
                kini["sampai"], kini["penutup"] = t, True
            kini = {"lagu": lagu, "dari": t, "sampai": D, "penutup": True, "tahap": []} if lagu != "tanpa" else None
            if kini:
                L.append(kini)
        elif e["lakukan"] == "henti" and kini:
            kini["sampai"], kini["penutup"], kini = t, False, None
        elif kini and e["lakukan"] in ("naik", "turun"):
            kini["tahap"].append([t, e["lakukan"]])
    return [x for x in L if x["sampai"] - x["dari"] > 0.4]


def _keras(x: np.ndarray) -> float:
    """Kenyaringan di atas 150 Hz; bas tidak terdengar di pengeras suara ponsel."""
    F = np.fft.rfft(x, axis=0)
    f = np.fft.rfftfreq(len(x), 1 / SR)
    F *= (f / np.sqrt(f ** 2 + 150 ** 2))[:, None]
    return float(np.sqrt((np.abs(F) ** 2).sum() * 2 / len(x) ** 2 / x.shape[1])) + 1e-9


def musik(R: dict) -> tuple[np.ndarray, list[dict]]:
    """Musik seluruh video, stereo, kenyaringannya sudah disamakan antarlagu."""
    N = int(R["durasi"] * SR) + 1
    X, L = np.zeros((N, 2)), potongan(R)
    for p in L:
        d = p["sampai"] - p["dari"]
        x, info = _putar_milik(p["lagu"], d, p["penutup"]) if p["lagu"].startswith("sendiri/") else mainkan(p["lagu"], d, p["penutup"], zlib.crc32(f"{R['id']}/{p['dari']}".encode()))
        x *= 0.1 / _keras(x[:max(SR, int(d * SR))])
        x = np.tanh(x * 1.2) / 1.2  # puncak tajam dibulatkan
        a = int(p["dari"] * SR)
        if p["sampai"] < R["durasi"] - 0.1 and p["penutup"]:  # lagu berikutnya masuk; ekor lagu ini jangan menumpuk
            e, s = int(d * SR), int(0.5 * SR)
            x[e:e + s] *= np.linspace(1, 0, s)[:, None]
            x[e + s:] = 0
        if p["tahap"]:
            db, t = np.zeros(len(x)), np.arange(len(x)) / SR + p["dari"]
            for w, j in p["tahap"]:
                if info["ketukan"]:
                    w = p["dari"] + round((w - p["dari"]) / info["ketukan"]) * info["ketukan"]
                db += np.clip((t - w) / 0.4, 0, 1) * (5 if j == "naik" else -5)
            x *= 10 ** (np.clip(db, -10, 8) / 20)[:, None]
        x = x[:N - a]
        X[a:a + len(x)] += x
        p |= info
    return X, L


def contoh(nama: str, keluar: Path, lama: float = 20) -> None:
    """Cuplikan untuk didengarkan di aplikasi."""
    x, _ = musik({"id": "contoh", "durasi": lama, "musik": [{"t": 0, "lagu": nama}]})
    keluar.parent.mkdir(parents=True, exist_ok=True)
    sf.write(keluar, (x / (np.abs(x).max() + 1e-9) * 0.7).astype(np.float32), SR, subtype="PCM_16")
