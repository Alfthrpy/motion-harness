"""The staged director (SPEC-025) with a scripted model. The measuring and the render are replaced; the engine has its own tests."""
import json

import pytest
from stage import agent, director, llm, review, tools, video

ID = "sutradara"
SCRIPT = """ADEGAN 1 - warkop, malam - Kunci
RAKA: Bu, ini kuncinya saya kembalikan. (memberi kunci)
BU_SARI: Terima kasih, Raka.
"""
USAGE = {"tokens_in": 1, "exit": 1, "rupiah": 2.0, "stop_reason": "stop"}


@pytest.fixture(autouse=True)
def own_hosts(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    llm.NO_SCHEMA.clear()
    yield
    llm.NO_SCHEMA.clear()


def example(s, defs=None, key=""):
    """The plainest answer a schema allows."""
    defs = s.get("$defs", defs or {})
    if "$ref" in s:
        return example(defs[s["$ref"].split("/")[-1]], defs, key)
    if "anyOf" in s:
        return None
    if "enum" in s:
        return s["enum"][0]
    if s["type"] == "object":
        return {k: example(v, defs, k) for k, v in s["properties"].items()}
    return [] if s["type"] == "array" else "x" if s["type"] == "string" else None


@pytest.fixture
def scripted(monkeypatch):
    asked = []

    def call(messages, tools_=None, max=0, name="", schema=None):
        asked.append(schema)
        A = example(schema)
        if "start" in A and "props" in A:
            A["start"] = {"raka": next(x for x in schema["properties"]["start"]["properties"]["raka"]["enum"] if x != "outside"), "bu_sari": schema["properties"]["start"]["properties"]["bu_sari"]["enum"][1]}
            A["props"] = [{"prop": "kunci", "where": "raka"}]
            A["rows"]["0"] = [{"who": "raka", "do": "give", "prop": "kunci", "to": "bu_sari"}]
        return {"content": json.dumps(A)}, dict(USAGE)
    monkeypatch.setattr(llm, "call", call)
    monkeypatch.setattr(director, "measure", lambda id_, A, shots, v: ([], {}))
    monkeypatch.setattr(director, "voices_for", lambda id_, A: {})
    monkeypatch.setattr(video, "prepare", lambda id_: (video.folder(id_) / "plan.json").write_text("{}"))
    return asked


def test_script_is_read_word_for_word():
    S = director.read_script("ADEGAN 1 - dapur_nenek, pagi - Gosong\nNINA: Mbah, (panik) ini gosong!\n(Nina lari)\n\nADEGAN 2 - warkop, malam\nRAKA: Lho?")
    assert [(s["set"], s["mood"]) for s in S] == [("dapur_nenek", "pagi"), ("warkop", "malam")]
    assert S[0]["rows"][0]["who"] == "nina" and "panik" not in S[0]["rows"][0]["text"] and "panik" in S[0]["rows"][0]["note"] and S[0]["rows"][1] == {"note": "Nina lari"}


@pytest.mark.parametrize("request_, seconds", [("lucu, 45 detik", 45), ("sekitar 1 menit", 60), ("1,5 menit", 90), ("apa saja", 60), ("99 menit", 300)])
def test_length_in_the_request(request_, seconds):
    assert director.seconds_asked(request_) == seconds


def test_story_with_two_scenes_survives_as_script():
    S = {"title": "Kue", "scenes": [{"set": "dapur_nenek", "mood": "evening", "rows": [{"who": "gilang", "text": "Aku tunggu."}]}, {"set": "warkop", "mood": "night", "rows": [{"who": "note", "text": "(Bu Sari masuk)"}, {"who": "bu_sari", "text": "Maaf, Nak."}]}]}
    back = director.read_script(director.script_text(S))
    assert [s["set"] for s in back] == ["dapur_nenek", "warkop"] and back[1]["rows"][0]["note"] == "Bu Sari masuk" and back[1]["rows"][1]["text"] == "Maaf, Nak."


def test_from_script_to_render_without_a_free_agent(scripted, monkeypatch):
    tools.start(ID, "", SCRIPT)
    review.set_mode(ID, "free")
    done = []
    monkeypatch.setattr(director, "finish", lambda id_, log=None: done.append(id_) or {"rendered": "final"})
    h = agent.run_agent(ID)
    assert h["result"] == "selesai" and done == [ID] and h["steps"] == len(scripted)
    A = video.load(ID)
    said = [b["text"] for s in A["scenes"] for b in s["lines"] if b.get("text")]
    assert said == ["Bu, ini kuncinya saya kembalikan.", "Terima kasih, Raka."], "naskah pemilik tidak berubah"
    assert any(a["do"] == "give" for s in A["scenes"] for b in s["lines"] for a in b.get("actions", []))


def test_second_run_does_not_ask_again(scripted, monkeypatch):
    tools.start(ID, "", SCRIPT)
    review.set_mode(ID, "free")
    monkeypatch.setattr(director, "finish", lambda id_, log=None: {"rendered": "final"})
    director.direct(ID)
    n = len(scripted)
    director.direct(ID)
    assert len(scripted) == n


def test_someone_elses_direction_belongs_to_the_free_agent():
    tools.start(ID, "", SCRIPT)
    assert director.takes(ID)
    (video.folder(ID) / "direction.json").write_text("{}")
    assert not director.takes(ID)


def test_findings_become_a_different_choice():
    shot = {"at": (0, 1), "key": (0, 1, "main"), "camera": "close_a", "present": ["a", "b"], "deeds": [({"who": "b", "do": "walk", "to": "a"}, 0, 1)], "places": {"a": "x", "b": "y"}}
    P, tried = {}, {}
    assert director.blame([{"line": "scenes[0].lines[1]", "kind": "wajah_kecil", "content": ""}], [shot], P, tried) and P == {((0, 1, "main"), "close_a"): pytest.approx(next(iter(P.values())))}
    director.blame([{"line": "scenes[0].lines[1]", "kind": "terlalu_rapat", "content": "a dan b berdiri terlalu rapat"}], [shot], P, tried)
    assert P[(0, "walk", 1, "b", "a")] > 0


def test_near_names_are_snapped_and_broken_options_dropped():
    S = llm.obj({"set": llm.one_of(["dapur_nenek", "warkop"]), "extra": llm.maybe(llm.obj({"who": llm.one_of(["raka"])}))})
    assert llm.fit(S, {"set": "Dapur Nenek", "extra": {"who": "zzz"}, "karangan": 1}) == {"set": "dapur_nenek", "extra": None}
    with pytest.raises(ValueError, match="warkop"):
        llm.fit(S, {"set": "bulan"})


def test_provider_without_schema_gets_it_in_words(monkeypatch):
    seen = []

    def call(messages, max=0, name="", schema=None):
        seen.append((schema, messages[0]["content"]))
        if schema:
            raise llm.Refused("400")
        return {"content": 'Ini: {"a": "x"}'}, dict(USAGE)
    monkeypatch.setattr(llm, "call", call)
    answer, used = llm.ask([{"role": "system", "content": "S"}], llm.obj({"a": llm.TEXT}), "m")
    assert answer == {"a": "x"} and seen[1][0] is None and "skema" in seen[1][1] and len(used) == 1
