import copy
import json

import pytest
from panggung.lingkungan import AKAR
from panggung.pabrik.denah import susun, tindih
from panggung.pabrik.katalog import KATALOG
from panggung.pabrik.set import GalatSet, rakit

DENAH = {f.stem: json.loads(f.read_text("utf8")) for f in (AKAR / "pustaka/denah").glob("*.json")}


@pytest.mark.parametrize("n", DENAH)
def test_denah_tersusun_tanpa_tabrakan(n):
    letak, titik, galat = susun(DENAH[n])
    assert galat == []
    k = [q for q in letak.values() if not KATALOG[q.isi["jenis"]].get("tembus") and "alas" not in KATALOG[q.isi["jenis"]] and q.isi["letak"]["hub"] not in ("di_atas", "di_dinding")]
    for i, a in enumerate(k):
        for b in k[i + 1:]:
            if a.y < b.y + b.h and b.y < a.y + a.h:
                assert tindih(a, b) < 0.06, (a.isi["nama"], b.isi["nama"])
    assert susun(DENAH[n])[0]["_" if "_" in letak else next(iter(letak))].x == letak[next(iter(letak))].x


def test_mustahil_disebut_sebabnya():
    d = copy.deepcopy(DENAH["warkop"])
    d["ukuran"] = [2.0, 1.6, 2.8]
    with pytest.raises(GalatSet) as e:
        rakit(d)
    assert "etalase" in str(e.value) or "meja" in str(e.value)


def test_saran_nama():
    d = copy.deepcopy(DENAH["warkop"])
    d["benda"][0]["jenis"] = "jendla"
    with pytest.raises(GalatSet, match='Maksudmu "jendela"'):
        rakit(d)


def test_katalog_cukup():
    assert len(KATALOG) >= 40
