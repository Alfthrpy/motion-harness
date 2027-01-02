import json

import pytest
from stage import modules
from stage.direction import check
from stage.environment import ROOT

N = "tes_kotak_naik"
CODE = "export function build(api, data) { const { THREE, group } = api; const m = new THREE.Mesh(new THREE.BoxGeometry(1,1,1), new THREE.MeshBasicMaterial({color:'#f00'})); group.add(m); return { draw(t) { m.position.set(0, 1 + Math.sin(t) * 0.3, 0); } }; }"
M = {"purpose": "kotak merah bergoyang untuk pengujian otomatis", "content": {}, "example": {}}


@pytest.fixture
def clean():
    yield
    for f in [*(ROOT / "modules").glob("tes_*"), *(ROOT / "library/gestures").glob("tes_*")]:
        f.unlink()


def test_quarantine_to_library(clean):
    h = modules.create_module(N, CODE, M)
    assert h["status"] == "karantina"
    a = {"id": "x", **json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))}
    a["scenes"][0]["modules"] = [{"name": N, "content": {}}]
    assert check(a) == []
    with pytest.raises(modules.ModuleError, match=f'mirip dengan "{N}"'):  # twins are detected before they are accepted
        modules.create_module("tes_kotak_lain", CODE, M)
    f = ROOT / "modules" / f"{N}.js"
    f.write_text(CODE + "\n//ubah", "utf8")
    with pytest.raises(modules.ModuleError, match="berubah sejak diuji"):
        modules.approve(N)
    f.write_text(CODE, "utf8")
    assert modules.approve(N)["status"] == "pustaka"
    with pytest.raises(modules.ModuleError, match="Pakai nama baru"):  # old videos keep using the old version
        modules.create_module(N, CODE.replace("0.3", "0.4"), M, replace=True)
    assert f.read_text("utf8") == CODE


def test_library_gesture_is_locked(clean):
    L = [{"duration": 0.3, "body": {"tilt": 10}}]
    modules.create_gesture("tes_goyang", L, "goyang kecil untuk pengujian otomatis")
    modules.approve("tes_goyang")
    with pytest.raises(modules.ModuleError, match="sudah di pustaka"):
        modules.create_gesture("tes_goyang", L, "goyang kecil untuk pengujian otomatis")
