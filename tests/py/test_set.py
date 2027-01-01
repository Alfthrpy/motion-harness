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
    k = [q for q in placement.values() if not CATALOG[q.content["jenis"]].get("tembus") and "alas" not in CATALOG[q.content["jenis"]] and q.content["letak"]["hub"] not in ("di_atas", "di_dinding")]
    for i, a in enumerate(k):
        for b in k[i + 1:]:
            if a.y < b.y + b.h and b.y < a.y + a.h:
                assert overlap(a, b) < 0.06, (a.content["nama"], b.content["nama"])
    assert arrange(LAYOUT[n])[0]["_" if "_" in placement else next(iter(placement))].x == placement[next(iter(placement))].x


def test_impossible_layout_names_its_cause():
    d = copy.deepcopy(LAYOUT["warkop"])
    d["ukuran"] = [2.0, 1.6, 2.8]
    with pytest.raises(SetError) as e:
        assemble(d)
    assert "etalase" in str(e.value) or "meja" in str(e.value)


def test_name_suggestion():
    d = copy.deepcopy(LAYOUT["warkop"])
    d["benda"][0]["jenis"] = "jendla"
    with pytest.raises(SetError, match='Maksudmu "jendela"'):
        assemble(d)


def test_catalog_is_large_enough():
    assert len(CATALOG) >= 40
