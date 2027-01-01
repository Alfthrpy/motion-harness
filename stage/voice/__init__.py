"""Suara: penyedia bisa diganti, keluarannya selalu sama (SPEC-007).

Masukan satu baris: {teks, suara, emosi, tempo, ejaan, tekan}. Keluaran: (audio, sr, kata, peringatan),
dengan kata = [{"teks", "mulai", "selesai"}] dalam detik dan teks persis dari naskah.
"""
import hashlib
import json
from pathlib import Path

import numpy as np
import soundfile as sf

from ..environment import AKAR
from ..suggest import pilihan
from .timing import pecah

CACHE = AKAR / "out/cache-suara"
SR = 44100
PENYEDIA = ["dalang", "elevenlabs", "kenari"]


class GalatSuara(RuntimeError):
    """Pesannya aman ditampilkan: tidak pernah memuat kunci atau isi permintaan mentah."""


def penyedia(nama: str = "dalang"):
    if nama == "dalang":
        from .dalang_ import Dalang
        return Dalang()
    if nama == "elevenlabs":
        from .elevenlabs import ElevenLabs
        return ElevenLabs()
    if nama == "kenari":
        from .kenari import Kenari
        return Kenari()
    raise GalatSuara(f'penyedia suara "{nama}" tidak ada. {pilihan(nama, PENYEDIA)}')


def sidik(p, b: dict) -> str:
    isi = [p.nama, p.versi(), b["teks"], b["suara"], b.get("emosi", "netral"), b.get("tempo", "normal"), b.get("ejaan") or {}, b.get("tekan") or []]
    return hashlib.sha256(json.dumps(isi, ensure_ascii=False, sort_keys=True).encode()).hexdigest()[:24]


def _tersimpan(s: str):
    w, j = CACHE / f"{s}.wav", CACHE / f"{s}.json"
    if not (w.is_file() and j.is_file()):
        return None
    x, sr = sf.read(w, dtype="float32")
    d = json.loads(j.read_text("utf8"))
    return x, sr, d["kata"], d["peringatan"]


def rencana_biaya(p, baris: list[dict]) -> dict:
    """Berapa karakter yang benar-benar akan dikirim; baris di cache tidak dihitung."""
    baru = {sidik(p, b): len(b["teks"]) for b in baris if not _tersimpan(sidik(p, b))}
    return {"penyedia": p.nama, "berbayar": p.berbayar, "baris": len(baris), "baris_baru": len(baru), "karakter_baru": sum(baru.values())}


def buat(nama: str, baris: list[dict], batas_karakter: int = 2000, lapor=print) -> list[tuple]:
    """Buat semua baris. Yang sudah jadi disimpan segera, sehingga kegagalan di tengah tidak membuang hasil."""
    p = penyedia(nama)
    biaya = rencana_biaya(p, baris)
    if p.berbayar:
        lapor(f"{p.nama}: {biaya['karakter_baru']} karakter baru akan dikirim (batas {batas_karakter})")
        if biaya["karakter_baru"] > batas_karakter:
            raise GalatSuara(f"{biaya['karakter_baru']} karakter melebihi batas {batas_karakter} per video. Minta izin pemilik, lalu naikkan suara.batas_karakter di arahan")
    CACHE.mkdir(parents=True, exist_ok=True)
    kurang, lihat = [], set()
    for b in baris:
        s = sidik(p, b)
        if s not in lihat and not _tersimpan(s):
            kurang.append((s, b))
            lihat.add(s)
    for (s, b), (x, sr, kata, peringatan) in zip(kurang, p.buat([b for _, b in kurang])):
        if [k["teks"] for k in kata] != pecah(b["teks"])["tampil"]:
            raise GalatSuara(f"{p.nama}: kata yang kembali tidak sama dengan naskah")
        sf.write(CACHE / f"{s}.wav", x, sr, subtype="PCM_16")
        (CACHE / f"{s}.json").write_text(json.dumps({"kata": kata, "peringatan": peringatan}, ensure_ascii=False), "utf8")
    return [_tersimpan(sidik(p, b)) for b in baris]


def ubah_sr(x: np.ndarray, dari: int, ke: int = SR) -> np.ndarray:
    if dari == ke or not len(x):
        return x.astype(np.float32)
    n = round(len(x) * ke / dari)
    F = np.fft.rfft(x)
    G = np.zeros(n // 2 + 1, complex)
    m = min(len(F), len(G))
    G[:m] = F[:m]
    return (np.fft.irfft(G, n) * (n / len(x))).astype(np.float32)
