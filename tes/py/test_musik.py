"""Lagu dan pemutarnya. Enak atau tidak tetap dinilai telinga manusia; yang dijaga di sini hanya yang pasti salah."""
import json

import numpy as np
import pytest
from panggung.arahan import periksa, susun
from panggung.bunyi import _campur_musik
from panggung.lagu import LAGU, SUASANA
from panggung.lingkungan import AKAR
from panggung.musik import SR, _indeks, akor, mainkan, melodi, musik, potongan


@pytest.mark.parametrize("nama", LAGU)
def test_lagu_ditulis_benar(nama):
    G = LAGU[nama]
    ketuk, I = G.get("ketuk", 4), _indeks()
    for bag, (A, M) in G["bagian"].items():
        A, M = A.split(), melodi(M)
        assert len(A) == len(M) == (2 if bag == "akhir" else 8), bag
        alat = G.get("alat_B", G["alat"]) if bag == "B" else G["alat"]
        rendah, tinggi = I[alat][0][0], max(x[0] for x in I[alat])
        rendah = min(x[0] for x in I[alat])
        for i, (a, b) in enumerate(zip(A, M)):
            assert sum(d for *_, d in b) == ketuk, f"{bag} birama {i + 1}: {sum(d for *_, d in b)} ketukan"
            dasar, selang = akor(a)
            for q, n, d in b:
                if n is None:
                    continue
                assert rendah - 3 <= n <= tinggi + 3, f"{bag} birama {i + 1}: nada {n} di luar jangkauan {alat}"
                if d >= 2:
                    assert (n - dasar) % 12 in {*selang, 9, 10, 11, 2}, f"{bag} birama {i + 1}: nada panjang {n} bentrok dengan {a}"
    for alat, _, pola, *_ in G["iring"]:
        assert alat in I and len(pola) == ketuk * 2


def test_tiap_suasana_punya_dua_lagu():
    assert all(sum(v["suasana"] == s for v in LAGU.values()) >= 2 for s in SUASANA)


@pytest.mark.parametrize("nama", ["akal_bulus", "surat_lama"])
@pytest.mark.parametrize("lama", [2.5, 7.3, 31.7])
def test_ditutup_dan_berhenti_tepat(nama, lama):
    x, i = mainkan(nama, lama, True, 1)
    assert 0.8 < i["tempo"] / LAGU[nama]["tempo"] < 1.25
    keras = lambda a, b: np.sqrt(np.mean(x[int(a * SR):int(b * SR)] ** 2))
    assert keras(lama - 0.3, lama) < 0.6 * keras(0, lama), "penutup harus meredup"
    y, _ = mainkan(nama, lama, False, 1)
    assert np.abs(y[int((lama + 0.3) * SR):]).max() == 0, "henti berarti hening"
    assert np.array_equal(x, mainkan(nama, lama, True, 1)[0]), "hasilnya harus sama setiap kali"


def test_perintah_di_kata():
    R = {"id": "x", "durasi": 20.0, "musik": [{"t": 0, "lagu": "lucu"}, {"t": 6.0, "lakukan": "henti"}, {"t": 8.5, "lakukan": "masuk"}, {"t": 12.0, "lagu": "haru"}, {"t": 15, "lakukan": "turun"}]}
    L = potongan(R)
    assert [(p["dari"], p["sampai"], p["penutup"]) for p in L] == [(0, 6, False), (8.5, 12, True), (12, 20, True)]
    assert L[0]["lagu"] == L[1]["lagu"] != L[2]["lagu"] and LAGU[L[2]["lagu"]]["suasana"] == "haru"
    x, _ = musik(R)
    assert np.abs(x[int(6.4 * SR):int(8.4 * SR)]).max() == 0 and np.abs(x[int(8.5 * SR):int(9.2 * SR)]).max() > 0.02


def _cerita():
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))
    return {**A, "id": "uji-musik"}


def _suara(A):
    """Suara palsu: tiap kata 0,3 detik."""
    H = {}
    for i, s in enumerate(A["adegan"]):
        for j, b in enumerate(s["baris"]):
            if b.get("teks"):
                K = [{"teks": k, "mulai": n * 0.3, "selesai": n * 0.3 + 0.28} for n, k in enumerate(b["teks"].split())]
                H[i, j] = (np.full(int(len(K) * 0.3 * 24000), 0.1, np.float32), 24000, K, [])
    return H


def test_arahan_musik_per_kata_dan_per_adegan():
    A = _cerita()
    j = next(j for j, b in enumerate(A["adegan"][0]["baris"]) if len(b.get("teks", "").split()) > 2)
    b = A["adegan"][0]["baris"][j]
    kata = b["teks"].split()[-1]
    b["musik"] = [{"lakukan": "henti", "sebelum_kata": kata}, {"lakukan": "masuk", "lagu": "haru", "sesudah_kata": kata}]
    assert periksa(A) == []
    R = susun(A, _suara(A))
    k = next(x for x in R["baris"] if x["di"] == f"adegan[0].baris[{j}]")["kata"][-1]
    assert abs(R["musik"][1]["t"] - (k["mulai"] - 0.4)) < 0.01 and abs(R["musik"][2]["t"] - (k["selesai"] + 0.04)) < 0.01
    A["adegan"][0]["musik"] = "tanpa"
    assert potongan(susun(A, _suara(A)))[0]["dari"] > 1, "musik adegan menggantikan musik video"


def test_arahan_musik_salah_diberi_tahu():
    A = _cerita()
    A["adegan"][0]["musik"] = "jazz"
    b = next(b for b in A["adegan"][0]["baris"] if b.get("teks"))
    b["musik"] = [{"lakukan": "stop"}, {"lakukan": "masuk", "lagu": "x", "pada_kata": "zzz"}]
    g = "\n".join(periksa(A))
    for x in ("adegan[0].musik", ".lakukan", ".lagu", "zzz"):
        assert x in g
    b["musik"] = "lucu"
    assert "daftar perintah" in "\n".join(periksa(A))


def test_musik_turun_halus_saat_bicara():
    t = np.arange(SR * 12) / SR
    bicara = np.where(((t > 4) & (t < 5.5)) | ((t > 6) & (t < 8)), np.sin(2 * np.pi * 200 * t) * 0.2, 0)
    m, jarak = _campur_musik(np.stack([np.sin(2 * np.pi * 1000 * t)] * 2, 1) * 0.14, bicara)
    keras = lambda a: float(np.sqrt(np.mean(m[int(a * SR):int((a + 0.1) * SR)] ** 2)))
    assert keras(5) < 0.4 * keras(1) and abs(keras(5.7) / keras(5) - 1) < 0.05, "jeda pendek tidak memompa"
    assert keras(11) > 0.95 * keras(1) and jarak < -15
    U = np.array([keras(a) for a in np.arange(0.5, 11, 0.1)])
    assert np.abs(np.diff(20 * np.log10(U))).max() < 5, "tidak ada lompatan"


def test_musik_pemilik(tmp_path, monkeypatch):
    import soundfile as sf
    from panggung import musik as M
    monkeypatch.setattr(M, "SENDIRI", tmp_path)
    sf.write(tmp_path / "laguku.wav", np.sin(np.arange(SR * 5) / 20) * 0.3, SR)
    assert "sendiri/laguku" in M.nama_musik()
    x, L = M.musik({"id": "x", "durasi": 12.0, "musik": [{"t": 0, "lagu": "sendiri/laguku"}]})
    assert np.sqrt(np.mean(x[9 * SR:10 * SR] ** 2)) > 0.05, "lagu pendek diulang"
