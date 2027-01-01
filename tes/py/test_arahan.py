import copy
import json

import numpy as np
import pytest
from panggung.arahan import banding_naskah, bentuk_mulut, cari_kata, periksa, potong_subtitle, susun
from panggung.lingkungan import AKAR

A = {"id": "tes", **json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))}


def suara_palsu(a):
    h = {}
    for i, s in enumerate(a["adegan"]):
        for j, b in enumerate(s["baris"]):
            if b.get("teks"):
                k = b["teks"].split()
                h[i, j] = (np.ones(int(44100 * 0.3 * len(k)), np.float32) * 0.1, 44100, [{"teks": w, "mulai": n * 0.3, "selesai": n * 0.3 + 0.28} for n, w in enumerate(k)], [])
    return h


def test_contoh_sah():
    assert periksa(A) == []


@pytest.mark.parametrize("ubah,cari", [
    (lambda a: a["adegan"][0]["baris"][1].update(tokoh="rakaa"), 'baris[1].tokoh: "rakaa"'),
    (lambda a: a["adegan"][0]["baris"][1].update(emosi="senag"), 'Maksudmu "senang"?'),
    (lambda a: a["adegan"][0]["baris"][1].update(kamera="dekat_rak"), "baris[1].kamera"),
    (lambda a: a["adegan"][0]["baris"][1]["aksi"][0].update(pada_kata="pulang"), "Kata yang ada"),
    (lambda a: a["adegan"][0]["baris"][1]["aksi"][0].update(lakukan="salto"), "rangkai sendiri"),
    (lambda a: a["adegan"][0]["posisi"].update(raka="kasirr"), 'Maksudmu "kasir"?'),
    (lambda a: a["adegan"][0]["posisi"].update(raka="kasir"), "dipakai lebih dari satu tokoh"),
    (lambda a: a.update(set="warkop"), 'Maksudmu "warkop@1"?'),
    (lambda a: a["adegan"][0].update(dialog=[]), '"dialog" tidak dikenal'),
    (lambda a: a["adegan"][0].pop("niat"), "niat"),
])
def test_galat_menyebut_letak_dan_saran(ubah, cari):
    a = copy.deepcopy(A)
    ubah(a)
    g = periksa(a)
    assert any(cari in x for x in g), g


def test_semua_galat_sekaligus():
    a = copy.deepcopy(A)
    for n in (1, 2, 4):
        a["adegan"][0]["baris"][n]["emosi"] = "xx"
    assert len([x for x in periksa(a) if "emosi" in x]) == 3


def test_masukan_kacau_tidak_meledak():
    for a in ({}, [], {"tokoh": "raka@1", "adegan": [1]}, {"tokoh": ["raka@1"], "adegan": [{"baris": ["x", {}]}]}, {"tokoh": ["raka@1"], "set": "warkop@1", "adegan": [{"niat": "x", "posisi": {"raka": "kasir"}, "baris": [{"tokoh": "raka", "teks": "a", "aksi": ["x", {}], "kamera": 5}]}]}):
        assert periksa(a), a


NASKAH = "RAKA: Bu, kopi satu.\nBU SARI: “Bayar dulu…” katanya."


def _n(*b):
    return {"naskah": NASKAH, "adegan": [{"baris": [{"tokoh": t, "teks": x} for t, x in b]}]}


def test_naskah_pemilik():
    sah = [("raka", "Bu, kopi satu."), ("bu_sari", '"Bayar dulu..." katanya.')]
    assert banding_naskah(_n(*sah)) == []
    assert banding_naskah(_n(("raka", "Bu,"), ("raka", "kopi satu."), sah[1])) == []  # dipecah, tetapi utuh
    for rusak in ([("raka", "Bu, kopi dua."), sah[1]], [("raka", "Bu, kopi satu!"), sah[1]], [sah[0]], [*sah, ("raka", "Oke.")], [("bu_sari", "Bu, kopi satu."), sah[1]], [("raka", "Bu, kopi satu lagi."), sah[1]]):
        assert banding_naskah(_n(*rusak)), rusak


def test_kata_ke_dua():
    assert cari_kata("Empat puluh. Empat!", "empat#2") == 2
    assert cari_kata("Empat puluh.", "empat#2") is None


def test_mulut_tertutup_pada_bibir_dan_hening():
    k = [{"teks": "mama", "mulai": 0.0, "selesai": 0.4}, {"teks": "apa", "mulai": 1.4, "selesai": 1.8}]
    m = bentuk_mulut(k, 10.0)
    def pada(t):
        return [x for x in m if x["t"] <= t][-1]["buka"]
    assert min(x["buka"] for x in m if 10.0 <= x["t"] <= 10.1) < 0.1, "m harus menutup"
    assert min(x["buka"] for x in m if 11.45 <= x["t"] <= 11.75) < 0.1, "p harus menutup"
    assert pada(11.0) < 0.05, "hening harus menutup"
    assert max(x["buka"] for x in m) > 0.5


def test_subtitle_tidak_tumpang_tindih():
    k = [{"teks": w, "mulai": i * 0.3, "selesai": i * 0.3 + 0.25} for i, w in enumerate("Utangmu sudah empat puluh tiga gelas, Raka.".split())]
    s = potong_subtitle(k, 0)
    assert " ".join(x["teks"] for x in s).split() == [x["teks"] for x in k]
    assert all(a["sampai"] <= b["t"] + 1e-6 for a, b in zip(s, s[1:]))


def test_rencana_dan_kata():
    S = suara_palsu(A)
    R = susun(A, S)
    b = next(x for x in R["baris"] if x["teks"].startswith("Utangmu"))
    empat2 = [k for k in b["kata"] if k["teks"].lower().startswith("empat")][1]
    tunjuk = next(e for t in R["ruang"][0]["tokoh"] for e in t["kejadian"] if e["lakukan"] == "tunjuk")
    assert abs(tunjuk["t"] - (empat2["mulai"] - 0.06)) < 0.002
    assert R["ruang"][-1]["sampai"] == R["durasi"]


def test_ganti_tempat_membuat_ruang_baru():
    a = copy.deepcopy(A)
    a["adegan"].append({"niat": "pulang", "set": "taman@1", "suasana": "malam", "posisi": {"raka": next(k for k, v in json.loads((AKAR / "set/taman@1/set.json").read_text("utf8"))["titik"].items() if v["jenis"] == "berdiri")}, "baris": [{"tokoh": "raka", "teks": "Besok lagi."}]})
    assert periksa(a) == []
    R = susun(a, suara_palsu(a))
    assert [r["set"] for r in R["ruang"]] == ["warkop@1", "taman@1"]
    assert R["ruang"][0]["sampai"] == R["ruang"][1]["mulai"]
    assert [t["nama"] for t in R["ruang"][1]["tokoh"]] == ["raka"]


def test_kamera_dua_tanpa_posisi_memberi_saran():
    from panggung.arahan import urai_kamera
    assert "posisi" in urai_kamera("dua_raka_ayu", [], [])[1]
    assert "raka" in urai_kamera("dua_raka_ayu", ["raka"], [])[1]


def test_naskah_lewat_nomor():
    from panggung.arahan import isi_naskah, nomori_naskah
    N = "ADEGAN 1 - warkop\nRAKA: Bu, kopi.\n(diam)\nBU_SARI: Utang?\nRAKA: Besok.\n"
    assert nomori_naskah(N).splitlines()[1:4] == ["[1] RAKA: Bu, kopi.", "(diam)", "[2] BU_SARI: Utang?"]

    def coba(*n):
        A = {"naskah": N, "adegan": [{"baris": [{"naskah": x} for x in n]}]}
        return isi_naskah(A), A["adegan"][0]["baris"]
    g, b = coba(1, 2, 3)
    assert g == [] and b[1] == {"tokoh": "bu_sari", "teks": "Utang?"}
    assert "2, 3" in coba(1)[0][0]
    assert "dua kali: 1" in " ".join(coba(1, 1, 2, 3)[0])
    assert "urutan" in coba(1, 3, 2)[0][0]
    assert "1 sampai 3" in coba(9)[0][0]


def test_naskah_panjang_sampai_utuh_ke_agen():
    import shutil
    from panggung import alat, video
    try:
        h = alat.mulai("tes-naskah-panjang", "x", "\n".join(f"RAKA: kalimat ke {i} yang cukup panjang supaya naskahnya besar." for i in range(120)))
        assert "[120]" in h["naskah_pemilik"]
    finally:
        shutil.rmtree(video.folder("tes-naskah-panjang"), ignore_errors=True)


def test_ganti_isi_satu_adegan():
    import shutil
    from panggung import alat, video
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))
    try:
        alat.tulis_arahan("tes-ganti-adegan", A)
        alat.tulis_arahan("tes-ganti-adegan", {"benda": {"kopi": {"jenis": "gelas", "dipegang": "bu_sari"}}}, "0")
        B = video.muat("tes-ganti-adegan")["adegan"][0]
        assert B["benda"]["kopi"]["dipegang"] == "bu_sari" and len(B["baris"]) == len(A["adegan"][0]["baris"])
    finally:
        shutil.rmtree(video.folder("tes-ganti-adegan"), ignore_errors=True)


def test_subtitle_mengikuti_frasa():
    K = [{"teks": w, "mulai": i * 0.3, "selesai": i * 0.3 + 0.28} for i, w in enumerate("File kantor harus saya kirim sebelum jam sembilan. Jangan sok besar.".split())]
    s = [x["teks"] for x in potong_subtitle(K, 0)]
    assert s[-1] == "Jangan sok besar." and " ".join(s) == " ".join(k["teks"] for k in K)
    assert not any(x.split()[-1].lower() in ("sebelum", "jam", "harus") for x in s)


def test_jam_dinding_salah_ditolak():
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))
    A["jam"] = "jam delapan"
    assert any("08:40" in x for x in periksa(A))


def test_aksi_cerita_tidak_boleh_hilang_diam_diam():
    """H2: Ember pernah menghapus aksi supaya temuan pemeriksa hilang."""
    import shutil

    from panggung import alat, video
    ID = "tes-jaga-aksi"
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))
    assert alat._aksi_cerita(A)
    try:
        alat.tulis_arahan(ID, A)
        (video.folder(ID) / "rencana.json").write_text("{}")
        B = json.loads(json.dumps(A))
        for s in B["adegan"]:
            for b in s["baris"]:
                b["aksi"] = [x for x in b.get("aksi") or [] if x["lakukan"] not in ("jalan", "ambil", "taruh", "beri")]
        with pytest.raises(ValueError, match="aksi cerita hilang"):
            alat.tulis_arahan(ID, B)
        assert alat._aksi_cerita(video.muat(ID)) == alat._aksi_cerita(A)
        alat.tulis_arahan(ID, {**B, "buang_aksi": "pemilik minta duduk saja"})
        assert "pemilik minta" in (video.folder(ID) / "dibuang.jsonl").read_text("utf8")
    finally:
        shutil.rmtree(video.folder(ID), ignore_errors=True)


def test_baris_tanpa_kalimat_mempertahankan_kalimatnya():
    import shutil

    from panggung import alat, video
    A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))
    try:
        alat.tulis_arahan("tes-baris-sebagian", A)
        alat.tulis_arahan("tes-baris-sebagian", {"emosi": "marah"}, "0.2")
        b = video.muat("tes-baris-sebagian")["adegan"][0]["baris"][2]
        assert b["teks"] == A["adegan"][0]["baris"][2]["teks"] and b["emosi"] == "marah"
    finally:
        shutil.rmtree(video.folder("tes-baris-sebagian"), ignore_errors=True)


def test_makanan_habis_tidak_muncul_di_adegan_berikutnya():
    sumber = (AKAR / "panggung/arahan.py").read_text("utf8")
    assert "if n not in habis" in sumber
    R = json.loads((AKAR / "pustaka/aksi.json").read_text("utf8"))
    assert R["makan"]["wajib"] == ["benda"]


def test_jalan_boleh_menuju_meja_dan_benda():
    from panggung import arahan
    a = {"id": "uji", "judul": "x", "set": "warkop@1", "suasana": "pagi", "tokoh": ["raka@1"], "adegan": [{"niat": "x", "posisi": {"raka": "pintu_masuk"}, "emosi": {"raka": "netral"}, "benda": {"kopi": {"jenis": "gelas", "di": "atas_etalase"}}, "baris": [{"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "kopi"}]}, {"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "atas_meja"}]}]}]}
    assert not [g for g in arahan.periksa(a) if ".ke" in g]


def _tamu(baris):
    return {"id": "uji", "judul": "x", "set": "warkop@1", "suasana": "pagi", "tokoh": ["raka@1", "bu_sari@1", "pak_darmo@1"], "adegan": [{"niat": "x", "posisi": {"raka": "depan_etalase", "bu_sari": "kasir", "pak_darmo": "luar"}, "emosi": {"bu_sari": "curiga"}, "baris": baris}]}


def test_tokoh_masuk_dan_keluar_lewat_pintu():
    from panggung import arahan
    masuk = {"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "tengah"}]}
    a = _tamu([{"diam": 1}, masuk, {"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "luar"}]}])
    assert arahan.periksa(a) == []
    t = {x["nama"]: x for x in arahan.susun(a, {})["ruang"][0]["tokoh"]}
    assert t["pak_darmo"]["di"] == "pintu_masuk" and 1.3 < t["pak_darmo"]["muncul"] < 1.4 and "muncul" not in t["raka"]
    g = arahan.periksa(_tamu([{"tokoh": "pak_darmo", "teks": "Halo."}, masuk]))
    assert any("masih di luar" in x for x in g)


def test_pendengar_menanggapi_tanpa_ditulis():
    import numpy as np
    from panggung import arahan
    teks = "Bu, saya mau pesan kopi satu saja ya."
    kata = [{"teks": w, "mulai": i * 0.4, "selesai": i * 0.4 + 0.35} for i, w in enumerate(teks.split())]
    a = _tamu([{"tokoh": "raka", "teks": teks}] * 4)
    t = {x["nama"]: x for x in arahan.susun(a, {(0, j): (np.zeros(3600), 1000, kata, []) for j in range(4)})["ruang"][0]["tokoh"]}
    s = [e for e in t["bu_sari"]["kejadian"] if e["lakukan"] == "_simak"]
    assert len(s) >= 3 and s[0]["rasa"] == "curiga" and "pak_darmo" not in t


def test_tokoh_yang_sudah_ada_lalu_berjalan_bukan_tamu():
    from panggung import arahan
    a = _tamu([{"diam": 1}, {"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "tengah"}]}])
    t = {x["nama"]: x for x in arahan.susun(a, {})["ruang"][0]["tokoh"]}
    assert t["raka"]["di"] == "depan_etalase" and "muncul" not in t["raka"] and "pak_darmo" not in t


def test_tamu_di_adegan_kedua_membuka_ruang_baru():
    from panggung import arahan
    a = _tamu([{"diam": 1}])
    a["adegan"].append({"niat": "y", "baris": [{"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "tengah"}]}]})
    assert arahan.periksa(a) == []
    r = arahan.susun(a, {})["ruang"]
    assert len(r) == 2 and [x["nama"] for x in r[1]["tokoh"]] == ["raka", "bu_sari", "pak_darmo"]
