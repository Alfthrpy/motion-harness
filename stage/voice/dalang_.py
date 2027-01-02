"""Default provider: dalang, local and free."""
import os

from ..environment import MODEL
from .timing import align

# dalang reads the model location on import, so this must come first
os.environ.setdefault("DALANG_MODEL_DIR", str(MODEL / "supertonic-3"))
os.environ.setdefault("DALANG_STT_DIR", str(MODEL / "whisper-base"))
os.environ.setdefault("DALANG_STT2_DIR", str(MODEL / "whisper-small"))
os.environ.setdefault("DALANG_STEPS", "16")



class Dalang:
    name, paid = "dalang", False
    capabilities = {"word_timing": "whisper", "emotion": [], "languages": ["id"], "local": True}
    _engine = _judge = None

    def version(self) -> str:
        return "supertonic-3/polos-16"

    def voices(self) -> dict[str, str]:
        from dalang.engine import VOICES
        return dict(VOICES)

    def check(self) -> dict:
        found = (MODEL / "supertonic-3").is_dir() and (MODEL / "whisper-base/model.bin").is_file()
        return {"ready": found, "message": "siap, gratis, berjalan di komputer ini" if found else "model belum diunduh. Jalankan: uv run stage download-models"}

    def create(self, lines: list[dict]):
        if not lines:
            return []
        if not self.check()["ready"]:
            from . import VoiceError
            raise VoiceError("dalang: " + self.check()["message"])
        from dalang.engine import Supertonic
        from dalang.judge import Judge
        from dalang.render import best_versions
        from dalang.script import PACES, Spoken
        Dalang._engine = Dalang._engine or Supertonic()
        Dalang._judge = Dalang._judge or Judge()
        # No dalang emotion or emphasis: both reprocess the voice with a vocoder and sound broken (K-005, K-019).
        spoken = [Spoken(b["text"], b["voice"], PACES.get(b.get("tempo"), PACES["normal"]), 0, b.get("spelling") or {}, i, "netral", ()) for i, b in enumerate(lines)]
        result = best_versions(self._engine, spoken, "F1", self._judge, 3)
        for b, h in zip(lines, result):
            if isinstance(h, Exception):
                from . import VoiceError
                raise VoiceError(f'dalang gagal membuat "{b["text"][:40]}": {h}')
        sr = self._engine.sample_rate
        heard = self._judge.transcribe_all([(h[0], sr) for h in result], self._judge.model_dir)
        done = []
        for b, (x, problems, notes), d in zip(lines, result, heard):
            words, matched = align(b["text"], d, x, sr, b.get("spelling"))
            p = [*problems, *notes] + ([f"waktu kata kurang pasti ({matched:.0%} huruf cocok)"] if matched < 0.6 else [])
            done.append((x, sr, words, p))
        return done
