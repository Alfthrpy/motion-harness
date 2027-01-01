"""Waktu tiap kata naskah, dari yang didengar Whisper atau waktu per karakter penyedia."""
import re
from difflib import SequenceMatcher

import numpy as np


def pecah(teks: str) -> dict:
    """Kata tampil = potongan antar spasi yang mengandung huruf atau angka. Tanda baca lepas menempel ke kata sebelumnya."""
    tampil = []
    for k in teks.split():
        if re.search(r"\w", k) or not tampil:
            tampil.append(k)
        else:
            tampil[-1] += " " + k
    return {"tampil": tampil}


def polos(kata: str) -> str:
    return re.sub(r"[^\w]", "", kata, flags=re.U).lower()


def _ucap(kata: str, ejaan: dict) -> str:
    """Huruf yang benar-benar diucapkan untuk satu kata naskah."""
    from dalang.judge import canonical
    from dalang.normalize import normalize
    return canonical(normalize(kata, ejaan or None)) or canonical(kata)


def selaraskan(teks: str, dengar: list[tuple[str, float, float]], x: np.ndarray, sr: int, ejaan: dict | None = None) -> tuple[list[dict], float]:
    """Jodohkan huruf naskah dengan huruf yang terdengar, lalu isi celahnya secara merata.

    Mengembalikan kata dan bagian huruf yang cocok (0-1). Salah dengar Whisper hanya menggeser waktu, tidak mengubah kata."""
    tampil = pecah(teks)["tampil"]
    ucap = [_ucap(k, ejaan or {}) or "a" for k in tampil]
    huruf = "".join(ucap)
    hd, waktu = "", []
    for w, a, b in dengar:
        u = _ucap(w, {})
        hd += u
        waktu += [(a + (b - a) * i / len(u), a + (b - a) * (i + 1) / len(u)) for i in range(len(u))]
    keras = np.flatnonzero(np.abs(x) > 0.02)
    awal, akhir = (keras[0] / sr, keras[-1] / sr) if len(keras) else (0.0, len(x) / sr)
    titik = {0: awal, len(huruf): akhir}
    cocok = 0
    for m in SequenceMatcher(None, huruf, hd, autojunk=False).get_matching_blocks():
        if m.size < 2 and len(huruf) > 3:
            continue
        cocok += m.size
        for i in range(m.size):
            titik.setdefault(m.a + i, waktu[m.b + i][0])
        if m.size:
            titik.setdefault(m.a + m.size, waktu[m.b + m.size - 1][1])
    k = sorted(titik)
    v = np.maximum.accumulate(np.clip([titik[i] for i in k], awal, akhir))
    di = np.interp(np.arange(len(huruf) + 1), k, v)
    hasil, i = [], 0
    for t, u in zip(tampil, ucap):
        a, b = float(di[i]), float(di[i + len(u)])
        # akhir kata jangan menempel ke kata berikutnya bila ada hening di antaranya
        j = i + len(u)
        if j - 1 in titik and j > i + 1:
            b = min(b, float(di[j - 1]) + max(0.05, (float(di[j - 1]) - a) / max(1, len(u) - 1) * 1.6))
        hasil.append({"teks": t, "mulai": round(a, 3), "selesai": round(max(b, a + 0.04), 3)})
        i = j
    return rapikan(hasil, x, sr), cocok / max(1, len(huruf))


def rapikan(kata: list[dict], x: np.ndarray, sr: int) -> list[dict]:
    """Geser awal kata setelah hening ke saat suara benar-benar mulai."""
    lompat = max(1, int(sr * 0.01))
    n = len(x) // lompat
    if n < 3:
        return kata
    e = np.sqrt((x[:n * lompat].reshape(n, lompat) ** 2).mean(1))
    batas = max(0.004, float(np.percentile(e, 90)) * 0.08)
    sunyi = e < batas
    # batas antar kata digeser ke lembah tenaga terdekat
    halus = np.convolve(e, np.ones(3) / 3, "same")
    for p, q in zip(kata, kata[1:]):
        j = int(q["mulai"] * 100)
        a, b = max(int(p["mulai"] * 100) + 4, j - 9), min(n - 1, j + 9, int(q["selesai"] * 100) - 4)
        if b > a + 2:
            m = a + int(np.argmin(halus[a:b] + 0.02 * np.abs(np.arange(a, b) - j) / 9 * halus.max()))
            if halus[m] < halus[min(j, n - 1)] * 0.6:
                if p["selesai"] > m / 100 - 0.06:
                    p["selesai"] = round(m / 100, 3)
                q["mulai"] = round(m / 100, 3)
    for k in kata:
        # hening panjang di dalam satu kata berarti jeda ikut terhitung: pilih sisi yang lebih panjang
        a, b = int(k["mulai"] * 100), min(n, int(k["selesai"] * 100))
        j = a
        while j < b:
            if not sunyi[j]:
                j += 1
                continue
            m = j
            while m < b and sunyi[m]:
                m += 1
            if m - j >= (8 if j - a > 3 else 2):
                if b - m >= j - a and b - m >= 3:
                    k["mulai"] = round(m / 100, 3)
                elif j - a >= 3:
                    k["selesai"] = round(j / 100, 3)
                    break
            j = m
    for a, b in zip(kata, kata[1:]):
        a["selesai"] = round(min(a["selesai"], max(b["mulai"], a["mulai"] + 0.02)), 3)
    return kata


def dari_karakter(teks: str, huruf: list[str], mulai: list[float], selesai: list[float]) -> list[dict]:
    """Rakit waktu kata dari waktu per karakter. Karakter penyedia harus sama dengan teks yang dikirim."""
    if "".join(huruf) != teks:
        m = SequenceMatcher(None, teks, "".join(huruf), autojunk=False).get_matching_blocks()
        peta = {b.a + i: b.b + i for b in m for i in range(b.size)}
    else:
        peta = {i: i for i in range(len(teks))}
    hasil, i = [], 0
    for k in pecah(teks)["tampil"]:
        a = re.compile(r"\s+".join(map(re.escape, k.split()))).search(teks, i)
        i = a.end()
        ada = [peta[j] for j in range(a.start(), a.end()) if j in peta and teks[j].isalnum()] or [peta[j] for j in range(a.start(), a.end()) if j in peta]
        if not ada:
            t = hasil[-1]["selesai"] if hasil else 0.0
            hasil.append({"teks": k, "mulai": t, "selesai": t + 0.05})
            continue
        hasil.append({"teks": k, "mulai": round(mulai[ada[0]], 3), "selesai": round(max(selesai[ada[-1]], mulai[ada[0]] + 0.04), 3)})
    return hasil
