"""Cards over the picture: the phone screen and the end card."""
import copy
import json

from stage.direction import _place_card, check
from stage.environment import ROOT

EXAMPLE = json.loads((ROOT / "examples/malas.json").read_text("utf8"))


def _edit(**content):
    A = copy.deepcopy(EXAMPLE)
    k = next(b["card"][0] for b in A["scenes"][0]["lines"] if b.get("card"))
    k.update(content)
    return check(A)


def test_promo_example_is_valid():
    assert check(EXAMPLE) == []


def test_typos_are_named():
    assert "ponsel" in _edit(kind="ponsl")[0]
    assert "typed" in _edit(typing="x")[0]
    assert "assets/brands" in _edit(logo="assets/brands/tidak-ada.svg")[0]
    assert "#2c3a9e" in _edit(color="biru")[0]
    assert "result" in _edit(result="BAB I")[0]
    assert _edit(after_word="takada")


def test_image_outside_assets_is_rejected():
    assert _edit(logo="../.env") and _edit(logo="/etc/passwd") and _edit(logo="assets/../docs/x.png")


def test_adjacent_cards_are_merged():
    D = []
    _place_card(D, {"kind": "ponsel", "typed": "a", "on_word": "x"}, 1, 2)
    _place_card(D, {"kind": "ponsel", "result": ["b"]}, 2.3, 4)
    assert D == [{"kind": "ponsel", "typed": "a", "result": ["b"], "t": 1, "until": 4, "result_t": 2.3}]
    _place_card(D, {"kind": "ponsel", "typed": "c"}, 6, 7)
    _place_card(D, {"kind": "outro"}, 7, 9)
    assert [k["kind"] for k in D] == ["ponsel", "ponsel", "outro"]
