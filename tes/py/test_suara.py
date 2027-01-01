import base64
import json
import threading
from http.server import BaseHTTPRequestHandler, HTTPServer

import numpy as np
import pytest
from panggung import suara as S
from panggung.suara.elevenlabs import ElevenLabs

KUNCI = "rahasia-uji-9f8e7d6c5b4a"


class Palsu(BaseHTTPRequestHandler):
    mode, panggilan = "baik", []

    def log_message(self, *_):
        pass

    def _balas(self, kode, d):
        b = json.dumps(d).encode()
        self.send_response(kode)
        self.send_header("content-length", str(len(b)))
        self.end_headers()
        self.wfile.write(b)

    def _tolak(self):
        m = type(self).mode
        if self.headers["xi-api-key"] != KUNCI or m == "salah":
            self._balas(401, {"detail": {"status": "invalid_api_key", "message": f"bad {self.headers['xi-api-key']}"}})
            return True
        return False

    def do_GET(self):
        if self._tolak():
            return
        if self.path.endswith("subscription"):
            self._balas(200, {"character_limit": 1000, "character_count": 1000 if type(self).mode == "habis" else 10, "tier": "starter"})
        else:
            self._balas(200, {"voices": [{"voice_id": "v1", "name": "Ani", "labels": {"gender": "female"}}]})

    def do_POST(self):
        d = json.loads(self.rfile.read(int(self.headers["content-length"])))
        if self._tolak():
            return
        type(self).panggilan.append(d["text"])
        if type(self).mode == "putus" and len(type(self).panggilan) > 1:
            return self._balas(401, {"detail": {"status": "quota_exceeded", "message": KUNCI}})
        h = list(d["text"])
        x = (np.sin(np.arange(int(44100 * 0.06 * len(h))) * 0.05) * 9000).astype("<i2")
        self._balas(200, {"audio_base64": base64.b64encode(x.tobytes()).decode(), "alignment": {"characters": h, "character_start_times_seconds": [i * 0.06 for i in range(len(h))], "character_end_times_seconds": [(i + 1) * 0.06 for i in range(len(h))]}})


@pytest.fixture
def palsu(monkeypatch, tmp_path):
    Palsu.mode, Palsu.panggilan = "baik", []
    s = HTTPServer(("127.0.0.1", 0), Palsu)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    monkeypatch.setenv("ELEVENLABS_URL", f"http://127.0.0.1:{s.server_port}")
    monkeypatch.setenv("ELEVENLABS_API_KEY", KUNCI)
    monkeypatch.setenv("NO_PROXY", "127.0.0.1")
    monkeypatch.setattr(ElevenLabs, "jeda_ulang", (0.01,))
    monkeypatch.setattr(S, "CACHE", tmp_path)
    yield Palsu
    s.shutdown()


B = [{"teks": "Harganya Rp5.000, kata PLN.", "suara": "v1"}, {"teks": "WiFi mati lagi?", "suara": "v1", "ejaan": {"WiFi": "wai fai"}}]


def test_kata_dari_karakter(palsu):
    a, b = S.buat("elevenlabs", B, lapor=lambda *_: None)
    assert [k["teks"] for k in a[2]] == ["Harganya", "Rp5.000,", "kata", "PLN."]
    assert all(k["mulai"] < k["selesai"] for k in a[2]) and all(p["selesai"] <= q["mulai"] + 1e-6 for p, q in zip(a[2], a[2][1:]))
    assert [k["teks"] for k in b[2]] == ["WiFi", "mati", "lagi?"]
    assert "wai fai" in palsu.panggilan[1]


def test_cache_tidak_membayar_dua_kali(palsu):
    S.buat("elevenlabs", B, lapor=lambda *_: None)
    S.buat("elevenlabs", B, lapor=lambda *_: None)
    assert len(palsu.panggilan) == 2


def test_batas_biaya_sebelum_mengirim(palsu):
    catat = []
    with pytest.raises(S.GalatSuara, match="melebihi batas 10"):
        S.buat("elevenlabs", B, 10, catat.append)
    assert palsu.panggilan == [] and "karakter baru" in catat[0]


def test_gagal_di_tengah_menyimpan_yang_jadi_dan_tidak_pindah_penyedia(palsu):
    palsu.mode = "putus"
    with pytest.raises(S.GalatSuara, match="kuota habis"):
        S.buat("elevenlabs", B, lapor=lambda *_: None)
    palsu.mode, palsu.panggilan = "baik", []
    S.buat("elevenlabs", B, lapor=lambda *_: None)
    assert len(palsu.panggilan) == 1


def test_periksa_membedakan(palsu, monkeypatch):
    assert S.penyedia("elevenlabs").periksa()["siap"]
    palsu.mode = "habis"
    assert "kuota habis" in S.penyedia("elevenlabs").periksa()["pesan"]
    palsu.mode = "salah"
    assert "kunci salah" in S.penyedia("elevenlabs").periksa()["pesan"]
    monkeypatch.setattr("panggung.suara.elevenlabs.kunci", lambda _: "")
    assert "kunci kosong" in S.penyedia("elevenlabs").periksa()["pesan"]


def test_kunci_tidak_bocor(palsu, tmp_path, capfd):
    keluar = []
    for m in ("baik", "salah", "putus", "habis"):
        palsu.mode, palsu.panggilan = m, []
        keluar.append(str(S.penyedia("elevenlabs").periksa()))
        try:
            S.buat("elevenlabs", [{**B[0], "teks": f"Baris {m} satu."}, {**B[0], "teks": f"Baris {m} dua."}], lapor=keluar.append)
        except S.GalatSuara as e:
            keluar.append(repr(e) + str(e.__context__) + str(e.__cause__))
    semua = "".join(map(str, keluar)) + "".join(capfd.readouterr()) + "".join(f.read_bytes().decode("latin1") for f in tmp_path.iterdir())
    assert KUNCI not in semua


def test_dalang_selalu_polos(monkeypatch):
    """K-005 dan K-019: emosi dan penekanan dalang mengolah suara dengan vocoder."""
    import inspect

    from panggung.suara import dalang_
    sumber = inspect.getsource(dalang_)
    assert '"netral", ()' in sumber and "EMOSI" not in sumber


def test_kenari_saldo_habis_dan_kunci_tidak_bocor(monkeypatch):
    import io
    import urllib.error
    import urllib.request

    from panggung.suara import kenari
    monkeypatch.setenv("LLM_API_KEY", KUNCI)

    def tolak(r, timeout):
        raise urllib.error.HTTPError(r.full_url, 402, "x", {}, io.BytesIO(b"{}"))
    monkeypatch.setattr(urllib.request, "urlopen", tolak)
    with pytest.raises(S.GalatSuara, match="saldo habis") as e:
        kenari.Kenari()._minta("halo", "Puck")
    assert KUNCI not in str(e.value) + str(kenari.Kenari().periksa())
