"""Kru: juri boleh menolak, dan tiap peran hanya mengubah bagiannya."""
import json

import pytest
from tools import crew
from stage import direction

HEAD = "JUDUL - Uji\nSET - warkop@1, sore\nTOKOH - raka@1, bu_sari@1\nNASKAH\n"
TALK = ["Bu, saya mau pesan kopi satu, bayarnya besok saja ya.", "Besok yang mana lagi, nak? Kemarin kamu juga bilang besok.", "Besok yang ini beda, Bu. Saya sudah gajian, sungguh.", "Oh gitu. Berarti utang yang lama sekalian dibayar sekarang, dong?", "Lho, gajiannya baru masuk besok, Bu. Saya tidak bohong.", "Kalau begitu kopinya juga saya seduh besok. Airnya baru mendidih besok.", "Jangan begitu dong, Bu. Saya ngantuk, ada rapat penting pagi ini.", "Nah, rapatnya juga bisa besok, kan? Semua enak kalau besok."]
GOOD = HEAD + "(Raka masuk)\n" + "\n".join(f"{'RAKA' if i % 2 == 0 else 'BU_SARI'}: {t}" for i, t in enumerate(TALK)) + "\n(Raka diam)"


def test_naskah_sah_dan_cacat_ditolak_sekaligus():
    S = crew.parse_script(GOOD, 40)
    assert S["place"] == "warkop@1" and len(crew.rows_of(S["script"])) == 10
    with pytest.raises(ValueError) as e:
        crew.parse_script(GOOD.replace("TOKOH - raka@1, bu_sari@1", "TOKOH - raka@1, nina@1").replace("warkop@1", "bulan@1") + "\nPELANGGAN: Kopi saya mana?", 40)
    s = str(e.value)
    assert "pelanggan" in s and "nina" in s and "bulan@1" in s


def test_kurung_di_dialog_tidak_ikut_diucapkan():
    S = crew.parse_script(GOOD.replace("Bu, saya mau", "(tertawa) Bu, saya mau"), 40)
    assert "tertawa" not in S["script"]


def test_juri_menolak_satu_kaki_patah_dan_yang_jauh_dari_patokan():
    s = dict.fromkeys(crew.SCORES, 8.0)
    assert crew.passes({"scores": s, "mean": 8, "reference": 8})
    assert not crew.passes({"scores": {**s, "forward": 4.0}, "mean": 7.2, "reference": 7})
    assert not crew.passes({"scores": s, "mean": 7, "reference": 8})


def test_peran_tidak_bisa_mengubah_bagian_lain(tmp_path):
    S = crew.parse_script(GOOD, 40)
    rows = crew.rows_of(S["script"])
    parts = {"staging": {"intent": "x", "positions": {"raka": "outside", "bu_sari": "cashier"}, "lines": {"0": {"pause": 2, "camera": "wide", "actions": [{"who": "raka", "do": "walk", "to": "front_of_display_case"}, {"who": "raka", "do": "startle"}]}}},
             "acting": {"emotion": {"raka": "happy"}, "lines": {"1": {"emotion": "happy", "camera": "wide", "actions": [{"do": "walk", "to": "middle"}, {"who": "bu_sari", "do": "glance", "to": "raka"}]}}},
             "camera": {"lines": {"1": {"camera": "medium_raka", "emotion": "angry"}}}}
    A = crew.assemble(S, rows, parts)
    B = A["scenes"][0]["lines"]
    assert [x["do"] for x in B[0]["actions"]] == ["walk"] and "camera" not in B[0]
    assert [x["do"] for x in B[1]["actions"]] == ["glance"] and B[1]["camera"] == "medium_raka" and B[1]["emotion"] == "happy"
    A = json.loads(json.dumps({**A, "id": "uji", "script": S["script"]}))
    assert (direction.fill_from_script(A) or direction.check(A)) == []


def test_akting_tanpa_reaksi_pendengar_ditolak():
    rows = crew.rows_of(crew.parse_script(GOOD, 40)["script"])
    assert any("pendengar" in x for x in crew.check_acting(rows, {"lines": {}}))
    assert any("tanpa kamera" in x for x in crew.check_camera(rows, {"lines": {}}))


def test_satu_kartu_per_orang():
    c = crew.cards()
    assert "ayu@3" in c and "ayu@1" not in c and "ayu_kantin@1" not in c and "raka@1" in c


def test_aksi_beruntun_tidak_serempak():
    m, end = crew.in_sequence([{"who": "nina", "do": "walk", "to": "x"}, {"who": "nina", "do": "take", "prop": "b"}, {"who": "raka", "do": "sit"}, {"who": "nina", "do": "put", "prop": "b"}])
    assert [x.get("delay", 0) for x in m] == [0, 1.5, 0, 2.3] and end == 3.0


def test_benda_melayang_lebih_berat_dari_bidikan():
    assert crew.weight([{"kind": "benda_terlalu_jauh"}]) > crew.weight([{"kind": "wajah_kecil"}, {"kind": "depan_penuh"}])
