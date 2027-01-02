import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import pytest
from stage import voice as S
from stage.voice.elevenlabs import ElevenLabs

KEYS = "rahasia-uji-9f8e7d6c5b4a"


class Fake(BaseHTTPRequestHandler):
    mode, calls = "baik", []

    def log_message(self, *_):
        pass

    def _respond(self, code, d):
        b = json.dumps(d).encode()
        self.send_response(code)
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _reject(self):
        m = type(self).mode
        if self.headers["xi-api-key"] != KEYS or m == "salah":
            self._respond(401, {"detail": {"status": "invalid_api_key", "message": f"bad {self.headers['xi-api-key']}"}})
            return True
        return False

    def do_GET(self):
        if self._reject():
            return
        if self.path.endswith("subscription"):
            self._respond(200, {"character_limit": 1000, "character_count": 1000 if type(self).mode == "finished" else 10, "tier": "starter"})
        else:
            self._respond(200, {"voices": [{"voice_id": "v1", "name": "Ani", "labels": {"gender": "female"}}]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if self._reject():
            return
        type(self).calls.append(d["text"])
        if type(self).mode == "putus" and len(type(self).calls) > 1:
            return self._respond(401, {"detail": {"status": "quota_exceeded", "message": KEYS}})
        h = list(d["text"])
        x = (np.sin(np.arange(int(44100 * 0.06 * len(h))) * 0.05) * 9000).astype("<i2")
        self._respond(200, {"audio_base64": base64.b64encode(x.tobytes()).decode(), "alignment": {"characters": h, "character_start_times_seconds": [i * 0.06 for i in range(len(h))], "character_end_times_seconds": [(i + 1) * 0.06 for i in range(len(h))]}})


@pytest.fixture
def fake(monkeypatch, tmp_path):
    Fake.mode, Fake.calls = "baik", []
    s = HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("ELEVENLABS_URL", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setenv("ELEVENLABS_API_KEY", KEYS)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(ElevenLabs, "retry_pauses", (0.01,))
    monkeypatch.setattr(S, "CACHE", tmp_path)
    yield Fake
    s.shutdown()


B = [{"text": "Harganya Rp5.000, kata PLN.", "voice": "v1"}, {"text": "WiFi mati lagi?", "voice": "v1", "spelling": {"WiFi": "wai fai"}}]


def test_words_from_characters(fake):
    a, b = S.create("elevenlabs", B, report=lambda *_: None)
    assert [k["text"] for k in a[2]] == ["Harganya", "Rp5.000,", "kata", "PLN."]
    assert all(k["start"] < k["end"] for k in a[2]) and all(p["end"] <= q["start"] + 1e-6 for p, q in zip(a[2], a[2][1:]))
    assert [k["text"] for k in b[2]] == ["WiFi", "mati", "lagi?"]
    assert "wai fai" in fake.calls[1]


def test_cache_does_not_pay_twice(fake):
    S.create("elevenlabs", B, report=lambda *_: None)
    S.create("elevenlabs", B, report=lambda *_: None)
    assert len(fake.calls) == 2


def test_cost_limit_before_sending(fake):
    record = []
    with pytest.raises(S.VoiceError, match="melebihi batas 10"):
        S.create("elevenlabs", B, 10, record.append)
    assert fake.calls == [] and "karakter baru" in record[0]


def test_midway_failure_keeps_finished_lines_and_provider(fake):
    fake.mode = "putus"
    with pytest.raises(S.VoiceError, match="kuota habis"):
        S.create("elevenlabs", B, report=lambda *_: None)
    fake.mode, fake.calls = "baik", []
    S.create("elevenlabs", B, report=lambda *_: None)
    assert len(fake.calls) == 1


def test_check_tells_apart(fake, monkeypatch):
    assert S.provider("elevenlabs").check()["ready"]
    fake.mode = "finished"
    assert "kuota habis" in S.provider("elevenlabs").check()["message"]
    fake.mode = "salah"
    assert "kunci salah" in S.provider("elevenlabs").check()["message"]
    monkeypatch.setattr("stage.voice.elevenlabs.env_key", lambda _: "")
    assert "kunci kosong" in S.provider("elevenlabs").check()["message"]


def test_key_is_not_leaked(fake, tmp_path, capfd):
    output = []
    for m in ("baik", "salah", "putus", "finished"):
        fake.mode, fake.calls = m, []
        output.append(str(S.provider("elevenlabs").check()))
        try:
            S.create("elevenlabs", [{**B[0], "text": f"Baris {m} satu."}, {**B[0], "text": f"Baris {m} dua."}], report=output.append)
        except S.VoiceError as e:
            output.append(repr(e) + str(e.__context__) + str(e.__cause__))
    everything = "".join(map(str, output)) + "".join(capfd.readouterr()) + "".join(f.read_bytes().decode("latin1") for f in tmp_path.iterdir())
    assert KEYS not in everything


def test_dalang_is_always_plain(monkeypatch):
    """K-005 and K-019: dalang emotion and emphasis process the voice with a vocoder."""
    import inspect

    from stage.voice import dalang_
    source = inspect.getsource(dalang_)
    assert '"netral", ()' in source and "EMOSI" not in source


def test_kenari_out_of_balance_and_key_not_leaked(monkeypatch):
    import io
    import urllib.error
    import urllib.request

    from stage.voice import kenari
    monkeypatch.setenv("LLM_API_KEY", KEYS)

    def reject(r, timeout):
        raise urllib.error.HTTPError(r.full_url, 402, "x", {}, io.BytesIO(b"{}"))
    monkeypatch.setattr(urllib.request, "urlopen", reject)
    with pytest.raises(S.VoiceError, match="saldo habis") as e:
        kenari.Kenari()._request("halo", "Puck")
    assert KEYS not in str(e.value) + str(kenari.Kenari().check())


def test_acting_directions_are_sent_but_never_become_words(fake, monkeypatch):
    monkeypatch.setenv("ELEVENLABS_MODEL", "eleven_v3")
    line = {"text": "Aduh, Bu.", "voice": "v1", "emotion": "nervous"}
    (_, _, words, _), = ElevenLabs().create([line])
    assert Fake.calls == ["[nervous] Aduh, Bu."] and [w["text"] for w in words] == ["Aduh,", "Bu."]
    monkeypatch.setenv("ELEVENLABS_MODEL", "eleven_multilingual_v2")
    list(ElevenLabs().create([line]))
    assert Fake.calls[-1] == "Aduh, Bu."


def test_key_that_may_only_speak_is_still_ready(monkeypatch):
    p = ElevenLabs()

    def refused(path, content=None):
        raise S.VoiceError("elevenlabs: kunci tidak punya izin text_to_speech atau voices_read. Buat kunci baru dengan izin itu")
    monkeypatch.setattr(p, "_request", refused)
    assert p.check()["ready"] and p.check()["characters_left"] is None
