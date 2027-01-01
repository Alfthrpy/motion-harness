"""Cards over the picture: the phone screen and the end card."""
import copy
import json

from stage.direction import _place_card, check
from stage.environment import ROOT

EXAMPLE = json.loads((ROOT / "examples/malas.json").read_text("utf8"))


def _edit(**content):
    A = copy.deepcopy(EXAMPLE)
    k = next(b["kartu"][0] for b in A["adegan"][0]["baris"] if b.get("kartu"))
    k.update(content)
    return check(A)


def test_promo_example_is_valid():
    assert check(EXAMPLE) == []


def test_typos_are_named():
    assert "ponsel" in _edit(jenis="ponsl")[0]
    assert "ketik" in _edit(ketikan="x")[0]
    assert "assets/brands" in _edit(logo="assets/brands/tidak-ada.svg")[0]
    assert "#2c3a9e" in _edit(warna="biru")[0]
    assert "hasil" in _edit(hasil="BAB I")[0]
    assert _edit(sesudah_kata="takada")


def test_image_outside_assets_is_rejected():
    assert _edit(logo="../.env") and _edit(logo="/etc/passwd") and _edit(logo="assets/../docs/x.png")


def test_adjacent_cards_are_merged():
    D = []
    _place_card(D, {"jenis": "ponsel", "ketik": "a", "pada_kata": "x"}, 1, 2)
    _place_card(D, {"jenis": "ponsel", "hasil": ["b"]}, 2.3, 4)
    assert D == [{"jenis": "ponsel", "ketik": "a", "hasil": ["b"], "t": 1, "sampai": 4, "hasil_t": 2.3}]
    _place_card(D, {"jenis": "ponsel", "ketik": "c"}, 6, 7)
    _place_card(D, {"jenis": "penutup"}, 7, 9)
    assert [k["jenis"] for k in D] == ["ponsel", "ponsel", "penutup"]
