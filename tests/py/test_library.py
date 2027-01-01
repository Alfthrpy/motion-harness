import json

import pytest
from stage import modules
from stage.direction import periksa
from stage.environment import AKAR

N = "tes_kotak_naik"
KODE = "export function bangun(alat, isi) { const { THREE, grup } = alat; const m = new THREE.Mesh(new THREE.BoxGeometry(1,1,1), new THREE.MeshBasicMaterial({color:'#f00'})); grup.add(m); return { gambar(t) { m.position.set(0, 1 + Math.sin(t) * 0.3, 0); } }; }"
M = {"guna": "kotak merah bergoyang untuk pengujian otomatis", "isi": {}, "contoh": {}}


@pytest.fixture
def bersih():
    yield
    for f in [*(AKAR / "modules").glob("tes_*"), *(AKAR / "library/gestures").glob("tes_*")]:
        f.unlink()


def test_karantina_sampai_pustaka(bersih):
    h = modules.buat_modul(N, KODE, M)
    assert h["status"] == "karantina"
    a = {"id": "x", **json.loads((AKAR / "examples/kopi-utang.json").read_text("utf8"))}
    a["adegan"][0]["modul"] = [{"nama": N, "isi": {}}]
    assert periksa(a) == []
    with pytest.raises(modules.GalatModul, match=f'mirip dengan "{N}"'):  # kembar terdeteksi sebelum diterima
        modules.buat_modul("tes_kotak_lain", KODE, M)
    f = AKAR / "modules" / f"{N}.js"
    f.write_text(KODE + "\n//ubah", "utf8")
    with pytest.raises(modules.GalatModul, match="berubah sejak diuji"):
        modules.setujui(N)
    f.write_text(KODE, "utf8")
    assert modules.setujui(N)["status"] == "pustaka"
    with pytest.raises(modules.GalatModul, match="Pakai nama baru"):  # video lama tetap memakai versi lama
        modules.buat_modul(N, KODE.replace("0.3", "0.4"), M, ganti=True)
    assert f.read_text("utf8") == KODE


def test_gerak_pustaka_terkunci(bersih):
    L = [{"lama": 0.3, "badan": {"miring": 10}}]
    modules.buat_gerak("tes_goyang", L, "goyang kecil untuk pengujian otomatis")
    modules.setujui("tes_goyang")
    with pytest.raises(modules.GalatModul, match="sudah di pustaka"):
        modules.buat_gerak("tes_goyang", L, "goyang kecil untuk pengujian otomatis")
