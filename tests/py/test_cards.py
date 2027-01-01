"""Kartu di atas gambar: layar ponsel dan penutup."""
import copy
import json

from stage.direction import _pasang_kartu, periksa
from stage.environment import AKAR

CONTOH = json.loads((AKAR / "examples/malas.json").read_text("utf8"))


def _ubah(**isi):
    A = copy.deepcopy(CONTOH)
    k = next(b["kartu"][0] for b in A["adegan"][0]["baris"] if b.get("kartu"))
    k.update(isi)
    return periksa(A)


def test_contoh_promo_sah():
    assert periksa(CONTOH) == []


def test_salah_tulis_disebut():
    assert "ponsel" in _ubah(jenis="ponsl")[0]
    assert "ketik" in _ubah(ketikan="x")[0]
    assert "assets/brands" in _ubah(logo="assets/brands/tidak-ada.svg")[0]
    assert "#2c3a9e" in _ubah(warna="biru")[0]
    assert "hasil" in _ubah(hasil="BAB I")[0]
    assert _ubah(sesudah_kata="takada")


def test_gambar_di_luar_aset_ditolak():
    assert _ubah(logo="../.env") and _ubah(logo="/etc/passwd") and _ubah(logo="assets/../docs/x.png")


def test_kartu_bersambung_menjadi_satu():
    D = []
    _pasang_kartu(D, {"jenis": "ponsel", "ketik": "a", "pada_kata": "x"}, 1, 2)
    _pasang_kartu(D, {"jenis": "ponsel", "hasil": ["b"]}, 2.3, 4)
    assert D == [{"jenis": "ponsel", "ketik": "a", "hasil": ["b"], "t": 1, "sampai": 4, "hasil_t": 2.3}]
    _pasang_kartu(D, {"jenis": "ponsel", "ketik": "c"}, 6, 7)
    _pasang_kartu(D, {"jenis": "penutup"}, 7, 9)
    assert [k["jenis"] for k in D] == ["ponsel", "ponsel", "penutup"]
