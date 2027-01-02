"""Style studio: edits are checked, built-in styles survive, and old videos keep the version they were made with."""
import base64
import json
import shutil

import pytest

from stage import app, look, review
from stage.environment import ROOT

JPEG = "data:image/jpeg;base64," + base64.b64encode(b"\xff\xd8\xff\xe0test").decode()


@pytest.fixture
def folder(tmp_path, monkeypatch):
    for f in (ROOT / "styles").glob("*@1.json"):
        shutil.copy(f, tmp_path)
    for k, v in (("DIR", tmp_path), ("PICTURES", tmp_path / "pictures"), ("CHOICE", tmp_path / "default.json")):
        monkeypatch.setattr(look, k, v)
    monkeypatch.setattr(look, "used_by", lambda k: [])
    return tmp_path


def test_every_setting_reads_from_every_style():
    for k, D in look.styles().items():
        v = look.read_values(D)
        assert look.checked(v) == {x: (y.lower() if isinstance(y, str) else round(y, 4)) for x, y in v.items()}, k


def test_opening_and_saving_without_a_change_keeps_the_picture_settings():
    D = look._load("utama@1")
    assert look.apply_values(D, look.read_values(D)) == D


def test_built_in_style_is_never_overwritten(folder):
    before = (folder / "utama@1.json").read_bytes()
    r = look.save({"from": "utama@1", "name": "Punyaku", "values": {"grade.paint": 0.5}, "replace": True, "picture": JPEG})
    assert r["id"] == "punyaku@1" and (folder / "utama@1.json").read_bytes() == before
    assert look._load("punyaku@1")["grade"] == {"paint": 0.5} and (folder / "pictures/punyaku@1.jpg").is_file()
    assert look.save({"from": "utama@1", "name": "Punyaku", "values": {}})["id"] == "punyaku_2@1"


def test_used_style_gets_a_new_version_and_the_default_follows(folder, monkeypatch):
    look.save({"from": "utama@1", "name": "Punyaku", "values": {}})
    assert look.save({"from": "punyaku@1", "name": "Punyaku", "values": {"grade.warmth": 0.1}, "replace": True})["id"] == "punyaku@1"
    look.post("/default", {"id": "punyaku@1"})
    monkeypatch.setattr(look, "used_by", lambda k: [{"kind": "video", "id": "a", "title": "A"}])
    r = look.save({"from": "punyaku@1", "name": "Punyaku", "values": {"grade.warmth": 0.3}, "replace": True})
    assert r == {"id": "punyaku@2", "name": "Punyaku", "new_version": True} and look.default() == "punyaku@2"
    assert look._load("punyaku@1")["grade"]["warmth"] == 0.1 and "punyaku@1" not in look.newest()
    with pytest.raises(ValueError, match="masih dipakai A"):
        look.delete("punyaku@2")


def test_line_thickness_moves_the_thin_line_too():
    D = look.apply_values(look._load("utama@1"), {"line.thickness": 0.05})
    assert D["line"]["thin"] == 0.025


@pytest.mark.parametrize("values", [{"grade.pain": 1}, {"grade.paint": "1"}, {"grade.paint": float("nan")}, {"grade.paint": True}, {"line.color": "red"}, {"line.color": "#12345g"}, []])
def test_bad_settings_are_refused(values):
    with pytest.raises(ValueError):
        look.checked(values)


def test_out_of_range_is_clamped():
    assert look.checked({"grade.paint": 9, "type.scale": 0}) == {"grade.paint": 1, "type.scale": 0.7}


@pytest.mark.parametrize("k", ["../utama@1", "utama@1/../x@1", "", None, "tidak_ada@1"])
def test_unknown_or_sneaky_id(k):
    with pytest.raises(LookupError):
        look._load(k)


def test_built_in_cannot_be_deleted_and_bad_picture_is_refused(folder):
    with pytest.raises(ValueError, match="bawaan"):
        look.delete("utama@1")
    with pytest.raises(ValueError, match="gambar"):
        look.save({"from": "utama@1", "name": "X", "values": {}, "picture": "data:image/jpeg;base64,PGh0bWw+"})


def test_default_survives_a_broken_choice(folder):
    (folder / "default.json").write_text('{"default": "hilang@1"}')
    assert look.default() == look.DEFAULT


def test_preview_files_never_include_agent_code():
    ok = ["/engine/scene.js", "/styles/jernih@1.json", "/set/warkop@1/set.glb", "/set/warkop@1/light-night.webp", "/node_modules/three/build/three.module.js", "/node_modules/three/examples/jsm/loaders/GLTFLoader.js"]
    no = ["/set/uji@1/build.js", "/modules/hujan@1.js", "/.env", "/engine/../.env", "/node_modules/three/examples/jsm/../../../../.env", "/stage/app.py", "/video/a/direction.json", "/node_modules/playwright/index.js"]
    assert all(app.ENGINE.fullmatch(x) for x in ok) and not any(app.ENGINE.fullmatch(x) for x in no)
    assert "uji@1" not in {x["id"] for x in look._stages()}


def test_suggestion_keeps_only_known_settings(monkeypatch):
    monkeypatch.setattr(look.llm, "is_ready", lambda: True)
    monkeypatch.setattr(look.llm, "call", lambda *a, **k: ({"content": 'Ini: {"values": {"grade.warmth": -5, "jahat": 1}, "why": "Dingin."}'}, {"rupiah": 3}))
    assert look.suggest({"id": "jernih@1", "words": "dingin"}) == {"values": {"grade.warmth": -0.6}, "why": "Dingin.", "cost": 3}


def test_changing_the_style_of_a_video(tmp_path, monkeypatch):
    d = tmp_path / "v"
    d.mkdir()
    (d / "direction.json").write_text(json.dumps({"scenes": [], "style": "utama@1"}))
    monkeypatch.setattr(review, "folder", lambda i: d)
    monkeypatch.setattr(review, "load", lambda i, n="direction.json": json.loads((d / n).read_text()))
    monkeypatch.setattr(review, "read", lambda i: {"stages": {}, "notes": [], "mode": "brief"})
    assert review.change_style("v", "jernih@1") is False and json.loads((d / "direction.json").read_text())["style"] == "jernih@1"
    (d / "draft.mp4").write_bytes(b"x")
    assert review.change_style("v", "kertas@1") is True
    with pytest.raises(ValueError, match="sudah memakai"):
        review.change_style("v", "kertas@1")
    with pytest.raises(ValueError, match="tidak ada"):
        review.change_style("v", "../x")
