import copy
import json

import numpy as np
import pytest
from stage.direction import compare_script, mouth_shapes, find_word, check, split_subtitles, compile_plan
from stage.environment import ROOT

A = {"id": "tes", **json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))}


def fake_voice(a):
    h = {}
    for i, s in enumerate(a["scenes"]):
        for j, b in enumerate(s["lines"]):
            if b.get("text"):
                k = b["text"].split()
                h[i, j] = (np.ones(int(44100 * 0.3 * len(k)), np.float32) * 0.1, 44100, [{"text": w, "start": n * 0.3, "end": n * 0.3 + 0.28} for n, w in enumerate(k)], [])
    return h


def test_example_is_valid():
    assert check(A) == []


@pytest.mark.parametrize("changes,search", [
    (lambda a: a["scenes"][0]["lines"][1].update(character="rakaa"), 'lines[1].character: "rakaa"'),
    (lambda a: a["scenes"][0]["lines"][1].update(emotion="angri"), 'Maksudmu "angry"?'),
    (lambda a: a["scenes"][0]["lines"][1].update(camera="close_rak"), "lines[1].camera"),
    (lambda a: a["scenes"][0]["lines"][1]["actions"][0].update(on_word="pulang"), "Kata yang ada"),
    (lambda a: a["scenes"][0]["lines"][1]["actions"][0].update(do="salto"), "rangkai sendiri"),
    (lambda a: a["scenes"][0]["positions"].update(raka="cashierr"), 'Maksudmu "cashier"?'),
    (lambda a: a["scenes"][0]["positions"].update(raka="cashier"), "dipakai lebih dari satu tokoh"),
    (lambda a: a.update(set="warkop"), 'Maksudmu "warkop@1"?'),
    (lambda a: a["scenes"][0].update(dialogue=[]), '"dialogue" tidak dikenal'),
    (lambda a: a["scenes"][0].pop("intent"), "intent"),
])
def test_errors_name_place_and_suggestion(changes, search):
    a = copy.deepcopy(A)
    changes(a)
    g = check(a)
    assert any(search in x for x in g), g


def test_all_errors_at_once():
    a = copy.deepcopy(A)
    for n in (1, 2, 4):
        a["scenes"][0]["lines"][n]["emotion"] = "xx"
    assert len([x for x in check(a) if "emotion" in x]) == 3


def test_messy_input_does_not_crash():
    for a in ({}, [], {"character": "raka@1", "scenes": [1]}, {"characters": ["raka@1"], "scenes": [{"lines": ["x", {}]}]}, {"characters": ["raka@1"], "set": "warkop@1", "scenes": [{"intent": "x", "positions": {"raka": "cashier"}, "lines": [{"character": "raka", "text": "a", "actions": ["x", {}], "camera": 5}]}]}):
        assert check(a), a


SCRIPT = "RAKA: Bu, kopi satu.\nBU SARI: “Bayar dulu…” katanya."


def _n(*b):
    return {"script": SCRIPT, "scenes": [{"lines": [{"character": t, "text": x} for t, x in b]}]}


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
    k = [{"text": "mama", "start": 0.0, "end": 0.4}, {"text": "apa", "start": 1.4, "end": 1.8}]
    m = mouth_shapes(k, 10.0)
    def pada(t):
        return [x for x in m if x["t"] <= t][-1]["open"]
    assert min(x["open"] for x in m if 10.0 <= x["t"] <= 10.1) < 0.1, "m harus menutup"
    assert min(x["open"] for x in m if 11.45 <= x["t"] <= 11.75) < 0.1, "p harus menutup"
    assert pada(11.0) < 0.05, "hening harus menutup"
    assert max(x["open"] for x in m) > 0.5


def test_subtitles_do_not_overlap():
    k = [{"text": w, "start": i * 0.3, "end": i * 0.3 + 0.25} for i, w in enumerate("Utangmu sudah empat puluh tiga gelas, Raka.".split())]
    s = split_subtitles(k, 0)
    assert " ".join(x["text"] for x in s).split() == [x["text"] for x in k]
    assert all(a["until"] <= b["t"] + 1e-6 for a, b in zip(s, s[1:]))


def test_plan_and_words():
    S = fake_voice(A)
    R = compile_plan(A, S)
    b = next(x for x in R["lines"] if x["text"].startswith("Utangmu"))
    four = [k for k in b["words"] if k["text"].lower().startswith("empat")][1]
    point = next(e for t in R["rooms"][0]["characters"] for e in t["events"] if e["do"] == "point")
    assert abs(point["t"] - (four["start"] - 0.06)) < 0.002
    assert R["rooms"][-1]["until"] == R["total_duration"]


def test_changing_place_makes_a_new_room():
    a = copy.deepcopy(A)
    a["scenes"].append({"intent": "pulang", "set": "taman@1", "mood": "night", "positions": {"raka": next(k for k, v in json.loads((ROOT / "set/taman@1/set.json").read_text("utf8"))["points"].items() if v["kind"] == "stand")}, "lines": [{"character": "raka", "text": "Besok lagi."}]})
    assert check(a) == []
    R = compile_plan(a, fake_voice(a))
    assert [r["set"] for r in R["rooms"]] == ["warkop@1", "taman@1"]
    assert R["rooms"][0]["until"] == R["rooms"][1]["start"]
    assert [t["name"] for t in R["rooms"][1]["characters"]] == ["raka"]


def test_two_shot_without_position_gives_suggestion():
    from stage.direction import parse_camera
    assert "posisi" in parse_camera("two_raka_ayu", [], [])[1]
    assert "raka" in parse_camera("two_raka_ayu", ["raka"], [])[1]


def test_script_by_number():
    from stage.direction import fill_from_script, number_script
    N = "ADEGAN 1 - warkop\nRAKA: Bu, kopi.\n(diam)\nBU_SARI: Utang?\nRAKA: Besok.\n"
    assert number_script(N).splitlines()[1:4] == ["[1] RAKA: Bu, kopi.", "(diam)", "[2] BU_SARI: Utang?"]

    def attempt(*n):
        A = {"script": N, "scenes": [{"lines": [{"script": x} for x in n]}]}
        return fill_from_script(A), A["scenes"][0]["lines"]
    g, b = attempt(1, 2, 3)
    assert g == [] and b[1] == {"character": "bu_sari", "text": "Utang?"}
    assert "2, 3" in attempt(1)[0][0]
    assert "dua kali: 1" in " ".join(attempt(1, 1, 2, 3)[0])
    assert "urutan" in attempt(1, 3, 2)[0][0]
    assert "1 sampai 3" in attempt(9)[0][0]


def test_long_script_reaches_agent_whole():
    import shutil
    from stage import tools, video
    try:
        h = tools.start("tes-naskah-panjang", "x", "\n".join(f"RAKA: kalimat ke {i} yang cukup panjang supaya naskahnya besar." for i in range(120)))
        assert "[120]" in h["owner_script"]
    finally:
        shutil.rmtree(video.folder("tes-naskah-panjang"), ignore_errors=True)


def test_replace_one_scene():
    import shutil
    from stage import tools, video
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    try:
        tools.write_direction("tes-ganti-adegan", A)
        tools.write_direction("tes-ganti-adegan", {"props": {"kopi": {"kind": "gelas", "held_by": "bu_sari"}}}, "0")
        B = video.load("tes-ganti-adegan")["scenes"][0]
        assert B["props"]["kopi"]["held_by"] == "bu_sari" and len(B["lines"]) == len(A["scenes"][0]["lines"])
    finally:
        shutil.rmtree(video.folder("tes-ganti-adegan"), ignore_errors=True)


def test_subtitles_follow_phrases():
    K = [{"text": w, "start": i * 0.3, "end": i * 0.3 + 0.28} for i, w in enumerate("File kantor harus saya kirim sebelum jam sembilan. Jangan sok besar.".split())]
    s = [x["text"] for x in split_subtitles(K, 0)]
    assert s[-1] == "Jangan sok besar." and " ".join(s) == " ".join(k["text"] for k in K)
    assert not any(x.split()[-1].lower() in ("sebelum", "jam", "harus") for x in s)


def test_wrong_wall_clock_is_rejected():
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    A["time"] = "jam delapan"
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
        (video.folder(ID) / "plan.json").write_text("{}")
        B = json.loads(json.dumps(A))
        for s in B["scenes"]:
            for b in s["lines"]:
                b["actions"] = [x for x in b.get("actions") or [] if x["do"] not in ("walk", "take", "put", "give")]
        with pytest.raises(ValueError, match="aksi cerita hilang"):
            tools.write_direction(ID, B)
        assert tools._story_actions(video.load(ID)) == tools._story_actions(A)
        tools.write_direction(ID, {**B, "drop_actions": "pemilik minta duduk saja"})
        assert "pemilik minta" in (video.folder(ID) / "dibuang.jsonl").read_text("utf8")
    finally:
        shutil.rmtree(video.folder(ID), ignore_errors=True)


def test_line_without_text_keeps_its_text():
    import shutil

    from stage import tools, video
    A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
    try:
        tools.write_direction("tes-baris-sebagian", A)
        tools.write_direction("tes-baris-sebagian", {"emotion": "angry"}, "0.2")
        b = video.load("tes-baris-sebagian")["scenes"][0]["lines"][2]
        assert b["text"] == A["scenes"][0]["lines"][2]["text"] and b["emotion"] == "angry"
    finally:
        shutil.rmtree(video.folder("tes-baris-sebagian"), ignore_errors=True)


def test_eaten_food_does_not_reappear_in_next_scene():
    source = (ROOT / "stage/direction.py").read_text("utf8")
    assert "if n not in eaten" in source
    R = json.loads((ROOT / "library/actions.json").read_text("utf8"))
    assert R["eat"]["required"] == ["prop"]


def test_walk_may_target_table_and_prop():
    from stage import direction
    a = {"id": "uji", "title": "x", "set": "warkop@1", "mood": "morning", "characters": ["raka@1"], "scenes": [{"intent": "x", "positions": {"raka": "entrance"}, "emotion": {"raka": "neutral"}, "props": {"kopi": {"kind": "gelas", "at": "on_display_case"}}, "lines": [{"pause": 2, "actions": [{"who": "raka", "do": "walk", "to": "kopi"}]}, {"pause": 2, "actions": [{"who": "raka", "do": "walk", "to": "on_table"}]}]}]}
    assert not [g for g in direction.check(a) if ".to" in g]


def _guest(line):
    return {"id": "uji", "title": "x", "set": "warkop@1", "mood": "morning", "characters": ["raka@1", "bu_sari@1", "pak_darmo@1"], "scenes": [{"intent": "x", "positions": {"raka": "front_of_display_case", "bu_sari": "cashier", "pak_darmo": "outside"}, "emotion": {"bu_sari": "suspicious"}, "lines": line}]}


def test_character_enters_and_leaves_through_door():
    from stage import direction
    entering = {"pause": 2, "actions": [{"who": "pak_darmo", "do": "walk", "to": "middle"}]}
    a = _guest([{"pause": 1}, entering, {"pause": 2, "actions": [{"who": "pak_darmo", "do": "walk", "to": "outside"}]}])
    assert direction.check(a) == []
    t = {x["name"]: x for x in direction.compile_plan(a, {})["rooms"][0]["characters"]}
    assert t["pak_darmo"]["at"] == "entrance" and 1.3 < t["pak_darmo"]["appears"] < 1.4 and "appears" not in t["raka"]
    g = direction.check(_guest([{"character": "pak_darmo", "text": "Halo."}, entering]))
    assert any("masih di luar" in x for x in g)


def test_listeners_react_without_being_told():
    import numpy as np
    from stage import direction
    text = "Bu, saya mau pesan kopi satu saja ya."
    words = [{"text": w, "start": i * 0.4, "end": i * 0.4 + 0.35} for i, w in enumerate(text.split())]
    a = _guest([{"character": "raka", "text": text}] * 4)
    t = {x["name"]: x for x in direction.compile_plan(a, {(0, j): (np.zeros(3600), 1000, words, []) for j in range(4)})["rooms"][0]["characters"]}
    s = [e for e in t["bu_sari"]["events"] if e["do"] == "_listen"]
    assert len(s) >= 3 and s[0]["feeling"] == "suspicious" and "pak_darmo" not in t


def test_tokoh_yang_sudah_ada_lalu_berjalan_bukan_guest():
    from stage import direction
    a = _guest([{"pause": 1}, {"pause": 2, "actions": [{"who": "raka", "do": "walk", "to": "middle"}]}])
    t = {x["name"]: x for x in direction.compile_plan(a, {})["rooms"][0]["characters"]}
    assert t["raka"]["at"] == "front_of_display_case" and "appears" not in t["raka"] and "pak_darmo" not in t


def test_guest_in_second_scene_opens_a_new_room():
    from stage import direction
    a = _guest([{"pause": 1}])
    a["scenes"].append({"intent": "y", "lines": [{"pause": 2, "actions": [{"who": "pak_darmo", "do": "walk", "to": "middle"}]}]})
    assert direction.check(a) == []
    r = direction.compile_plan(a, {})["rooms"]
    assert len(r) == 2 and [x["name"] for x in r[1]["characters"]] == ["raka", "bu_sari", "pak_darmo"]


def test_engine_knows_every_motion_quality():
    import re

    from stage.direction import QUALITIES
    from stage.environment import ROOT
    line = re.search(r"const QUALITY = \{(.*?)\};", (ROOT / "engine/motion.js").read_text("utf8"))[1]
    assert set(re.findall(r"(\w+): \[", line)) == set(QUALITIES)


def test_listener_reactions_use_real_emotions():
    import re

    from stage.direction import library
    from stage.environment import ROOT
    table = re.search(r"const REACTIONS = \{(.*?)\};", (ROOT / "engine/motion.js").read_text("utf8"))[1]
    assert set(re.findall(r"(\w+):", table)) <= set(library()["emotion"])


def test_story_notes_ask_for_deeds():
    from stage.story import notes
    line = lambda n, text, emotion="nervous", **k: {"character": n, "text": text, "emotion": emotion, "camera": "medium_" + n, **k}
    talk = {"id": "uji-catatan", "characters": ["raka@1", "bu_sari@1"], "set": "warkop@1", "scenes": [{"lines": [line("raka", "Uangnya saya ambilkan sekarang, Bu."), *[line(n, f"Kalimat nomor {i} yang biasa saja.") for i, n in enumerate(["bu_sari", "raka"] * 4)]]}]}
    told = " ".join(notes(talk))
    assert "perbuatan untuk 9 kalimat" in told and "raka nervous di" in told and 'berkata "saya ambilkan"' in told
    talk["scenes"][0]["lines"][0]["actions"] = [{"do": "take", "prop": "uang"}]
    for b in talk["scenes"][0]["lines"][1:4]:
        b["actions"] = [{"who": "raka", "do": "think"}]
    assert "raka melakukan think 3 kali" in " ".join(notes(talk))
    assert "saya ambilkan" not in " ".join(notes(talk))


def test_a_bare_shot_size_means_the_speaker():
    from stage.direction import parse_camera
    assert parse_camera("medium", ["raka", "bu_sari"], [], "raka") == ({"shot": "medium", "who": "raka"}, None)
    assert parse_camera("two", ["raka", "bu_sari"], [], "raka")[0]["who"] == ["raka", "bu_sari"]
    assert parse_camera("medium", ["raka"], [], None)[1]  # nobody speaks: still unclear


def test_deeds_on_one_line_follow_each_other():
    from stage.direction import deed_offsets
    take, give, nod, timed = {"do": "take", "prop": "x"}, {"do": "give", "prop": "x", "to": "b"}, {"do": "nod"}, {"do": "put", "prop": "x", "delay": 0.1}
    o = deed_offsets([take, give, nod, timed, other := {"who": "b", "do": "walk", "to": "pintu"}], "a", 3.6)
    assert 0.5 < o[id(take)] < 1 and o[id(give)] - o[id(take)] >= 0.95 and o[id(other)] == 0 and id(nod) not in o and id(timed) not in o


def test_checker_advice_uses_names_that_exist():
    import re
    from stage.environment import ROOT
    code = "".join((ROOT / "stage" / f).read_text("utf8") for f in ("quality.py", "story.py", "tools.py"))
    assert not re.findall(r"\b(?:bahu|dua|dekat|sedang)_[<{]|sesudah_kata|sebelum_kata|pada_kata", code)


def test_spoken_lesson_at_the_end_is_noted():
    from stage.story import notes
    lines = [{"character": "raka", "text": t} for t in ("Kuenya habis, Pak.", "Siapa yang makan?", "Saya baru masuk.", "Berarti kita berdua yang salah. Kita hadapi bos bersama.")]
    direction_ = lambda L: {"id": "uji-pelajaran", "characters": ["raka@1", "dimas@1"], "set": "kantor@1", "scenes": [{"lines": L}]}
    assert any("mengucapkan pelajaran" in c for c in notes(direction_(lines)))
    assert not any("mengucapkan pelajaran" in c for c in notes(direction_(lines[:3] + [{"character": "raka", "text": "Kue penggantinya saya yang bayar, tapi potong dari gaji Bapak."}])))


def test_pace_shortens_the_recording_and_its_words_together():
    import numpy as np
    from stage.video import at_pace
    A = {"voice": {"pace": {"raka": 1.25}}, "scenes": [{"lines": [{"character": "raka"}, {"character": "ayu"}]}]}
    x = (np.sin(np.arange(24000) * 0.05).astype("float32"), 24000, [{"text": "Halo", "start": 0.5, "end": 1.0}], [])
    R = at_pace(A, {(0, 0): x, (0, 1): x})
    assert abs(len(R[0, 0][0]) / 24000 - 0.8) < 0.05 and R[0, 0][2][0]["end"] == 0.8
    assert R[0, 1] is x


def test_notes_for_the_actor_are_not_spoken():
    from stage.direction import spoken_words
    assert spoken_words("Mbah, (panik) ini gosong!") == "Mbah, ini gosong!"
