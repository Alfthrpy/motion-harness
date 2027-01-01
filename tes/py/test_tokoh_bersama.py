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
