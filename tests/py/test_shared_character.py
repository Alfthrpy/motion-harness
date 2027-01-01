"""Agen tidak boleh mengubah tokoh yang dipakai video lain. Ditemukan saat DeepSeek mengganti suara Dimas di kartu bersama."""
import json

import pytest
from panggung import alat, tokoh
from panggung.lingkungan import AKAR


def test_kartu_dan_suara_terkunci():
    f = AKAR / "tokoh/dimas@1.json"
    awal = f.read_bytes()
    with pytest.raises(ValueError, match="sudah memakai suara dalang"):
        alat.suara("pilih", penyedia="dalang", tokoh_="dimas@1", pilih="M3")
    k = json.loads(awal)
    k["warna"]["kulit"] = "#ffffff"
    with pytest.raises(ValueError, match="dimas@2"):
        tokoh.simpan(k)
    assert f.read_bytes() == awal


def test_ciri_pilihan_boleh_kosong_tetapi_tidak_boleh_salah():
    k = json.loads((AKAR / "tokoh/ayu@3.json").read_text("utf8"))
    assert tokoh.periksa(k) == []
    k["wajah"]["mata"]["bulu"] = 9
    k["kepala"]["anting"] = {"jenis": "cincn"}
    g = "\n".join(tokoh.periksa(k))
    assert "wajah.mata.bulu: 9 di luar batas" in g and "cincin" in g and "kepala.anting.warna" in g
