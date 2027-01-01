"""Penyedia bawaan: dalang, lokal dan gratis."""
import os

from ..lingkungan import MODEL
from .waktu import selaraskan

# dalang membaca letak model saat diimpor, jadi ini harus lebih dulu
os.environ.setdefault("DALANG_MODEL_DIR", str(MODEL / "supertonic-3"))
os.environ.setdefault("DALANG_STT_DIR", str(MODEL / "whisper-base"))
os.environ.setdefault("DALANG_STT2_DIR", str(MODEL / "whisper-small"))

EMOSI = {"kaget": "panik", "panik": "panik", "takut": "takut", "khawatir": "takut", "gugup": "takut", "senang": "senang", "semangat": "senang", "bangga": "senang", "sedih": "sedih", "kecewa": "sedih", "malu": "tenang",
         "marah": "marah", "kesal": "marah", "lega": "tenang", "datar": "tenang", "lelah": "tenang", "tenang": "tenang", "netral": "netral"}


class Dalang:
    nama, berbayar = "dalang", False
    kemampuan = {"waktu_kata": "whisper", "emosi": sorted(set(EMOSI.values())), "bahasa": ["id"], "lokal": True}
    _mesin = _juri = None

    def versi(self) -> str:
        return "supertonic-3/a5"

    def suara(self) -> dict[str, str]:
        from dalang.engine import VOICES
        return dict(VOICES)

    def periksa(self) -> dict:
        ada = (MODEL / "supertonic-3").is_dir() and (MODEL / "whisper-base/model.bin").is_file()
        return {"siap": ada, "pesan": "siap, gratis, berjalan di komputer ini" if ada else "model belum diunduh. Jalankan: uv run panggung unduh-model"}

    def buat(self, baris: list[dict]):
        if not baris:
            return []
        if not self.periksa()["siap"]:
            from . import GalatSuara
            raise GalatSuara("dalang: " + self.periksa()["pesan"])
        from dalang.engine import Supertonic
        from dalang.judge import Judge
        from dalang.render import best_versions
        from dalang.script import PACES, Spoken
        Dalang._mesin = Dalang._mesin or Supertonic()
        Dalang._juri = Dalang._juri or Judge()
        ucap = [Spoken(b["teks"], b["suara"], PACES.get(b.get("tempo"), PACES["normal"]), 0, b.get("ejaan") or {}, i, EMOSI.get(b.get("emosi", "netral"), "netral"), tuple((b.get("tekan") or [])[:2])) for i, b in enumerate(baris)]
        hasil = best_versions(self._mesin, ucap, "F1", self._juri, 3)
        for b, h in zip(baris, hasil):
            if isinstance(h, Exception):
                from . import GalatSuara
                raise GalatSuara(f'dalang gagal membuat "{b["teks"][:40]}": {h}')
        sr = self._mesin.sample_rate
        dengar = self._juri.transcribe_all([(h[0], sr) for h in hasil], self._juri.model_dir)
        jadi = []
        for b, (x, masalah, catatan), d in zip(baris, hasil, dengar):
            kata, cocok = selaraskan(b["teks"], d, x, sr, b.get("ejaan"))
            p = [*masalah, *catatan] + ([f"waktu kata kurang pasti ({cocok:.0%} huruf cocok)"] if cocok < 0.6 else [])
            jadi.append((x, sr, kata, p))
        return jadi
