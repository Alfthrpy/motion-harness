import copy
import json

import pytest
from stage.environment import ROOT
from stage.factory.layout import arrange, overlap
from stage.factory.catalog import CATALOG
from stage.factory.set import SetError, assemble

LAYOUT = {f.stem: json.loads(f.read_text("utf8")) for f in (ROOT / "library/layouts").glob("*.json")}


@pytest.mark.parametrize("n", LAYOUT)
def test_layout_is_arranged_without_collisions(n):
    placement, points, errors = arrange(LAYOUT[n])
    assert errors == []
    k = [q for q in placement.values() if not CATALOG[q.content["kind"]].get("see_through") and "footprint" not in CATALOG[q.content["kind"]] and q.content["position"]["relation"] not in ("on_top_of", "on_wall")]
    for i, a in enumerate(k):
        for b in k[i + 1:]:
            if a.y < b.y + b.h and b.y < a.y + a.h:
                assert overlap(a, b) < 0.06, (a.content["name"], b.content["name"])
    assert arrange(LAYOUT[n])[0]["_" if "_" in placement else next(iter(placement))].x == placement[next(iter(placement))].x


def test_impossible_layout_names_its_cause():
    d = copy.deepcopy(LAYOUT["warkop"])
    d["size"] = [2.0, 1.6, 2.8]
    with pytest.raises(SetError) as e:
        assemble(d)
    assert "etalase" in str(e.value) or "table" in str(e.value)


def test_name_suggestion():
    d = copy.deepcopy(LAYOUT["warkop"])
    d["props"][0]["kind"] = "jendla"
    with pytest.raises(SetError, match='Maksudmu "jendela"'):
        assemble(d)


def test_catalog_is_large_enough():
    assert len(CATALOG) >= 40


def _bedroom(**change):
    return {"id": "uji_kamar@1", "name": "Kamar", "size": [4.2, 3.4, 2.8], "floor": "semen:#b8a88f", "walls": {"top": "cat:#d9c8a9"},
            "props": [{"name": "kasur", "kind": "kasur", "position": {"relation": "area", "x": -0.3, "z": -0.5}}],
            "points": [{"name": "front", "position": {"relation": "area", "x": 0.5, "z": 0.7}}, {"name": "in_bed", "kind": "lie", "of": "kasur", **change}, {"name": "edge", "kind": "sit", "of": "kasur"}]}


def test_bed_has_a_place_to_lie_and_an_edge_to_sit_on():
    placement, points, errors = arrange(_bedroom())
    assert errors == []
    bed, lying, edge = placement["kasur"], points["in_bed"], points["edge"]
    assert lying["kind"] == "lie" and abs(lying["beside"][0] - bed.x) > bed.w / 2 and lying["cover"].startswith("#")
    assert abs(edge["facing"] - bed.facing) == 90 and abs(edge["pos"][0] - bed.x) < bed.w / 2
    assert (edge["pos"][0] - bed.x) * (lying["beside"][0] - bed.x) > 0  # sits and gets up on the same side


def test_nobody_stands_on_furniture():
    d = _bedroom()
    d["points"][1] = {"name": "in_bed", "position": {"relation": "on_top_of", "to": "kasur"}}
    with pytest.raises(SetError, match='"kind": "lie"'):
        assemble(d)
