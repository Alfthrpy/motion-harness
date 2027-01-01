"""Agents must not change a character used by other videos. Found when DeepSeek replaced Dimas's voice on the shared card."""
import json

import pytest
from stage import tools, characters
from stage.environment import ROOT


def test_card_and_voice_are_locked():
    f = ROOT / "characters/dimas@1.json"
    first = f.read_bytes()
    with pytest.raises(ValueError, match="sudah memakai suara dalang"):
        tools.voice("choose", provider="dalang", character="dimas@1", choice="M3")
    k = json.loads(first)
    k["warna"]["kulit"] = "#ffffff"
    with pytest.raises(ValueError, match="dimas@2"):
        characters.save(k)
    assert f.read_bytes() == first


def test_optional_traits_may_be_empty_but_not_wrong():
    k = json.loads((ROOT / "characters/ayu@3.json").read_text("utf8"))
    assert characters.check(k) == []
    k["wajah"]["mata"]["bulu"] = 9
    k["kepala"]["anting"] = {"jenis": "cincn"}
    g = "\n".join(characters.check(k))
    assert "wajah.mata.bulu: 9 di luar batas" in g and "cincin" in g and "kepala.anting.warna" in g
