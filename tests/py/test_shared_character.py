"""Agen tidak boleh mengubah tokoh yang dipakai video lain. Ditemukan saat DeepSeek mengganti suara Dimas di kartu bersama."""
import json

import pytest
from stage import tools, characters
from stage.environment import AKAR


def test_kartu_dan_suara_terkunci():
    f = AKAR / "characters/dimas@1.json"
    awal = f.read_bytes()
    with pytest.raises(ValueError, match="sudah memakai suara dalang"):
        tools.suara("pilih", penyedia="dalang", tokoh_="dimas@1", pilih="M3")
    k = json.loads(awal)
    k["warna"]["kulit"] = "#ffffff"
    with pytest.raises(ValueError, match="dimas@2"):
        characters.simpan(k)
    assert f.read_bytes() == awal


def test_ciri_pilihan_boleh_kosong_tetapi_tidak_boleh_salah():
    k = json.loads((AKAR / "characters/ayu@3.json").read_text("utf8"))
    assert characters.periksa(k) == []
    k["wajah"]["mata"]["bulu"] = 9
    k["kepala"]["anting"] = {"jenis": "cincn"}
    g = "\n".join(characters.periksa(k))
    assert "wajah.mata.bulu: 9 di luar batas" in g and "cincin" in g and "kepala.anting.warna" in g
