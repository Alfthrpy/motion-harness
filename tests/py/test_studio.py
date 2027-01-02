"""Asset studio: sorting, status, trash, generation, and the fences around it. No render, no LLM, no Blender."""
import http.client
import json
import shutil
import threading
import time

import pytest
from stage import app, asset_jobs, asset_pictures, assets, characters, llm, modules, music, studio, tools, video
from stage.environment import ROOT

CARD = {k: v for k, v in json.loads((ROOT / "characters/ayu@3.json").read_text("utf8")).items() if k not in ("id", "approved_at")}
GESTURE = {"name": "kepleset", "purpose": "kaget lalu seimbang", "summary": "Kaget sebentar.", "steps": [{"body": {"tilt": 8}, "duration": 0.6}, {"body": {}, "duration": 0.6}]}


@pytest.fixture(autouse=True)
def own_folder(tmp_path, monkeypatch):
    """A small copy of the library, so nothing in the real one can change."""
    for d in ("characters", "library", "examples"):
        shutil.copytree(ROOT / d, tmp_path / d)
    for d in ("warkop@1", "taman@1"):
        (tmp_path / "set" / d).mkdir(parents=True)
        for f in (ROOT / "set" / d).glob("*.json"):
            shutil.copy(f, tmp_path / "set" / d)
    for f in tmp_path.glob("characters/ayu@*.json"):  # the owner may approve or add versions in the real library
        if int(f.stem[4:]) > 3:
            f.unlink()
    f = tmp_path / "characters/ayu@3.json"
    f.write_text(json.dumps({**CARD, "id": "ayu@3"}), "utf8")
    (tmp_path / "engine").mkdir()
    shutil.copy(ROOT / "engine/props.js", tmp_path / "engine")
    (tmp_path / "assets").mkdir()
    (tmp_path / "assets/catalog.json").write_text(json.dumps({"categories": [], "assets": {"set/warkop@1": {"approved": True}}}), "utf8")
    for m in (assets, asset_jobs, asset_pictures, characters, modules):
        monkeypatch.setattr(m, "ROOT", tmp_path)
    monkeypatch.setattr(music, "OWN_DIR", tmp_path / "music")
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(asset_pictures, "start", lambda retry=False: False)
    monkeypatch.setattr(asset_pictures, "draw", lambda items: [])
    monkeypatch.setattr(characters, "sheet", lambda *a, **k: {"file": "x.png"}, raising=False)
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    monkeypatch.setattr(llm, "model", lambda: "muse-ember-1-1")
    return tmp_path


def _llm(monkeypatch, *answers, rupiah=10.0):
    seen = []

    def call(messages, tools=None, max=0):
        seen.append((messages, max))
        a = answers[min(len(seen), len(answers)) - 1]
        a_, c = llm.PRICES["muse-ember-1-1"]
        most = (sum(len(m["content"]) for m in messages) / 3 * a_ + max * c) / 1e6  # a real provider stops at max tokens
        return {"content": a if isinstance(a, str) else f"```json\n{json.dumps(a)}\n```"}, {"rupiah": min(rupiah, most), "stop_reason": "stop"}
    monkeypatch.setattr(llm, "call", call)
    return seen


def _job(monkeypatch, kind, sentence="apa saja boleh", base="", limit=500):
    """Runs a job in this process, like `python -m stage.asset_jobs` does."""
    monkeypatch.setattr(asset_jobs.subprocess, "Popen", lambda *a, **k: type("P", (), {"pid": -1})())
    monkeypatch.setattr(asset_jobs.Job, "watch", lambda self: None)
    monkeypatch.setitem(tools._CHILDREN, -1, None)
    id_ = asset_jobs.start({"kind": kind, "sentence": sentence, "base": base, "limit": limit})["id"]
    asset_jobs.Job(id_).run()
    return asset_jobs.state(id_)


def _by_key():
    return {x["key"]: x for x in assets.listing()}


# ------------------------------------------------------------- sorting
def test_every_kind_is_listed_with_status_and_usage(own_folder):
    L = _by_key()
    assert {x["kind"] for x in L.values()} == {"character", "set", "gesture", "music", "prop", "furniture"}
    assert L["character/raka@1"]["status"] == "approved" and L["character/ayu@3"]["status"] == "waiting"
    assert L["set/warkop@1"]["status"] == "approved" and L["set/taman@1"]["status"] == "waiting"
    d = own_folder / "video/satu"
    d.mkdir(parents=True)
    shutil.copy(ROOT / "examples/kopi-utang.json", d / "direction.json")
    assert _by_key()["set/warkop@1"]["used"] == 1
    assert assets.detail("set", "warkop@1")["videos"][0]["id"] == "satu"


def test_categories_and_labels_do_not_touch_asset_files(own_folder):
    before = {f: f.read_bytes() for f in [*own_folder.glob("characters/*"), *own_folder.glob("library/**/*.json"), *own_folder.glob("set/**/*.json")]}
    k = assets.edit_category("create", name="  Keluarga   Raka ")
    k2 = assets.edit_category("create", name="Kantor")
    assert k["name"] == "Keluarga Raka"
    with pytest.raises(ValueError, match="sudah ada"):
        assets.edit_category("create", name="kantor")
    assets.organise(["character/raka@1", "set/warkop@1"], {"add": [k["id"], k2["id"]], "favorite": True})
    assets.organise(["character/raka@1"], {"name": "Si Raka", "note": "tokoh utama"})
    x = _by_key()["character/raka@1"]
    assert (x["name"], x["original_name"], x["favorite"], x["categories"]) == ("Si Raka", "Raka", True, [k["id"], k2["id"]])
    assets.edit_category("rename", k["id"], "Rumah")
    assets.edit_category("delete", k2["id"])
    assert _by_key()["set/warkop@1"]["categories"] == [k["id"]] and _by_key()["set/warkop@1"]["status"] == "approved"
    assets.organise(["character/raka@1"], {"name": "", "note": "", "favorite": False, "remove": [k["id"]]})
    assert "character/raka@1" not in assets.read_catalog()["assets"]  # no empty leftovers in the tracked file
    assert before == {f: f.read_bytes() for f in before}


@pytest.mark.parametrize("keys,change", [(["character/tidak_ada@1"], {"favorite": True}), (["character/../../.env"], {"favorite": True}), ([], {"favorite": True}), (["character/raka@1"], {"approved": True}), (["character/raka@1"], {"origin": {}}), (["character/raka@1"], {"add": ["k9"]}), (["character/raka@1", "character/nina@1"], {"name": "x"}), (["character/raka@1"], {"name": "x" * 61})])
def test_bad_sorting_is_rejected(keys, change):
    with pytest.raises((ValueError, LookupError)):
        assets.organise(keys, change)


def test_parallel_changes_are_all_kept():
    T = [threading.Thread(target=assets.edit_category, args=("create",), kwargs={"name": f"Kategori {i}"}) for i in range(12)]
    [t.start() for t in T]
    [t.join() for t in T]
    L = assets.read_catalog()["categories"]
    assert len(L) == 12 and len({x["id"] for x in L}) == 12


def test_hidden_assets_are_not_offered_but_stay_valid(own_folder):
    D = {"raka@1": {}, "nina@1": {}}
    assets.organise(["character/nina@1", "music/jalan_kaki"], {"hidden": True})
    assert list(assets.offered("characters", D)) == ["raka@1"]
    assert "jalan_kaki" not in json.dumps(assets.offered("music", {"jalan_kaki": {}, "mood": {"santai": {"songs": {"jalan_kaki": 1, "lain": 2}}}}))
    assert assets.source("character", "nina@1").is_file()
    catalog = own_folder / "assets/catalog.json"
    catalog.write_text("{rusak", "utf8")
    assert assets.offered("characters", D) == D  # a broken catalog must not stop an agent
    with pytest.raises(ValueError, match="rusak"):
        assets.edit_category("create", name="x")
    assert catalog.read_text("utf8") == "{rusak"


# ------------------------------------------------------------- approval and trash
def test_only_unused_unapproved_studio_assets_can_be_deleted(own_folder, monkeypatch):
    with pytest.raises(ValueError, match="buatan studio"):
        assets.delete("character", "ayu@3")
    _llm(monkeypatch, {"head": {"blush": "#ff0000"}})
    assert _job(monkeypatch, "character", base="ayu@3")["result"] == "character/ayu@4"
    f = own_folder / "characters/ayu@4.json"
    content = f.read_bytes()
    d = own_folder / "video/v"
    d.mkdir(parents=True)
    (d / "direction.json").write_text(json.dumps({"characters": [{"card": "ayu@4"}]}), "utf8")
    with pytest.raises(ValueError, match="dipakai"):
        assets.delete("character", "ayu@4")
    shutil.rmtree(d)
    t = assets.delete("character", "ayu@4")["trash"]
    assert not f.exists() and "character/ayu@4" not in _by_key()
    assert asset_jobs._next_version("character", "ayu@3") == 5  # a restore never meets a new asset
    assert assets.restore(t) == {"key": "character/ayu@4"} and f.read_bytes() == content
    assert _by_key()["character/ayu@4"]["studio"]
    assets.approve("character", "ayu@4")
    with pytest.raises(ValueError, match="disetujui"):
        assets.delete("character", "ayu@4")


def test_approval_is_the_same_as_the_command(own_folder):
    assets.approve("character", "ayu@3")
    assert json.loads((own_folder / "characters/ayu@3.json").read_text("utf8"))["approved_at"]
    assets.approve_by_name("taman@1")
    assert assets.status("set", "taman@1") == "approved"
    with pytest.raises(ValueError):
        assets.approve_by_name("tidak_ada@1")


# ------------------------------------------------------------- generation
def test_variation_makes_a_new_version_and_keeps_the_old(own_folder, monkeypatch):
    old = (own_folder / "characters/ayu@3.json").read_bytes()
    _llm(monkeypatch, {"head": {"blush": "#ff0000"}, "summary": "Pipinya lebih merah."})
    K = _job(monkeypatch, "character", "pipinya merah", "ayu@3")
    assert (K["status"], K["result"], K["cost"]) == ("done", "character/ayu@4", 10)
    assert (own_folder / "characters/ayu@3.json").read_bytes() == old
    new = json.loads((own_folder / "characters/ayu@4.json").read_text("utf8"))
    assert new["head"]["blush"] == "#ff0000" and new["name"] == "Ayu" and "approved_at" not in new
    assert assets.detail("character", "ayu@4")["origin"]["from"] == "ayu@3"
    assert "ayu@4" not in assets.offered("characters", {"ayu@4": {}})  # waits for the owner


def test_errors_go_back_to_the_model(monkeypatch):
    seen = _llm(monkeypatch, "maaf, tidak bisa", {**GESTURE, "steps": GESTURE["steps"][:1]}, GESTURE)
    K = _job(monkeypatch, "gesture")
    assert K["status"] == "done" and K["round"] == 3 and K["cost"] == 30
    assert "minimal 2 langkah" in seen[2][0][-1]["content"]
    assert assets.status("gesture", "kepleset") == "waiting"


def test_gives_up_in_plain_words(own_folder, monkeypatch):
    before = sorted((own_folder / "characters").iterdir())
    _llm(monkeypatch, {"name": "Joko", "head": "bulat"})
    K = _job(monkeypatch, "character")
    assert K["status"] == "failed" and K["round"] == asset_jobs.ROUNDS and "Coba kalimat yang lebih sederhana" in K["error"] and K["technical"]
    assert sorted((own_folder / "characters").iterdir()) == before
    assert [x["id"] for x in asset_jobs.listing()] == [K["id"]]
    asset_jobs.control(K["id"], "dismiss")
    assert asset_jobs.listing() == []


def test_cost_never_passes_the_limit(monkeypatch):
    seen = _llm(monkeypatch, "bukan json", rupiah=10 ** 6)  # always as expensive as the answer length allows
    K = _job(monkeypatch, "gesture", limit=300)
    assert K["status"] == "failed" and 200 < K["cost"] <= 300
    assert seen[0][1] == asset_jobs.MAX_TOKENS > seen[-1][1]  # the last answer had to fit the money that was left
    monkeypatch.setattr(asset_jobs, "MIN_TOKENS", asset_jobs.MAX_TOKENS)
    K = _job(monkeypatch, "gesture", limit=300)
    assert "Batas biaya Rp300 tercapai" in K["error"] and K["cost"] <= 300


def test_set_is_built_beside_the_library_and_retry_costs_nothing(own_folder, monkeypatch):
    from stage.factory import set as factory
    monkeypatch.setattr(asset_jobs, "_need_blender", lambda: None)
    layout = {k: v for k, v in json.loads((ROOT / "library/layouts/warkop.json").read_text("utf8")).items() if k != "id"} | {"name": "Bengkel Jaya"}
    seen = _llm(monkeypatch, layout)

    def broken(d, samples, target_dir):
        target_dir.mkdir()
        raise RuntimeError("Blender mati")
    monkeypatch.setattr(factory, "build", broken)
    K = _job(monkeypatch, "set", "bengkel")
    assert K["status"] == "failed" and "tanpa biaya" in K["error"] and not (own_folder / "set/bengkel_jaya@1").exists()

    def works(d, samples, target_dir):
        target_dir.mkdir()
        for n in ("set.json", "layout.json"):
            (target_dir / n).write_text(json.dumps({**d, "points": {}}), "utf8")
        return {}
    monkeypatch.setattr(factory, "build", works)
    new = asset_jobs.control(K["id"], "retry")["id"]
    asset_jobs.Job(new).run()
    assert asset_jobs.state(new)["result"] == "set/bengkel_jaya@1" and len(seen) == 1
    assert assets.status("set", "bengkel_jaya@1") == "waiting"


def test_set_variation_only_changes_what_was_asked():
    old = json.loads((ROOT / "set/warkop@1/layout.json").read_text("utf8"))
    name = old["props"][-1]["name"]
    new, changed = asset_jobs.merge_layout(old, {"name": "Warkop Biru", "remove": [name]})
    assert new["name"] == "Warkop Biru" and len(new["props"]) == len(old["props"]) - 1 and changed == [f"-{name}", "name"]
    assert new["points"] == old["points"]
    with pytest.raises(ValueError, match="tidak ada di denah"):
        asset_jobs.merge_layout(old, {"remove": ["naga"]})


def test_things_on_a_wall_must_not_overlap():
    layout = json.loads((ROOT / "library/layouts/warkop.json").read_text("utf8"))
    assert asset_jobs._on_the_same_spot(layout) == []
    L = [x for x in layout["props"] if x["position"]["relation"] == "on_wall"]
    L[1]["position"] = dict(L[0]["position"])
    assert "bertumpuk di dinding" in asset_jobs._on_the_same_spot(layout)[0]


def test_sets_do_not_hold_up_quick_jobs(own_folder, monkeypatch):
    monkeypatch.setattr(asset_jobs, "_need_blender", lambda: None)
    monkeypatch.setattr(asset_jobs.subprocess, "Popen", lambda *a, **k: type("P", (), {"pid": -1})())
    monkeypatch.setitem(tools._CHILDREN, -1, None)
    monkeypatch.setattr(asset_jobs.time, "sleep", lambda s: pytest.fail("had to wait"))
    asset_jobs.start({"kind": "set", "sentence": "bengkel motor"})
    d = own_folder / "out/asset-jobs/99990101-000000-ffff"  # later than every other job
    d.mkdir()
    (d / "request.json").write_text(json.dumps({"kind": "gesture", "created": 0}), "utf8")
    asset_jobs.Job(d.name).wait_for_turn()


def test_extra_is_free_and_needs_no_key(monkeypatch):
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    monkeypatch.setattr(llm, "call", lambda *a, **k: pytest.fail("an extra must not call the LLM"))
    K = _job(monkeypatch, "extra")
    assert K["status"] == "done" and K["result"] == "character/figuran1@1" and K["cost"] == 0
    with pytest.raises(ValueError, match="kunci LLM belum diisi"):
        asset_jobs.start({"kind": "gesture", "sentence": "melompat tinggi"})
    assert "ayu@4" in studio.get("/message", {"kind": "character", "base": "ayu@3", "sentence": "rambut pendek"})["message"]


def test_job_state_survives_without_its_process(own_folder, monkeypatch):
    monkeypatch.setattr(asset_jobs.subprocess, "Popen", lambda *a, **k: type("P", (), {"pid": -1})())
    monkeypatch.setitem(tools._CHILDREN, -1, None)
    id_ = asset_jobs.start({"kind": "gesture", "sentence": "melompat tinggi"})["id"]
    d = own_folder / "out/asset-jobs" / id_
    assert asset_jobs.state(id_)["status"] == "queued"
    (d / "alive").unlink()  # the computer was switched off
    assert asset_jobs.state(id_)["status"] == "failed" and "Coba lagi" in asset_jobs.state(id_)["error"]


# ------------------------------------------------------------- the fences
@pytest.fixture
def web():
    s = app.create_server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = s.server_address[1]

    def ask(how, path, content=None, **head):
        h = http.client.HTTPConnection("127.0.0.1", p, timeout=20)
        K = {"Host": f"localhost:{p}", **({"X-Stage": "1", "Content-Type": "application/json"} if how == "POST" else {}), **{k.replace("_", "-"): v for k, v in head.items()}}
        h.request(how, path, json.dumps(content or {}) if how == "POST" else None, K)
        r = h.getresponse()
        return r.status, r.read()
    yield ask
    s.shutdown()
    s.server_close()


def test_library_over_http(web):
    k, b = web("GET", "/api/assets")
    assert k == 200 and {"assets", "categories", "jobs", "drawing", "trash", "llm"} == set(json.loads(b))
    assert web("GET", "/api/assets/item/character/raka%401")[0] == 200
    assert web("POST", "/api/assets/organise", {"items": ["character/raka@1"], "favorite": True}) == (200, b'{"count": 1}')
    assert web("POST", "/api/assets/organise", {"items": ["character/raka@1"], "favorite": False}, X_Stage="")[0] == 403
    assert web("POST", "/api/assets/approve/character/ayu%403", Origin="https://jahat.example")[0] == 403
    assert web("POST", "/api/assets/generate", {"kind": "gesture", "sentence": "x"})[0] == 400
    assert web("POST", "/api/assets/generate", {"kind": "gesture", "sentence": "melompat", "limit": 10 ** 9})[0] == 400


@pytest.mark.parametrize("path", ["picture/character/..%2f..%2f.env/card", "picture/set/warkop%401/..%2f..%2fset", "picture/character/raka%401/secret", "item/character/..%2f..%2f.env", "item/set/%2fetc", "item/rahasia/x", "item/music/sendiri%2f..%2f..%2f.env", "job/..%2f..%2f.env", "job/20270101-000000-abcd", "picture/module/..%2fapp%2fapp/card", "tidak/ada"])
def test_only_known_places_are_served(web, own_folder, path):
    (own_folder / ".env").write_text("LLM_API_KEY=sangat-rahasia", "utf8")
    k, b = web("GET", f"/api/assets/{path}")
    assert k == 404 and b"rahasia" not in b


def test_writing_cannot_leave_the_library(web, own_folder):
    for path in ("delete/character/..%2f..%2f.env", "approve/set/..%2f..", "job/..%2f.."):
        assert web("POST", f"/api/assets/{path}", {"action": "dismiss"})[0] == 404
    assert web("POST", "/api/assets/restore", {"id": "../../x"})[0] == 404
    assert web("POST", "/api/assets/category", {"action": "create", "name": "<img src=x>"})[0] == 200  # text only; the page never builds HTML from it
