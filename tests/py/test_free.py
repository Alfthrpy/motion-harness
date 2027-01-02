"""Forms other than dialogue in a room: no people, a narrator, a blank stage, screen modules, and parts drawn by hand."""
import numpy as np
import pytest
from stage import video, world_work
from stage.characters import check_drawn
from stage.direction import check, compile_plan

FREE = {"id": "langit", "title": "Langit", "narrator": {"voice": "M3"}, "scenes": [
    {"intent": "satu pertanyaan", "set": "blank@1", "backdrop": ["#12343b", "#2f7f86"], "modules": [{"name": "teks", "content": {}}],
     "lines": [{"character": "narrator", "text": "Kenapa langit biru?"}, {"pause": 1}]},
    {"intent": "jawaban", "backdrop": "#ffffff", "lines": [{"character": "narrator", "text": "Karena cahaya."}]}]}
LIB = None


@pytest.fixture(autouse=True)
def library_with_module(monkeypatch):
    from stage import direction
    P = direction.library()
    monkeypatch.setattr(direction, "library", lambda: {**P, "modules": [*P["modules"], "teks"]})


def voices(A):
    W = lambda s: [{"text": w, "start": 0.3 * i, "end": 0.3 * i + 0.25} for i, w in enumerate(s.split())]  # noqa: E731
    return {(i, j): (np.zeros(44100), 44100, W(b["text"]), []) for i, s in enumerate(A["scenes"]) for j, b in enumerate(s["lines"]) if b.get("text")}


def test_no_people_and_a_narrator():
    assert check(FREE) == []
    R = compile_plan(FREE, voices(FREE))
    a, b = R["rooms"]
    assert a["characters"] == [] and a["backdrop"] == ["#12343b", "#2f7f86"] and b["backdrop"] == "#ffffff"
    assert a["lines"][0]["who"] == "narrator" and [w["text"] for w in a["lines"][0]["words"]] == ["Kenapa", "langit", "biru?"]
    assert a["lines"][0]["words"][1]["t"] > a["lines"][0]["t"] and "lines" not in b
    assert a["camera"][0]["shot"] == "wide" and a["subtitle"]


def test_silent_video_without_people():
    assert check({**FREE, "scenes": [{**FREE["scenes"][0], "lines": [{"pause": 3}]}]}) == []


def test_narrator_over_a_scene_with_people():
    A = {**FREE, "characters": ["raka@1"], "scenes": [{"intent": "sendiri", "set": "blank@1", "positions": {"raka": "left"}, "lines": [{"character": "narrator", "text": "Raka menunggu."}, {"character": "raka", "text": "Lama ya."}]}]}
    assert check(A) == []
    R = compile_plan(A, voices(A))
    raka = R["rooms"][0]["characters"][0]
    assert raka["speech"] and min(m["t"] for m in raka["speech"]) >= R["lines"][1]["start"] - 0.2


def test_mistakes_are_explained():
    g = " ".join(check({**FREE, "characters": [{"name": "narrator", "card": "raka@1"}]}) + check({**FREE, "narrator": "M3"}) + check({**FREE, "scenes": [{**FREE["scenes"][0], "backdrop": "biru"}]}))
    assert "sudah dipakai" in g and "narrator: tulis objek" in g and "backdrop" in g


def test_narrator_voice(monkeypatch):
    class P:
        def voices(self):
            return {"M3": "x", "F1": "y"}
    import stage.voice
    monkeypatch.setattr(stage.voice, "provider", lambda n: P())
    assert video.character_voices(FREE)[2]["narrator"]["voice"] == "M3"
    assert video.character_voices({**FREE, "narrator": None})[2]["narrator"]["voice"] == "M3"
    with pytest.raises(ValueError, match="narrator.voice"):
        video.character_voices({**FREE, "narrator": {"voice": "Z9"}})


def test_drawn_parts():
    ok = {"on": "body", "at": [150, 0.8], "mirror": True, "color": "#8fd3ff", "points": [[0, 0], [1, 1], [1, 0]]}
    assert check_drawn([ok]) == [] and check_drawn(None) == []
    for bad, what in (({**ok, "on": "kaki"}, "on"), ({**ok, "at": [0, 9]}, "at"), ({**ok, "points": [[0, 0]]}, "points"), ({**ok, "points": [[0, 99], [1, 1]]}, "points"), ({**ok, "color": "biru"}, "color"), ({**ok, "sway": True}, "sway"), ({**ok, "code": "x"}, "code"), ({**ok, "flap": [10, 2]}, "flap"), ({**ok, "name": "A_b"}, "name"), (3, "objek")):
        assert what in " ".join(check_drawn([bad]))


def test_lots_keep_what_the_owner_said():
    L = world_work.draw_lots("1", 3, "sendu", "dua kura-kura bersaudara", "puisi bergerak")
    assert all(x["tone"] == "sendu" and x["cast"] == "dua kura-kura bersaudara" and x["form"] == "puisi bergerak" for x in L)


def test_a_detailed_wish_is_not_mixed_with_lots(monkeypatch):
    seen = []
    dark = ["#02141f", "#07374a", "#0e6b7a", "#3de8d0", "#efffff", "#000508"]
    one = {"title": "Sebelas Ribu Meter", "pitch": "a", "people": ["narator"], "sample": "b", "colors": dark}

    def ask(messages, accept, on_cost=None):
        seen.append(messages[1]["content"])
        return accept({"worlds": [one, {**one, "colors": ["biru"]}, one]}), 1
    monkeypatch.setattr(world_work, "_need_llm", lambda: None)
    monkeypatch.setattr(world_work, "_ask", ask)
    monkeypatch.setattr(world_work.video, "write", lambda *a: None)
    L = world_work.ideas({"about": "Kanal fakta laut dalam yang sunyi dan puitis, satu narator, ilustrasi gelap menyala"})["ideas"]
    assert set(L[0]["lot"]) == {"angle"} and "relation" not in seen[0]
    assert L[0]["palette"] == dark and len(L[1]["palette"]) == 6 and "colors" not in L[1]
    L = world_work.ideas({"about": "hotel"})["ideas"]
    assert {"place", "relation", "trouble", "tone", "cast", "form"} <= set(L[0]["lot"])


def blocks(guide, lang="json"):
    import re
    from stage.environment import ROOT
    return re.findall(rf"```{lang}\n(.*?)```", (ROOT / "guides" / f"{guide}.md").read_text("utf8"), re.S)


def test_guide_examples_work(monkeypatch):
    import json
    from stage import asset_jobs, cast, modules
    from stage.characters import check as check_card
    narration, cake = blocks("free")
    A = json.loads(narration.replace("langit_biru", "teks"))
    assert check(A) == []
    props = json.loads("{" + cake + "}")["props"]
    A["scenes"][0]["props"] = props
    assert check(A) == []
    assert modules.check_code(blocks("free", "js")[0]) == []
    person, drawn = blocks("character")
    assert check_drawn(json.loads("{" + drawn + "}")["drawn"]) == []
    k = asset_jobs.from_brief(json.loads(person), {"sentence": "naga", "world": ""})
    assert check_card({**k, "id": "gembul@1"}) == [] and k["color"]["skin"] == "#5fb35a" and len(k["drawn"]) == 1
    from stage.environment import ROOT
    assert cast.fields_text() in (ROOT / "guides/character.md").read_text("utf8")


def test_own_props_explain_mistakes():
    from stage.characters import check_shapes
    ok = {"size": [0.5, 0.4], "shapes": [{"color": "#ffffff", "points": [[-0.2, 0], [0.2, 0], [0, 0.4]]}]}
    assert check_shapes(ok, "p") == []
    for bad, what in (({}, "size"), ({**ok, "shapes": []}, "shapes"), ({**ok, "shapes": [{"color": "x", "points": [[0, 0], [9, 9]]}]}, "points"), ({**ok, "shapes": ["a"]}, "isi points")):
        assert what in " ".join(check_shapes(bad, "p"))
    A = {**FREE, "scenes": [{**FREE["scenes"][0], "props": {"balon": {"kind": "balon", "at": "waist_center"}}}]}
    assert "gambar" in " ".join(check(A))


def test_drawn_parts_move_by_name():
    from stage.direction import _check_sequence
    step = lambda d: _check_sequence("g", {"steps": [{"duration": 0.2, "drawn": d}]})  # noqa: E731
    assert step({"sayap": {"angle": 45, "grow": 0.5}}) == []
    assert all(step(d) for d in ({"sayap": {"angle": 999}}, {"sayap": {"putar": 1}}, {"sayap": 3}, 3, {"sayap": {}}))


def test_painted_words_are_checked():
    from stage.quality import check_painted
    R = {"size": [1080, 1920], "lines": []}
    T = lambda *L: {"screen": [{"t": i / 10, "characters": {}, "painted": {"used": [0, 0, 1, 1], "texts": [{"text": str(n), "box": b, "size": s, "module": "m"} for n, (b, s) in enumerate(L)]}} for i in range(20)]}  # noqa: E731
    kinds = lambda L: [x["kind"] for x in check_painted(R, L)]  # noqa: E731
    assert kinds(T(([100, 100, 900, 200], 90), ([100, 300, 900, 400], 90))) == []
    assert kinds(T(([100, 100, 1300, 200], 90))) == ["teks_keluar"] and kinds(T(([100, 100, 300, 110], 12))) == ["teks_kecil"]
    assert kinds(T(([100, 100, 900, 200], 90), ([100, 120, 900, 220], 90))) == ["teks_bertumpuk"]
    empty = {"screen": [{"t": i / 10, "characters": {}, "painted": {"used": [0, 0, 1, 0.3], "texts": []}} for i in range(40)]}
    assert kinds(empty) == ["layar_kosong"]
