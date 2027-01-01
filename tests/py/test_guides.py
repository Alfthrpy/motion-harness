"""Contoh di panduan harus benar-benar lolos pemeriksa; panduan yang salah menyesatkan model murah."""
import json
import re

import pytest
from stage.tools import BATAS, cari, panduan
from stage.direction import _periksa_rangkaian, periksa
from stage.environment import AKAR
from stage.modules import periksa_kode


def blok(topik, jenis):
    return re.findall(rf"```{jenis}\n(.*?)```", panduan(topik), re.S)


def test_contoh_arahan():
    assert periksa({"id": "x", **json.loads(blok("direction", "json")[0])}) == []


def test_contoh_buat():
    from stage.factory.set import rakit
    gerak, set_ = map(json.loads, blok("create", "json"))
    assert _periksa_rangkaian("gerak", gerak) == []
    titik = rakit(set_)[2]
    assert {"kanan_meja", "depan", "duduk", "atas_meja"} <= set(titik)
    assert periksa_kode(blok("create", "js")[0]) == []


@pytest.mark.parametrize("j", ["tokoh", "set", "aksi", "emosi", "benda", "bunyi", "modul", "gerak", "kamera", "musik", "benda_set"])
def test_jawaban_cari_dibatasi(j):
    h = cari(j)
    assert j in h, "jawaban terpotong"
    assert len(json.dumps(h, ensure_ascii=False)) <= BATAS


def test_panduan_pendek():
    for f in (AKAR / "guides").glob("*.md"):
        assert len(f.read_text("utf8")) < 6000, f.name


def test_arti_wajah_dijelaskan():
    """K-016: agen tidak bisa menebak bahwa kelopak 0 berarti terpejam."""
    from stage.direction import BAGIAN
    isi = (AKAR / "guides/create.md").read_text("utf8").split("Arti `wajah`")[1].split("\n\n")[0]
    assert [k for k in BAGIAN["wajah"] if f"`{k}`" not in isi] == []
