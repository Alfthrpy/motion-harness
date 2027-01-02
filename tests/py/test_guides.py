"""Examples in the guides must really pass the checker; a wrong guide misleads cheap models."""
import json
import re

import pytest
from stage.tools import LIMIT, search, guide
from stage.direction import _check_sequence, check
from stage.environment import ROOT
from stage.modules import check_code


def code_block(topic, kind):
    return re.findall(rf"```{kind}\n(.*?)```", guide(topic), re.S)


def test_direction_example():
    assert check({"id": "x", **json.loads(code_block("direction", "json")[0])}) == []


def test_create_example():
    from stage.factory.set import assemble
    gesture, set_ = map(json.loads, code_block("create", "json"))
    assert _check_sequence("motion", gesture) == []
    points = assemble(set_)[2]
    assert {"right_of_table", "front", "seat", "on_table"} <= set(points)
    assert check_code(code_block("create", "js")[0]) == []


@pytest.mark.parametrize("j", ["characters", "set", "actions", "emotion", "props", "sounds", "modules", "gestures", "camera", "music", "furniture"])
def test_search_answers_are_limited(j):
    h = search(j)
    assert j in h, "jawaban terpotong"
    assert len(json.dumps(h, ensure_ascii=False)) <= LIMIT


def test_guides_are_short():
    for f in (ROOT / "guides").glob("*.md"):
        assert len(f.read_text("utf8")) < 6000, f.name


def test_face_values_are_explained():
    """K-016: an agent cannot guess that kelopak 0 means closed."""
    from stage.direction import BODY_PARTS
    content = (ROOT / "guides/create.md").read_text("utf8").split("Arti `face`")[1].split("\n\n")[0]
    assert [k for k in BODY_PARTS["face"] if f"`{k}`" not in content] == []
