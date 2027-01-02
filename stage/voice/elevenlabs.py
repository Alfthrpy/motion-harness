"""ElevenLabs: the user only has to fill in ELEVENLABS_API_KEY in .env."""
import base64
import json
import os
import time
import urllib.error
import urllib.request

import numpy as np

from ..environment import env_key
from .timing import from_characters

BASE_URL = "https://api.elevenlabs.io"
SR = 24000
# lower stability = more expressive
STYLES = {"neutral": (0.5, 0.0), "calm": (0.65, 0.0), "relieved": (0.55, 0.1), "flat": (0.8, 0.0), "tired": (0.7, 0.0)}

# directions that v3 models act out; they are sent in front of the line and never spoken
TAGS = {"happy": "happy", "sad": "sad", "angry": "angry", "annoyed": "annoyed", "surprised": "surprised", "scared": "scared", "panicked": "panicked", "nervous": "nervous", "embarrassed": "embarrassed", "suspicious": "suspicious",
        "sarcastic": "sarcastic", "confused": "confused", "tired": "tired", "flat": "deadpan", "calm": "calm", "relieved": "relieved", "proud": "proud"}


class ElevenLabs:
    name, paid = "elevenlabs", True
    capabilities = {"word_timing": "provider", "emotion": "lewat kestabilan suara", "languages": ["id", "en", "lainnya"], "local": False}
    retry_pauses = (1.0, 3.0)

    def __init__(self):
        self.address = os.getenv("ELEVENLABS_URL", BASE_URL)
        self.model = os.getenv("ELEVENLABS_MODEL") or "eleven_multilingual_v2"

        self.acts = self.model.startswith(("eleven_v3", "eleven_v4"))

    def version(self) -> str:
        return self.model + ("+arahan" if self.acts else "")

    def _request(self, path: str, content: dict | None = None):
        from . import VoiceError
        k = env_key("ELEVENLABS_API_KEY")
        if not k:
            raise VoiceError("elevenlabs: kunci kosong. Salin .env.example menjadi .env lalu isi ELEVENLABS_API_KEY. Jangan kirim kuncinya lewat percakapan")
        for attempt in range(len(self.retry_pauses) + 1):
            r = urllib.request.Request(self.address + path, data=json.dumps(content).encode() if content else None, headers={"xi-api-key": k, "Content-Type": "application/json"})
            try:
                with urllib.request.urlopen(r, timeout=90) as h:
                    return json.load(h)
            except urllib.error.HTTPError as e:
                try:
                    d = json.load(e).get("detail", {})
                    status = d.get("status", "") if isinstance(d, dict) else ""
                except ValueError:
                    status = ""
                if e.code in (429, 500, 502, 503, 504) and attempt < len(self.retry_pauses):
                    time.sleep(self.retry_pauses[attempt])
                    continue
                message = {"quota_exceeded": "kuota habis. Tambah kuota di akun ElevenLabs atau pakai penyedia dalang", "missing_permissions": "kunci tidak punya izin text_to_speech atau voices_read. Buat kunci baru dengan izin itu",
                         "payment_required": "paket akun tidak mencakup ini. Paket gratis hanya boleh memakai suara bawaan, bukan suara dari library", "voice_not_found": "suara tidak ditemukan. Ambil daftar dengan: stage voice list elevenlabs"}.get(status) or {401: "kunci salah atau sudah dicabut. Periksa ELEVENLABS_API_KEY di .env", 402: "paket akun tidak mencakup permintaan ini", 404: "suara tidak ditemukan. Ambil daftar dengan: stage voice list elevenlabs", 422: "permintaan ditolak; periksa id suara dan model", 429: "terlalu banyak permintaan; coba lagi sebentar"}.get(e.code, f"galat {e.code}")
                raise VoiceError(f"elevenlabs: {message}") from None
            except (urllib.error.URLError, TimeoutError, ConnectionError):
                if attempt < len(self.retry_pauses):
                    time.sleep(self.retry_pauses[attempt])
                    continue
                raise VoiceError("elevenlabs: tidak bisa dihubungi. Periksa internet, lalu coba lagi") from None

    def check(self) -> dict:
        from . import VoiceError
        try:
            d = self._request("/v1/user/subscription")
        except VoiceError as e:
            if "tidak punya izin" in str(e):  # a key that may only speak is enough to work
                return {"ready": True, "characters_left": None, "message": "kunci diterima, tetapi sisa kuota tidak bisa dibaca karena kuncinya tidak punya izin user_read"}
            return {"ready": False, "message": str(e)}
        remaining = int(d.get("character_limit", 0)) - int(d.get("character_count", 0))
        return {"ready": remaining > 0, "characters_left": remaining, "plan_tier": d.get("tier", ""), "message": f"siap, sisa {remaining} karakter" if remaining > 0 else "elevenlabs: kuota habis. Tambah kuota atau pakai penyedia dalang"}

    def voices(self) -> dict[str, str]:
        d = self._request("/v1/voices")
        return {v["voice_id"]: ", ".join(filter(None, [v.get("name", ""), *(v.get("labels") or {}).values()])) for v in d.get("voices", [])}

    def create(self, lines: list[dict]):
        """Generator: each line is stored by the caller before the next one is sent."""
        for b in lines:
            text, replacements = b["text"], {}
            for original, spoken in (b.get("spelling") or {}).items():
                replacements[original] = spoken
            sent, mapping = _apply_spelling(text, replacements)
            stability, style = STYLES.get(b.get("emotion", "neutral"), (0.35, 0.35))
            tag = f"[{TAGS[b['emotion']]}] " if self.acts and b.get("emotion") in TAGS else ""
            content = {"text": tag + sent, **({"language_code": os.getenv("ELEVENLABS_LANGUAGE") or "id"} if self.acts else {}), "model_id": self.model, "voice_settings": {"stability": stability, "similarity_boost": 0.8, "style": style, "speed": {"slow": 0.88, "fast": 1.14}.get(b.get("tempo"), 1.0)}}
            d = self._request(f"/v1/text-to-speech/{b['voice']}/with-timestamps?output_format=pcm_{SR}", content)
            x = np.frombuffer(base64.b64decode(d["audio_base64"]), "<i2").astype(np.float32) / 32768
            a = d.get("alignment") or d.get("normalized_alignment")
            skip = len(tag) if "".join(a["characters"]).startswith(tag) else 0
            words = from_characters(sent, *(a[k][skip:] for k in ("characters", "character_start_times_seconds", "character_end_times_seconds")))
            rms = float(np.sqrt(np.mean(x[np.abs(x) > 0.01] ** 2))) if (np.abs(x) > 0.01).any() else 0
            if rms:
                x = np.clip(x * min(0.06 / rms, 0.98 / float(np.abs(x).max())), -1, 1)
            yield x, SR, _restore(words, mapping), ["penekanan kata tidak didukung elevenlabs, diabaikan"] if b.get("stress") else []


def _apply_spelling(text: str, spelling: dict) -> tuple[str, list[tuple[str, int]]]:
    """Replace spellings per word and remember how many replacement words stand for each script word."""
    from .timing import split, plain
    lowered = {plain(k): v for k, v in spelling.items()}
    output, mapping = [], []
    for k in split(text)["shown"]:
        g = lowered.get(plain(k))
        if g:
            tail = k[len(k.rstrip(".,?!…\"”")):]
            output.append(g + tail)
            mapping.append((k, len(g.split())))
        else:
            output.append(k)
            mapping.append((k, 1))
    return " ".join(output), mapping


def _restore(words: list[dict], mapping) -> list[dict]:
    result, i = [], 0
    for text, n in mapping:
        result.append({"text": text, "start": words[i]["start"], "end": words[i + n - 1]["end"]})
        i += n
    return result
