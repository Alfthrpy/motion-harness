"""ElevenLabs: pengguna cukup mengisi ELEVENLABS_API_KEY di .env."""
import base64
import json
import os
import time
import urllib.error
import urllib.request

import numpy as np

from ..lingkungan import kunci
from .waktu import dari_karakter

ALAMAT = "https://api.elevenlabs.io"
SR = 24000
# kestabilan rendah = lebih ekspresif
GAYA = {"netral": (0.5, 0.0), "tenang": (0.65, 0.0), "lega": (0.55, 0.1), "datar": (0.8, 0.0), "lelah": (0.7, 0.0)}


class ElevenLabs:
    nama, berbayar = "elevenlabs", True
    kemampuan = {"waktu_kata": "penyedia", "emosi": "lewat kestabilan suara", "bahasa": ["id", "en", "lainnya"], "lokal": False}
    jeda_ulang = (1.0, 3.0)

    def __init__(self):
        self.alamat = os.getenv("ELEVENLABS_URL", ALAMAT)
        self.model = os.getenv("ELEVENLABS_MODEL") or "eleven_multilingual_v2"

    def versi(self) -> str:
        return self.model

    def _minta(self, jalur: str, isi: dict | None = None):
        from . import GalatSuara
        k = kunci("ELEVENLABS_API_KEY")
        if not k:
            raise GalatSuara("elevenlabs: kunci kosong. Salin .env.example menjadi .env lalu isi ELEVENLABS_API_KEY. Jangan kirim kuncinya lewat percakapan")
        for ke in range(len(self.jeda_ulang) + 1):
            r = urllib.request.Request(self.alamat + jalur, data=json.dumps(isi).encode() if isi else None, headers={"xi-api-key": k, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(r, timeout=90) as h:
                    return json.load(h)
            except urllib.error.HTTPError as e:
                try:
                    d = json.load(e).get("detail", {})
                    status = d.get("status", "") if isinstance(d, dict) else ""
                except ValueError:
                    status = ""
                if e.code in (429, 500, 502, 503, 504) and ke < len(self.jeda_ulang):
                    time.sleep(self.jeda_ulang[ke])
                    continue
                pesan = {"quota_exceeded": "kuota habis. Tambah kuota di akun ElevenLabs atau pakai penyedia dalang", "missing_permissions": "kunci tidak punya izin text_to_speech atau voices_read. Buat kunci baru dengan izin itu",
                         "voice_not_found": "suara tidak ditemukan. Ambil daftar dengan: panggung suara daftar elevenlabs"}.get(status) or {401: "kunci salah atau sudah dicabut. Periksa ELEVENLABS_API_KEY di .env", 402: "paket akun tidak mencakup permintaan ini", 404: "suara tidak ditemukan. Ambil daftar dengan: panggung suara daftar elevenlabs", 422: "permintaan ditolak; periksa id suara dan model", 429: "terlalu banyak permintaan; coba lagi sebentar"}.get(e.code, f"galat {e.code}")
                raise GalatSuara(f"elevenlabs: {pesan}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if ke < len(self.jeda_ulang):
                    time.sleep(self.jeda_ulang[ke])
                    continue
                raise GalatSuara("elevenlabs: tidak bisa dihubungi. Periksa internet, lalu coba lagi") from None

    def periksa(self) -> dict:
        from . import GalatSuara
        try:
            d = self._minta("/v1/user/subscription")
        except GalatSuara as e:
            return {"siap": False, "pesan": str(e)}
        sisa = int(d.get("character_limit", 0)) - int(d.get("character_count", 0))
        return {"siap": sisa > 0, "sisa_karakter": sisa, "paket": d.get("tier", ""), "pesan": f"siap, sisa {sisa} karakter" if sisa > 0 else "elevenlabs: kuota habis. Tambah kuota atau pakai penyedia dalang"}

    def suara(self) -> dict[str, str]:
        d = self._minta("/v1/voices")
        return {v["voice_id"]: ", ".join(filter(None, [v.get("name", ""), *(v.get("labels") or {}).values()])) for v in d.get("voices", [])}

    def buat(self, baris: list[dict]):
        """Generator: setiap baris disimpan pemanggil sebelum baris berikutnya dikirim."""
        for b in baris:
            teks, balik = b["teks"], {}
            for asal, ucap in (b.get("ejaan") or {}).items():
                balik[asal] = ucap
            kirim, peta = _pakai_ejaan(teks, balik)
            stabil, gaya = GAYA.get(b.get("emosi", "netral"), (0.35, 0.35))
            isi = {"text": kirim, "model_id": self.model, "voice_settings": {"stability": stabil, "similarity_boost": 0.8, "style": gaya, "speed": {"lambat": 0.88, "cepat": 1.14}.get(b.get("tempo"), 1.0)}}
            d = self._minta(f"/v1/text-to-speech/{b['suara']}/with-timestamps?output_format=pcm_{SR}", isi)
            x = np.frombuffer(base64.b64decode(d["audio_base64"]), "<i2").astype(np.float32) / 32768
            a = d.get("alignment") or d.get("normalized_alignment")
            kata = dari_karakter(kirim, a["characters"], a["character_start_times_seconds"], a["character_end_times_seconds"])
            rms = float(np.sqrt(np.mean(x[np.abs(x) > 0.01] ** 2))) if (np.abs(x) > 0.01).any() else 0
            if rms:
                x = np.clip(x * min(0.06 / rms, 0.98 / float(np.abs(x).max())), -1, 1)
            yield x, SR, _kembali(kata, peta), ["penekanan kata tidak didukung elevenlabs, diabaikan"] if b.get("tekan") else []


def _pakai_ejaan(teks: str, ejaan: dict) -> tuple[str, list[tuple[str, int]]]:
    """Ganti ejaan per kata dan ingat berapa kata pengganti yang mewakili tiap kata naskah."""
    from .waktu import pecah, polos
    kecil = {polos(k): v for k, v in ejaan.items()}
    keluar, peta = [], []
    for k in pecah(teks)["tampil"]:
        g = kecil.get(polos(k))
        if g:
            ekor = k[len(k.rstrip(".,?!…\"”")):]
            keluar.append(g + ekor)
            peta.append((k, len(g.split())))
        else:
            keluar.append(k)
            peta.append((k, 1))
    return " ".join(keluar), peta


def _kembali(kata: list[dict], peta) -> list[dict]:
    hasil, i = [], 0
    for teks, n in peta:
        hasil.append({"teks": teks, "mulai": kata[i]["mulai"], "selesai": kata[i + n - 1]["selesai"]})
        i += n
    return hasil
