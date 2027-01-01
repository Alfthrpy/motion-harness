"""Suara awan lewat Kenari (Gemini TTS dan ElevenLabs), berbayar per huruf. Kuncinya sama dengan kunci LLM."""
import io
import json
import time
import urllib.error
import urllib.request

import numpy as np

from ..environment import kunci
from .timing import selaraskan

HARGA = {"gemini": 450, "eleven-flash": 700, "eleven": 1400}  # rupiah per 1.000 huruf, daftar harga Kenari 2027-01-01
GEMINI = {"Puck": "laki-laki, ceria", "Charon": "laki-laki, tenang", "Fenrir": "laki-laki, bersemangat", "Orus": "laki-laki, tegas", "Algenib": "laki-laki, serak", "Kore": "perempuan, tegas", "Leda": "perempuan, muda", "Aoede": "perempuan, santai", "Sulafat": "perempuan, hangat", "Gacrux": "perempuan, tua", "Zephyr": "perempuan, cerah"}
ELEVEN = {n: "suara Indonesia ElevenLabs" for n in ("Putra", "Pratama", "Bian", "Bram", "Tri Nugraha", "Putri Maharani", "Arunika", "Cahaya", "Nilasari", "Dakocan", "Zan", "Zephlyn")}


class Kenari:
    nama, berbayar = "kenari", True
    kemampuan = {"waktu_kata": "whisper", "emosi": [], "bahasa": ["id"], "lokal": False}

    def __init__(self):
        self.model = kunci("KENARI_TTS_MODEL") or "gemini-3-8-flash-lite-tts"

    def versi(self) -> str:
        return self.model

    def suara(self) -> dict[str, str]:
        return dict(GEMINI if self.model.startswith("gemini") else ELEVEN)

    def _minta(self, teks: str, suara: str) -> bytes:
        from . import GalatSuara
        r = urllib.request.Request("https://kenari.id/v1/audio/speech", data=json.dumps({"model": self.model, "input": teks, "voice": suara, "response_format": "wav"}).encode(),
                                   headers={"Authorization": f"Bearer {kunci('LLM_API_KEY') or 'proksi'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
        for ke in range(3):
            try:
                with urllib.request.urlopen(r, timeout=120) as h:
                    return h.read()
            except urllib.error.HTTPError as e:
                if e.code == 402:
                    raise GalatSuara("kenari: saldo habis. TTS tidak termasuk paket; isi saldo di kenari.id, atau pakai dalang") from None
                if e.code in (429, 500, 502, 503) and ke < 2:
                    time.sleep(2 * (ke + 1))
                    continue
                raise GalatSuara(f"kenari: permintaan suara ditolak (HTTP {e.code})") from None
            except (urllib.error.URLError, TimeoutError):
                if ke == 2:
                    raise GalatSuara("kenari: tidak tersambung") from None

    def periksa(self) -> dict:
        harga = next(v for k, v in HARGA.items() if self.model.startswith(k))
        return {"siap": bool(kunci("LLM_API_KEY")), "pesan": f"model {self.model}, Rp{harga} per 1.000 huruf, memotong saldo (bukan paket)"}

    def buat(self, baris: list[dict]):
        import soundfile as sf
        from dalang.judge import Judge

        from . import SR, ubah_sr
        from .dalang_ import Dalang
        Dalang._juri = Dalang._juri or Judge()
        from .elevenlabs import _kembali, _pakai_ejaan
        for b in baris:  # satu per satu: yang sudah dibayar langsung tersimpan
            kirim, peta = _pakai_ejaan(b["teks"], b.get("ejaan") or {})
            x, sr = sf.read(io.BytesIO(self._minta(kirim, b["suara"])), dtype="float32", always_2d=True)
            x = ubah_sr(x.mean(1), sr)
            aktif = np.flatnonzero(np.abs(x) > 0.01)
            if len(aktif):
                x = x[max(0, aktif[0] - 1300):aktif[-1] + 3500]
            x = x * min(0.06 / max(1e-4, float(np.sqrt((x ** 2).mean()))), 0.98 / max(1e-4, float(np.abs(x).max())))
            d = Dalang._juri.transcribe_all([(x, SR)], Dalang._juri.model_dir)[0]
            kata, cocok = selaraskan(kirim, d, x, SR)
            yield x, SR, _kembali(kata, peta), [f"waktu kata kurang pasti ({cocok:.0%} huruf cocok)"] if cocok < 0.6 else []
