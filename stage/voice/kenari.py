"""Cloud voices through Kenari (Gemini TTS and ElevenLabs), paid per character. The key is the same as the LLM key."""
import io
import json
import time
import urllib.error
import urllib.request

import numpy as np

from ..environment import env_key
from .timing import align

PRICES = {"gemini": 450, "eleven-flash": 700, "eleven": 1400}  # rupiah per 1,000 characters, Kenari price list 2027-01-01
GEMINI = {"Puck": "laki-laki, ceria", "Charon": "laki-laki, tenang", "Fenrir": "laki-laki, bersemangat", "Orus": "laki-laki, tegas", "Algenib": "laki-laki, serak", "Kore": "perempuan, tegas", "Leda": "perempuan, muda", "Aoede": "perempuan, santai", "Sulafat": "perempuan, hangat", "Gacrux": "perempuan, tua", "Zephyr": "perempuan, cerah"}
ELEVEN = {n: "suara Indonesia ElevenLabs" for n in ("Putra", "Pratama", "Bian", "Bram", "Tri Nugraha", "Putri Maharani", "Arunika", "Cahaya", "Nilasari", "Dakocan", "Zan", "Zephlyn")}


class Kenari:
    name, paid = "kenari", True
    capabilities = {"word_timing": "whisper", "emotion": [], "languages": ["id"], "local": False}

    def __init__(self):
        self.model = env_key("KENARI_TTS_MODEL") or "gemini-3-8-flash-lite-tts"

    def version(self) -> str:
        return self.model

    def voices(self) -> dict[str, str]:
        return dict(GEMINI if self.model.startswith("gemini") else ELEVEN)

    def _request(self, text: str, voice: str) -> bytes:
        from . import VoiceError
        r = urllib.request.Request("https://kenari.id/v1/audio/speech", data=json.dumps({"model": self.model, "input": text, "voice": voice, "response_format": "wav"}).encode(),
                                   headers={"Authorization": f"Bearer {env_key('LLM_API_KEY') or 'proksi'}", "Content-Type": "application/json", "User-Agent": "motion-harness"})
        for attempt in range(3):
            try:
                with urllib.request.urlopen(r, timeout=120) as h:
                    return h.read()
            except urllib.error.HTTPError as e:
                if e.code == 402:
                    raise VoiceError("kenari: saldo habis. TTS tidak termasuk paket; isi saldo di kenari.id, atau pakai dalang") from None
                if e.code in (429, 500, 502, 503) and attempt < 2:
                    time.sleep(2 * (attempt + 1))
                    continue
                raise VoiceError(f"kenari: permintaan suara ditolak (HTTP {e.code})") from None
            except (urllib.error.URLError, TimeoutError):
                if attempt == 2:
                    raise VoiceError("kenari: tidak tersambung") from None

    def check(self) -> dict:
        price = next(v for k, v in PRICES.items() if self.model.startswith(k))
        return {"ready": bool(env_key("LLM_API_KEY")), "message": f"model {self.model}, Rp{price} per 1.000 huruf, memotong saldo (bukan paket)"}

    def create(self, lines: list[dict]):
        import soundfile as sf
        from dalang.judge import Judge

        from . import SR, resample
        from .dalang_ import Dalang
        Dalang._judge = Dalang._judge or Judge()
        from .elevenlabs import _restore, _apply_spelling
        for b in lines:  # one at a time: what has been paid for is stored right away
            sent, mapping = _apply_spelling(b["text"], b.get("spelling") or {})
            x, sr = sf.read(io.BytesIO(self._request(sent, b["voice"])), dtype="float32", always_2d=True)
            x = resample(x.mean(1), sr)
            active = np.flatnonzero(np.abs(x) > 0.01)
            if len(active):
                x = x[max(0, active[0] - 1300):active[-1] + 3500]
            x = x * min(0.06 / max(1e-4, float(np.sqrt((x ** 2).mean()))), 0.98 / max(1e-4, float(np.abs(x).max())))
            d = Dalang._judge.transcribe_all([(x, SR)], Dalang._judge.model_dir)[0]
            words, matched = align(sent, d, x, SR)
            yield x, SR, _restore(words, mapping), [f"waktu kata kurang pasti ({matched:.0%} huruf cocok)"] if matched < 0.6 else []
