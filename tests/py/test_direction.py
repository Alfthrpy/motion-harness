import copy
import json

import numpy as np
import pytest
from stage.direction import compare_script, mouth_shapes, find_word, check, split_subtitles, compile_plan
from stage.environment import ROOT

A = {"id": "tes", **json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))}


def fake_voice(a):
    h = {}
    for i, s in enumerate(a["adegan"]):
        for j, b in enumerate(s["baris"]):
            if b.get("teks"):
                k = b["teks"].split()
                h[i, j] = (np.ones(int(44100 * 0.3 * len(k)), np.float32) * 0.1, 44100, [{"teks": w, "mulai": n * 0.3, "selesai": n * 0.3 + 0.28} for n, w in enumerate(k)], [])
    return h


def test_example_is_valid():
    assert check(A) == []


@pytest.mark.parametrize("changes,search", [
    (lambda a: a["adegan"][0]["baris"][1].update(tokoh="rakaa"), 'baris[1].tokoh: "rakaa"'),
    (lambda a: a["adegan"][0]["baris"][1].update(emosi="senag"), 'Maksudmu "senang"?'),
    (lambda a: a["adegan"][0]["baris"][1].update(kamera="dekat_rak"), "baris[1].kamera"),
    (lambda a: a["adegan"][0]["baris"][1]["aksi"][0].update(pada_kata="pulang"), "Kata yang ada"),
    (lambda a: a["adegan"][0]["baris"][1]["aksi"][0].update(lakukan="salto"), "rangkai sendiri"),
    (lambda a: a["adegan"][0]["posisi"].update(raka="kasirr"), 'Maksudmu "kasir"?'),
    (lambda a: a["adegan"][0]["posisi"].update(raka="kasir"), "dipakai lebih dari satu tokoh"),
    (lambda a: a.update(set="warkop"), 'Maksudmu "warkop@1"?'),
    (lambda a: a["adegan"][0].update(dialog=[]), '"dialog" tidak dikenal'),
    (lambda a: a["adegan"][0].pop("niat"), "niat"),
])
def test_errors_name_place_and_suggestion(changes, search):
    a = copy.deepcopy(A)
    changes(a)
    g = check(a)
    assert any(search in x for x in g), g


def test_all_errors_at_once():
    a = copy.deepcopy(A)
    for n in (1, 2, 4):
        a["adegan"][0]["baris"][n]["emosi"] = "xx"
    assert len([x for x in check(a) if "emosi" in x]) == 3


def test_messy_input_does_not_crash():
    for a in ({}, [], {"tokoh": "raka@1", "adegan": [1]}, {"tokoh": ["raka@1"], "adegan": [{"baris": ["x", {}]}]}, {"tokoh": ["raka@1"], "set": "warkop@1", "adegan": [{"niat": "x", "posisi": {"raka": "kasir"}, "baris": [{"tokoh": "raka", "teks": "a", "aksi": ["x", {}], "kamera": 5}]}]}):
        assert check(a), a


SCRIPT = "RAKA: Bu, kopi satu.\nBU SARI: “Bayar dulu…” katanya."


def _n(*b):
    return {"naskah": SCRIPT, "adegan": [{"baris": [{"tokoh": t, "teks": x} for t, x in b]}]}


def test_owner_script():
    is_valid = [("raka", "Bu, kopi satu."), ("bu_sari", '"Bayar dulu..." katanya.')]
    assert compare_script(_n(*is_valid)) == []
    assert compare_script(_n(("raka", "Bu,"), ("raka", "kopi satu."), is_valid[1])) == []  # split, but complete
    for corrupt in ([("raka", "Bu, kopi dua."), is_valid[1]], [("raka", "Bu, kopi satu!"), is_valid[1]], [is_valid[0]], [*is_valid, ("raka", "Oke.")], [("bu_sari", "Bu, kopi satu."), is_valid[1]], [("raka", "Bu, kopi satu lagi."), is_valid[1]]):
        assert compare_script(_n(*corrupt)), corrupt


def test_second_occurrence_of_word():
    assert find_word("Empat puluh. Empat!", "empat#2") == 2
    assert find_word("Empat puluh.", "empat#2") is None


def test_mouth_closes_on_lips_and_silence():
    k = [{"teks": "mama", "mulai": 0.0, "selesai": 0.4}, {"teks": "apa", "mulai": 1.4, "selesai": 1.8}]
    m = mouth_shapes(k, 10.0)
    def pada(t):
        return [x for x in m if x["t"] <= t][-1]["buka"]
    assert min(x["buka"] for x in m if 10.0 <= x["t"] <= 10.1) < 0.1, "m harus menutup"
    assert min(x["buka"] for x in m if 11.45 <= x["t"] <= 11.75) < 0.1, "p harus menutup"
    assert pada(11.0) < 0.05, "hening harus menutup"
    assert max(x["buka"] for x in m) > 0.5


def test_subtitles_do_not_overlap():
    k = [{"teks": w, "mulai": i * 0.3, "selesai": i * 0.3 + 0.25} for i, w in enumerate("Utangmu sudah empat puluh tiga gelas, Raka.".split())]
    s = split_subtitles(k, 0)
    assert " ".join(x["teks"] for x in s).split() == [x["teks"] for x in k]
    assert all(a["sampai"] <= b["t"] + 1e-6 for a, b in zip(s, s[1:]))


def test_plan_and_words():
    S = fake_voice(A)
    R = compile_plan(A, S)
    b = next(x for x in R["baris"] if x["teks"].startswith("Utangmu"))
    four = [k for k in b["kata"] if k["teks"].lower().startswith("empat")][1]
    point = next(e for t in R["ruang"][0]["tokoh"] for e in t["kejadian"] if e["lakukan"] == "tunjuk")
    assert abs(point["t"] - (four["mulai"] - 0.06)) < 0.002
    assert R["ruang"][-1]["sampai"] == R["durasi"]


def test_changing_place_makes_a_new_room():
    a = copy.deepcopy(A)
    a["adegan"].append({"niat": "pulang", "set": "taman@1", "suasana": "malam", "posisi": {"raka": next(k for k, v in json.loads((ROOT / "set/taman@1/set.json").read_text("utf8"))["titik"].items() if v["jenis"] == "berdiri")}, "baris": [{"tokoh": "raka", "teks": "Besok lagi."}]})
    assert check(a) == []
    R = compile_plan(a, fake_voice(a))
    assert [r["set"] for r in R["ruang"]] == ["warkop@1", "taman@1"]
    assert R["ruang"][0]["sampai"] == R["ruang"][1]["mulai"]
    assert [t["nama"] for t in R["ruang"][1]["tokoh"]] == ["raka"]


def test_two_shot_without_position_gives_suggestion():
    from stage.direction import parse_camera
    assert "posisi" in parse_camera("dua_raka_ayu", [], [])[1]
    assert "raka" in parse_camera("dua_raka_ayu", ["raka"], [])[1]


def test_script_by_number():
    from stage.direction import fill_from_script, number_script
    N = "ADEGAN 1 - warkop\nRAKA: Bu, kopi.\n(diam)\nBU_SARI: Utang?\nRAKA: Besok.\n"
    assert number_script(N).splitlines()[1:4] == ["[1] RAKA: Bu, kopi.", "(diam)", "[2] BU_SARI: Utang?"]

    def attempt(*n):
        A = {"naskah": N, "adegan": [{"baris": [{"naskah": x} for x in n]}]}
        return fill_from_script(A), A["adegan"][0]["baris"]
    g, b = attempt(1, 2, 3)
    assert g == [] and b[1] == {"tokoh": "bu_sari", "teks": "Utang?"}
    assert "2, 3" in attempt(1)[0][0]
    assert "dua kali: 1" in " ".join(attempt(1, 1, 2, 3)[0])
    assert "urutan" in attempt(1, 3, 2)[0][0]
    assert "1 sampai 3" in attempt(9)[0][0]


def test_long_script_reaches_agent_whole():
    import shutil
    from stage import tools, video
    try:
        h = tools.start("tes-naskah-panjang", "x", "\n".join(f"RAKA: kalimat ke {i} yang cukup panjang supaya naskahnya besar." for i in range(120)))
        assert "[120]" in h["naskah_pemilik"]
    finally:
        shutil.rmtree(video.folder("tes-naskah-panjang"), ignore_errors=True)


def test_replace_one_scene():
    import shutil
    from stage import tools, video
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    try:
        tools.write_direction("tes-ganti-adegan", A)
        tools.write_direction("tes-ganti-adegan", {"benda": {"kopi": {"jenis": "gelas", "dipegang": "bu_sari"}}}, "0")
        B = video.load("tes-ganti-adegan")["adegan"][0]
        assert B["benda"]["kopi"]["dipegang"] == "bu_sari" and len(B["baris"]) == len(A["adegan"][0]["baris"])
    finally:
        shutil.rmtree(video.folder("tes-ganti-adegan"), ignore_errors=True)


def test_subtitles_follow_phrases():
    K = [{"teks": w, "mulai": i * 0.3, "selesai": i * 0.3 + 0.28} for i, w in enumerate("File kantor harus saya kirim sebelum jam sembilan. Jangan sok besar.".split())]
    s = [x["teks"] for x in split_subtitles(K, 0)]
    assert s[-1] == "Jangan sok besar." and " ".join(s) == " ".join(k["teks"] for k in K)
    assert not any(x.split()[-1].lower() in ("sebelum", "jam", "harus") for x in s)


def test_wrong_wall_clock_is_rejected():
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    A["jam"] = "jam delapan"
    assert any("08:40" in x for x in check(A))


def test_story_actions_cannot_vanish_silently():
    """H2: Ember once deleted actions so the checker's findings would go away."""
    import shutil

    from stage import tools, video
    ID = "tes-jaga-aksi"
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    assert tools._story_actions(A)
    try:
        tools.write_direction(ID, A)
        (video.folder(ID) / "rencana.json").write_text("{}")
        B = json.loads(json.dumps(A))
        for s in B["adegan"]:
            for b in s["baris"]:
                b["aksi"] = [x for x in b.get("aksi") or [] if x["lakukan"] not in ("jalan", "ambil", "taruh", "beri")]
        with pytest.raises(ValueError, match="aksi cerita hilang"):
            tools.write_direction(ID, B)
        assert tools._story_actions(video.load(ID)) == tools._story_actions(A)
        tools.write_direction(ID, {**B, "buang_aksi": "pemilik minta duduk saja"})
        assert "pemilik minta" in (video.folder(ID) / "dibuang.jsonl").read_text("utf8")
    finally:
        shutil.rmtree(video.folder(ID), ignore_errors=True)


def test_line_without_text_keeps_its_text():
    import shutil

    from stage import tools, video
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    try:
        tools.write_direction("tes-baris-sebagian", A)
        tools.write_direction("tes-baris-sebagian", {"emosi": "marah"}, "0.2")
        b = video.load("tes-baris-sebagian")["adegan"][0]["baris"][2]
        assert b["teks"] == A["adegan"][0]["baris"][2]["teks"] and b["emosi"] == "marah"
    finally:
        shutil.rmtree(video.folder("tes-baris-sebagian"), ignore_errors=True)


def test_eaten_food_does_not_reappear_in_next_scene():
    source = (ROOT / "stage/direction.py").read_text("utf8")
    assert "if n not in eaten" in source
    R = json.loads((ROOT / "library/actions.json").read_text("utf8"))
    assert R["makan"]["wajib"] == ["benda"]


def test_walk_may_target_table_and_prop():
    from stage import direction
    a = {"id": "uji", "judul": "x", "set": "warkop@1", "suasana": "pagi", "tokoh": ["raka@1"], "adegan": [{"niat": "x", "posisi": {"raka": "pintu_masuk"}, "emosi": {"raka": "netral"}, "benda": {"kopi": {"jenis": "gelas", "di": "atas_etalase"}}, "baris": [{"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "kopi"}]}, {"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "atas_meja"}]}]}]}
    assert not [g for g in direction.check(a) if ".ke" in g]


def _guest(line):
    return {"id": "uji", "judul": "x", "set": "warkop@1", "suasana": "pagi", "tokoh": ["raka@1", "bu_sari@1", "pak_darmo@1"], "adegan": [{"niat": "x", "posisi": {"raka": "depan_etalase", "bu_sari": "kasir", "pak_darmo": "luar"}, "emosi": {"bu_sari": "curiga"}, "baris": line}]}


def test_character_enters_and_leaves_through_door():
    from stage import direction
    entering = {"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "tengah"}]}
    a = _guest([{"diam": 1}, entering, {"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "luar"}]}])
    assert direction.check(a) == []
    t = {x["nama"]: x for x in direction.compile_plan(a, {})["ruang"][0]["tokoh"]}
    assert t["pak_darmo"]["di"] == "pintu_masuk" and 1.3 < t["pak_darmo"]["muncul"] < 1.4 and "muncul" not in t["raka"]
    g = direction.check(_guest([{"tokoh": "pak_darmo", "teks": "Halo."}, entering]))
    assert any("masih di luar" in x for x in g)


def test_listeners_react_without_being_told():
    import numpy as np
    from stage import direction
    text = "Bu, saya mau pesan kopi satu saja ya."
    words = [{"teks": w, "mulai": i * 0.4, "selesai": i * 0.4 + 0.35} for i, w in enumerate(text.split())]
    a = _guest([{"tokoh": "raka", "teks": text}] * 4)
    t = {x["nama"]: x for x in direction.compile_plan(a, {(0, j): (np.zeros(3600), 1000, words, []) for j in range(4)})["ruang"][0]["tokoh"]}
    s = [e for e in t["bu_sari"]["kejadian"] if e["lakukan"] == "_simak"]
    assert len(s) >= 3 and s[0]["rasa"] == "curiga" and "pak_darmo" not in t


def test_tokoh_yang_sudah_ada_lalu_berjalan_bukan_guest():
    from stage import direction
    a = _guest([{"diam": 1}, {"diam": 2, "aksi": [{"siapa": "raka", "lakukan": "jalan", "ke": "tengah"}]}])
    t = {x["nama"]: x for x in direction.compile_plan(a, {})["ruang"][0]["tokoh"]}
    assert t["raka"]["di"] == "depan_etalase" and "muncul" not in t["raka"] and "pak_darmo" not in t


def test_guest_in_second_scene_opens_a_new_room():
    from stage import direction
    a = _guest([{"diam": 1}])
    a["adegan"].append({"niat": "y", "baris": [{"diam": 2, "aksi": [{"siapa": "pak_darmo", "lakukan": "jalan", "ke": "tengah"}]}]})
    assert direction.check(a) == []
    r = direction.compile_plan(a, {})["ruang"]
    assert len(r) == 2 and [x["nama"] for x in r[1]["tokoh"]] == ["raka", "bu_sari", "pak_darmo"]
