"""An action's "do" is a name or an invented move (an object). Every reader must take both (K-027)."""
import json

import pytest
from stage import app, story
from stage.environment import ROOT

MOVE = {"name": "show_prop", "steps": [{"duration": 0.4, "body": {"lean": 0.1}}]}


@pytest.mark.parametrize("do", [MOVE, {"steps": MOVE["steps"]}, "take"])
def test_described_in_plain_words(do):
    words = app._describe_action({"who": "bu_sari", "do": do, "prop": "piring"}, {}, {"bu_sari": "Bu Sari"})
    assert words.startswith("Bu Sari ") and words.endswith("piring") and "{" not in words


def test_a_promise_kept_with_an_invented_move():
    b = {"character": "raka", "text": "Aku ambil ya.", "actions": [{"do": MOVE, "prop": "piring"}]}
    assert not [x for x in story.acting({}, [("scenes[0].lines[0]", b)]) if "berkata" in x]


def test_every_kept_video_opens_in_the_app():
    for f in sorted((ROOT / "video").glob("*/direction.json")):
        json.dumps(app.details(f.parent.name))
