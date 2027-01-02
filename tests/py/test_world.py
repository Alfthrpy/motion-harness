"""Worlds: scope, building with a fake model, owner commands, and routes. No render, no LLM, no Blender."""
import json
import shutil
import time

import pytest
from stage import app, asset_jobs, asset_pictures, assets, cast, characters, llm, look, series, tools, video, world, world_work
from stage.environment import ROOT

IDEAS = {"worlds": [{"title": f"Hotel {n}", "pitch": "Hewan mengurus hotel.", "people": ["bebek", "kucing", "landak"], "sample": "Kunci hilang."} for n in ("Miring", "Kabut", "Tangga")]}
PERSON = lambda n, s, o="santai", h="": {"name": n, "role": "penjaga", "traits": "sabar", "speaking_style": "pelan", "catchphrases": ["Eh"], "brief": {"species": s, "build": "biasa", "outfit": o, "age": "dewasa", "gender": "perempuan", "hat": h, "extras": []}}  # noqa: E731
BUILD = {"voice": {"tone": "datar", "angle": "dari sisi tamu", "rules": ["lonceng berbunyi"], "avoid": ["kekerasan"]}, "cast": [PERSON("Wepo", "bebek"), PERSON("Gari", "kucing", "kantor"), PERSON("Lano", "robot", "tanpa"), PERSON("Mila", "manusia")],
         "places": [{"name": "Lobi", "sentence": "Lobi hotel kecil"}, {"name": "Dapur", "sentence": "Dapur sempit"}]}


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    for d in ("characters", "library", "styles"):
        shutil.copytree(ROOT / d, tmp_path / d)
    (tmp_path / "set/warkop@1").mkdir(parents=True)
    shutil.copy(ROOT / "set/warkop@1/set.json", tmp_path / "set/warkop@1") if (ROOT / "set/warkop@1/set.json").is_file() else None
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/catalog.json").write_text('{"categories": [], "assets": {"set/warkop@1": {"approved": true}}}', "utf8")
    for m in (assets, asset_jobs, asset_pictures, characters, world):
        monkeypatch.setattr(m, "ROOT", tmp_path)
    monkeypatch.setattr(look, "DIR", tmp_path / "styles")
    monkeypatch.setattr(look, "CHOICE", tmp_path / "styles/default.json")
    monkeypatch.setattr(asset_pictures, "start", lambda retry=False: False)
    monkeypatch.setattr(asset_pictures, "draw", lambda items: [])
    monkeypatch.setattr(world_work, "has_blender", lambda: False)
    monkeypatch.setattr(world_work, "launch", lambda id_: {"ok": True})
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    return tmp_path


def answers(monkeypatch, *L):
    seen, L = [], list(L)

    def call(messages, tools=None, max=0):
        seen.append(messages)
        return {"content": json.dumps(L.pop(0))}, {"rupiah": 5, "stop_reason": "stop"}
    monkeypatch.setattr(llm, "call", call)
    return seen


def built(monkeypatch, build=BUILD) -> str:
    answers(monkeypatch, IDEAS, build)
    r = world_work.ideas({"about": "hotel"})
    id_ = world_work.create({"key": r["key"], "pick": 1})["id"]
    video.write(world_work._file(id_), {"run": "r", "status": "running", "start": time.time(), "pid": None})
    world_work.run(id_, "r")
    assert json.loads(world_work._file(id_).read_text("utf8"))["status"] == "done"
    return id_


def test_lots_differ_and_respect_wishes():
    L = [json.dumps(world_work.draw_lots(str(i), 3)) for i in range(100)]
    assert len(set(L)) == 100
    assert all(x["tone"] == "hangat" and "hewan" in x["cast"] for x in world_work.draw_lots("1", 3, "hangat", "hewan"))


def test_drawn_names_are_clean_and_rarely_shared():
    L = [world_work.draw_names(str(i), 14) for i in range(300)]
    assert all(len(set(x)) == 14 and not any(world_work.RUDE.search(n.lower()) for n in x) for x in L)
    assert world_work.draw_names("1", 5, [L[1][0]])[0] != L[1][0]
    shared = [len(set(a) & set(b)) for a, b in zip(L, L[1:])]
    assert sum(shared) / len(shared) < 0.3


def test_build_makes_people_style_and_voice(monkeypatch):
    id_ = built(monkeypatch)
    W = world.read(id_)
    assert W["title"] == "Hotel Kabut" and len(W["characters"]) == 4 and W["tone"] == "datar"
    assert look._load(W["style"])["title"] == "Hotel Kabut"
    voices = [assets._read(assets.source("character", k))["voice"]["dalang"] for k in W["characters"]]
    assert len(set(voices)) == 4 and all(v[0] == "F" for v in voices)
    assert world.active() == ""  # the owner has to say so


def test_mistakes_go_back_with_the_choices(monkeypatch):
    bad = json.loads(json.dumps(BUILD))
    bad["cast"][0]["brief"]["species"] = "bebekk"
    seen = answers(monkeypatch, bad, BUILD)
    B, cost = world_work._ask([{"role": "user", "content": "x"}], world_work.check_build)
    assert cost == 10 and "bebek" in seen[1][-1]["content"] and len(B["cast"]) == 4


def test_scope_limits_what_agents_find(monkeypatch):
    D = {"raka@1": 1, "x@1": 2}
    assert world.limited("characters", D) == D
    id_ = built(monkeypatch)
    world.use(id_)
    W = world.read(id_)
    everyone = {k: 1 for k in assets.ids("character")}
    assert set(assets.offered("characters", everyone)) == set(W["characters"])
    assert set(assets.offered("set", {"warkop@1": 1})) == {"warkop@1"}  # no place of its own yet
    assert look.default() == W["style"]
    monkeypatch.setenv(world.SCOPE, "-")  # an older video keeps the shared examples
    assert "raka@1" in assets.offered("characters", everyone) and look.default() != W["style"]


def test_choosing_a_style_inside_a_world_stays_there(monkeypatch):
    id_ = built(monkeypatch)
    before = look.default()
    world.use(id_)
    look.post("/default", {"id": "jernih@1"})
    assert world.read(id_)["style"] == "jernih@1"
    world.use("")
    assert look.default() == before


def test_reshape_overwrites_until_used_then_makes_a_version(monkeypatch):
    id_ = built(monkeypatch)
    who = world.read(id_)["characters"][0]
    old = assets._read(assets.source("character", who))
    assert world.reshape(id_, {"card": who})["card"] == who
    new = assets._read(assets.source("character", who))
    assert new["head"] != old["head"] or new["clothes"] != old["clothes"]
    assert new["name"] == old["name"] and new["voice"] == old["voice"]
    world.use(id_)
    assert world.reshape(id_, {"card": who})["card"] == who and assets.status("character", who) == "approved"
    monkeypatch.setattr(assets, "usage", lambda: {f"character/{who}": {"videos": ["x"]}})
    r = world.reshape(id_, {"card": who, "brief": {"hat": "peci"}})
    assert r["card"] == who.replace("@1", "@2") and r["card"] in world.read(id_)["characters"] and who not in world.read(id_)["characters"]
    assert assets.status("character", r["card"]) == "approved"
    with pytest.raises(ValueError, match="tidak ada"):
        world.reshape(id_, {"card": r["card"], "brief": {"hat": "helm terbang"}})


def test_persona_changes_without_a_new_drawing(monkeypatch):
    id_ = built(monkeypatch)
    who = world.read(id_)["characters"][0]
    old = assets._read(assets.source("character", who))
    world.reshape(id_, {"card": who, "persona": {"name": "Wepi", "voice": "M2"}, "brief": world.read(id_)["people"][who]["brief"]})
    new = assets._read(assets.source("character", who))
    assert new["name"] == "Wepi" and new["voice"]["dalang"] == "M2" and new["head"] == old["head"] and new["clothes"] == old["clothes"]
    for p in ({"name": ""}, {"voice": "Z9"}):
        with pytest.raises(ValueError):
            world.reshape(id_, {"card": who, "persona": p})


def test_members_save_and_delete(monkeypatch):
    id_ = built(monkeypatch)
    world.members(id_, {"kind": "character", "asset": "raka@1", "action": "add"})
    assert "raka@1" in world.read(id_)["characters"]
    for k in world.read(id_)["characters"][1:]:
        world.members(id_, {"kind": "character", "asset": k, "action": "remove"})
    with pytest.raises(ValueError, match="paling sedikit satu"):
        world.members(id_, {"kind": "character", "asset": world.read(id_)["characters"][0], "action": "remove"})
    world.save(id_, {"title": "Losmen", "rules": ["a", " ", "b"]})
    assert world.read(id_)["rules"] == ["a", "b"]
    with pytest.raises(ValueError, match="kosong"):
        world.save(id_, {"title": " "})
    people = world.read(id_)["characters"]
    world.use(id_)
    world.delete(id_)
    assert world.ids() == [] and world.active() == "" and all(assets.source("character", k) for k in people)


def test_briefing_names_earlier_videos(monkeypatch, own_folder):
    id_ = built(monkeypatch)
    (own_folder / "video/satu").mkdir(parents=True)
    (own_folder / "video/satu/notes.json").write_text(json.dumps({"world": id_, "title": "Kunci yang Hilang"}), "utf8")
    t = world.briefing(id_)
    assert "Kunci yang Hilang" in t and "lonceng berbunyi" in t and "kekerasan" in t
    assert world.briefing("") == world.briefing("tidak-ada") == ""


def test_expired_pick_and_strange_ids_are_refused(monkeypatch):
    answers(monkeypatch, IDEAS)
    r = world_work.ideas({})
    for j in ({"key": "x", "pick": 0}, {"key": r["key"], "pick": 3}, {"key": r["key"], "pick": True}, {"key": r["key"]}):
        with pytest.raises(ValueError, match="kedaluwarsa"):
            world_work.create(j)
    for k in ("../x", "active", "", "A"):
        with pytest.raises(LookupError):
            world.read(k)
    assert world.post("/../x/delete", {}) is None


def test_a_job_that_died_says_so(monkeypatch):
    id_ = built(monkeypatch)
    video.write(world_work._file(id_), {"run": "z", "status": "running", "start": time.time() - 60, "pid": 999999999})
    assert world_work.state(id_)["status"] == "failed"
    world_work.cancel(id_)
    assert world_work._mark(id_, "z", status="done") is False


def test_new_assets_join_the_world(monkeypatch):
    id_ = built(monkeypatch)
    world.add_asset(id_, "set", "warkop@1")
    world.add_asset(id_, "set", "warkop@1")
    world.add_asset("hilang", "set", "warkop@1")
    assert world.read(id_)["sets"] == ["warkop@1"]


def test_studio_grows_a_card_from_a_brief(monkeypatch):
    R = {"kind": "character", "sentence": "bebek satpam", "created": 1}
    k = asset_jobs._grown({"species": "bebek", "outfit": "kerja", "hat": "topi"}, R)
    assert characters.check({**k, "id": "uji@1", **{n: "x" for n in ("name", "role", "traits", "speaking_style")}, "catchphrases": [], "voice": {"dalang": "M1"}}) == []
    assert k["face"]["nose"]["kind"] == "beak"


def test_an_agent_that_starts_by_itself_hears_about_the_world(monkeypatch, own_folder):
    monkeypatch.setattr(video, "VIDEO", own_folder / "video")
    id_ = built(monkeypatch)
    world.use(id_)
    r = tools.start("lewat-mcp", "cerita tentang payung")
    assert "lonceng berbunyi" in json.dumps(r, ensure_ascii=False)
    assert json.loads((own_folder / "video/lewat-mcp/notes.json").read_text("utf8"))["world"] == id_
