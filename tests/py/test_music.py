"""Songs and their player. Whether they sound good is for human ears; this only guards what is certainly wrong."""
import json

import numpy as np
import pytest
from stage.direction import check, compile_plan
from stage.sound import _mix_music
from stage.songs import SONGS, MOODS
from stage.environment import ROOT
from stage.music import SR, _index, chord, play, melody, build_music, segments


@pytest.mark.parametrize("name", SONGS)
def test_songs_are_written_correctly(name):
    G = SONGS[name]
    tap, I = G.get("ketuk", 4), _index()
    for part, (A, M) in G["bagian"].items():
        A, M = A.split(), melody(M)
        assert len(A) == len(M) == (2 if part == "akhir" else 8), part
        instrument = G.get("alat_B", G["alat"]) if part == "B" else G["alat"]
        low, height = I[instrument][0][0], max(x[0] for x in I[instrument])
        low = min(x[0] for x in I[instrument])
        for i, (a, b) in enumerate(zip(A, M)):
            assert sum(d for *_, d in b) == tap, f"{part} birama {i + 1}: {sum(d for *_, d in b)} ketukan"
            root, intervals = chord(a)
            for q, n, d in b:
                if n is None:
                    continue
                assert low - 3 <= n <= height + 3, f"{part} birama {i + 1}: nada {n} di luar jangkauan {instrument}"
                if d >= 2:
                    assert (n - root) % 12 in {*intervals, 9, 10, 11, 2}, f"{part} birama {i + 1}: nada panjang {n} bentrok dengan {a}"
    for instrument, _, pattern, *_ in G["iring"]:
        assert instrument in I and len(pattern) == tap * 2


def test_every_mood_has_two_songs():
    assert all(sum(v["suasana"] == s for v in SONGS.values()) >= 2 for s in MOODS)


@pytest.mark.parametrize("name", ["akal_bulus", "surat_lama"])
@pytest.mark.parametrize("duration", [2.5, 7.3, 31.7])
def test_ends_and_stops_on_time(name, duration):
    x, i = play(name, duration, True, 1)
    assert 0.8 < i["tempo"] / SONGS[name]["tempo"] < 1.25
    loudness = lambda a, b: np.sqrt(np.mean(x[int(a * SR):int(b * SR)] ** 2))
    assert loudness(duration - 0.3, duration) < 0.6 * loudness(0, duration), "penutup harus meredup"
    y, _ = play(name, duration, False, 1)
    assert np.abs(y[int((duration + 0.3) * SR):]).max() == 0, "henti berarti hening"
    assert np.array_equal(x, play(name, duration, True, 1)[0]), "hasilnya harus sama setiap kali"


def test_command_on_a_word():
    R = {"id": "x", "durasi": 20.0, "musik": [{"t": 0, "lagu": "lucu"}, {"t": 6.0, "lakukan": "henti"}, {"t": 8.5, "lakukan": "masuk"}, {"t": 12.0, "lagu": "haru"}, {"t": 15, "lakukan": "turun"}]}
    L = segments(R)
    assert [(p["dari"], p["sampai"], p["penutup"]) for p in L] == [(0, 6, False), (8.5, 12, True), (12, 20, True)]
    assert L[0]["lagu"] == L[1]["lagu"] != L[2]["lagu"] and SONGS[L[2]["lagu"]]["suasana"] == "haru"
    x, _ = build_music(R)
    assert np.abs(x[int(6.4 * SR):int(8.4 * SR)]).max() == 0 and np.abs(x[int(8.5 * SR):int(9.2 * SR)]).max() > 0.02


def _story():
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    return {**A, "id": "uji-musik"}


def _voice(A):
    """Fake voice: 0.3 seconds per word."""
    H = {}
    for i, s in enumerate(A["adegan"]):
        for j, b in enumerate(s["baris"]):
            if b.get("teks"):
                K = [{"teks": k, "mulai": n * 0.3, "selesai": n * 0.3 + 0.28} for n, k in enumerate(b["teks"].split())]
                H[i, j] = (np.full(int(len(K) * 0.3 * 24000), 0.1, np.float32), 24000, K, [])
    return H


def test_music_direction_per_word_and_per_scene():
    A = _story()
    j = next(j for j, b in enumerate(A["adegan"][0]["baris"]) if len(b.get("teks", "").split()) > 2)
    b = A["adegan"][0]["baris"][j]
    words = b["teks"].split()[-1]
    b["musik"] = [{"lakukan": "henti", "sebelum_kata": words}, {"lakukan": "masuk", "lagu": "haru", "sesudah_kata": words}]
    assert check(A) == []
    R = compile_plan(A, _voice(A))
    k = next(x for x in R["baris"] if x["di"] == f"adegan[0].baris[{j}]")["kata"][-1]
    assert abs(R["musik"][1]["t"] - (k["mulai"] - 0.4)) < 0.01 and abs(R["musik"][2]["t"] - (k["selesai"] + 0.04)) < 0.01
    A["adegan"][0]["musik"] = "tanpa"
    assert segments(compile_plan(A, _voice(A)))[0]["dari"] > 1, "musik adegan menggantikan musik video"


def test_wrong_music_direction_is_reported():
    A = _story()
    A["adegan"][0]["musik"] = "jazz"
    b = next(b for b in A["adegan"][0]["baris"] if b.get("teks"))
    b["musik"] = [{"lakukan": "stop"}, {"lakukan": "masuk", "lagu": "x", "pada_kata": "zzz"}]
    g = "\n".join(check(A))
    for x in ("adegan[0].musik", ".lakukan", ".lagu", "zzz"):
        assert x in g
    b["musik"] = "lucu"
    assert "daftar perintah" in "\n".join(check(A))


def test_music_ducks_smoothly_during_speech():
    t = np.arange(SR * 12) / SR
    speech = np.where(((t > 4) & (t < 5.5)) | ((t > 6) & (t < 8)), np.sin(2 * np.pi * 200 * t) * 0.2, 0)
    m, gap = _mix_music(np.stack([np.sin(2 * np.pi * 1000 * t)] * 2, 1) * 0.14, speech)
    loudness = lambda a: float(np.sqrt(np.mean(m[int(a * SR):int((a + 0.1) * SR)] ** 2)))
    assert loudness(5) < 0.4 * loudness(1) and abs(loudness(5.7) / loudness(5) - 1) < 0.05, "jeda pendek tidak memompa"
    assert loudness(11) > 0.95 * loudness(1) and gap < -15
    U = np.array([loudness(a) for a in np.arange(0.5, 11, 0.1)])
    assert np.abs(np.diff(20 * np.log10(U))).max() < 5, "tidak ada lompatan"


def test_owner_music(tmp_path, monkeypatch):
    import soundfile as sf
    from stage import music as M
    monkeypatch.setattr(M, "OWN_DIR", tmp_path)
    sf.write(tmp_path / "laguku.wav", np.sin(np.arange(SR * 5) / 20) * 0.3, SR)
    assert "sendiri/laguku" in M.music_names()
    x, L = M.build_music({"id": "x", "durasi": 12.0, "musik": [{"t": 0, "lagu": "sendiri/laguku"}]})
    assert np.sqrt(np.mean(x[9 * SR:10 * SR] ** 2)) > 0.05, "lagu pendek diulang"
