"""Contoh di panduan harus benar-benar lolos pemeriksa; panduan yang salah menyesatkan model murah."""
import json
import re

import pytest
from panggung.alat import BATAS, cari, panduan
from panggung.arahan import _periksa_rangkaian, periksa
from panggung.lingkungan import AKAR
from panggung.modul import periksa_kode


def blok(topik, jenis):
    return re.findall(rf"```{jenis}\n(.*?)```", panduan(topik), re.S)


def test_contoh_arahan():
    assert periksa({"id": "x", **json.loads(blok("arahan", "json")[0])}) == []


def test_contoh_buat():
    from panggung.pabrik.set import rakit
    gerak, set_ = map(json.loads, blok("buat", "json"))
    assert _periksa_rangkaian("gerak", gerak) == []
    titik = rakit(set_)[2]
    assert {"kanan_meja", "depan", "duduk", "atas_meja"} <= set(titik)
    assert periksa_kode(blok("buat", "js")[0]) == []


@pytest.mark.parametrize("j", ["tokoh", "set", "aksi", "emosi", "benda", "bunyi", "modul", "gerak", "kamera", "musik", "benda_set"])
def test_jawaban_cari_dibatasi(j):
    h = cari(j)
    assert j in h, "jawaban terpotong"
    assert len(json.dumps(h, ensure_ascii=False)) <= BATAS


def test_panduan_pendek():
    for f in (AKAR / "panduan").glob("*.md"):
        assert len(f.read_text("utf8")) < 6000, f.name


def test_arti_wajah_dijelaskan():
    """K-016: agen tidak bisa menebak bahwa kelopak 0 berarti terpejam."""
    from panggung.arahan import BAGIAN
    isi = (AKAR / "panduan/buat.md").read_text("utf8").split("Arti `wajah`")[1].split("\n\n")[0]
    assert [k for k in BAGIAN["wajah"] if f"`{k}`" not in isi] == []
