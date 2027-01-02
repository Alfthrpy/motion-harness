"""Who looks at the pictures: nobody, a model, or the owner (SPEC-024). No render, no voice, no LLM."""
import json
import os
import time

import pytest
from PIL import Image
from stage import agent, app, environment, eyes, llm, review, server, video
from stage.environment import ROOT

ID = "mata"
A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
REPLY = '```json\n{"answer": "Ya.", "panels": [{"t": 1, "seen": "meja", "problem": "gelas terpotong di kiri"}, {"t": 2, "seen": "orang", "problem": "-"}]}\n```'


@pytest.fixture(autouse=True)
def own_hosts(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(environment, "ROOT", tmp_path)  # no .env of the owner
    for k in ("STAGE_EYES", "LLM_VISION_MODEL", "LLM_MODEL"):
        monkeypatch.delenv(k, raising=False)
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    asked = []

    def frames(id_, times, line=None, sheet=True):
        asked.append(times)
        F = []
        for i, _ in enumerate(times):
            F.append(str(tmp_path / f"{i}.png"))
            Image.new("RGB", (54, 96), (i * 9 % 255, 90, 90)).save(F[-1])
        return {"frame": F, "warnings": []}
    monkeypatch.setattr(video, "preview", frames)
    monkeypatch.setattr(review, "preview", frames)
    return asked


def _ready(sight, mode="brief"):
    server.start(ID, "lucu")
    review.set_mode(ID, mode)
    review.set_eyes(ID, sight)
    server.write_direction(ID, A)
    _voice()
    if "story" in review.order(review.read(ID)):
        review.submit(ID, "story")
        review.decide(ID, True)


def _voice():
    d, t, L = video.folder(ID), 0.0, []
    for i, s in enumerate(A["scenes"]):
        for j, b in enumerate(s["lines"]):
            L.append({"at": f"scenes[{i}].lines[{j}]", "start": t, "end": t + 2, "text": b.get("text", ""), "character": b.get("character", "")})
            t += 2
    video.write(d / "plan.json", {"lines": L, "total_duration": t})
    (d / "audio.wav").write_bytes(b"x")
    os.utime(d / "direction.json", (time.time() - 30,) * 2)
    return L


def _step():
    return server.start(ID)["next_step"]


def test_nothing_changes_without_a_choice():
    _ready("none")
    assert review.order(review.read(ID)) == ["story", "draft"] and "render('draft')" in _step()
    with pytest.raises(ValueError, match="tanpa penglihatan"):
        eyes.look(ID)


def test_default_follows_settings(monkeypatch):
    monkeypatch.setenv("STAGE_EYES", "owner")
    server.start(ID, "lucu")
    assert review.read(ID)["eyes"] == "owner"
    monkeypatch.setenv("STAGE_EYES", "ngawur")
    assert eyes.default() == "none"


def test_model_reports_and_cost_counts(monkeypatch, own_hosts):
    _ready("model")
    monkeypatch.setenv("LLM_VISION_MODEL", "model-mata")
    sent = []
    monkeypatch.setattr(llm, "call", lambda m, **k: (sent.append((m, k)), ({"content": REPLY}, {"rupiah": 7.0}))[1])
    assert "look(" in _step()
    h = eyes.look(ID, "gelasnya utuh?")
    content = sent[0][0][1]["content"]
    assert sent[0][1]["name"] == "model-mata" and "gelasnya utuh?" in content[0]["text"] and next(b["text"] for b in A["scenes"][0]["lines"] if b.get("text")) in content[0]["text"]
    assert content[1]["image_url"]["url"].startswith("data:image/jpeg;base64,")
    assert h["problems"] == 1 and "problem" not in h["panels"][1] and agent.spending(ID) == 7
    assert "look(question" not in _step(), "sekali lihat cukup bila tidak ada yang berubah"
    eyes.look(ID, line="0.1")
    assert len(own_hosts[-1]) == 6 and own_hosts[-1][0] == 2 and own_hosts[-1][-1] == 4
    with pytest.raises(ValueError, match='"9.9" tidak ada'):
        eyes.look(ID, line="9.9")


def test_looking_has_an_end(monkeypatch):
    _ready("model")
    monkeypatch.setattr(llm, "call", lambda m, **k: ({"content": "prosa biasa"}, {"rupiah": None}))
    for _ in range(eyes.MAX_LOOKS):
        assert eyes.look(ID)["answer"] == "prosa biasa"
    with pytest.raises(ValueError, match="Lanjutkan"):
        eyes.look(ID)


def test_blind_model_does_not_stop_the_work(monkeypatch):
    _ready("model")

    def refuse(*a, **k):
        raise RuntimeError("LLM menolak permintaan (HTTP 400)")
    monkeypatch.setattr(llm, "call", refuse)
    with pytest.raises(ValueError, match="Lanjutkan tanpa melihat"):
        eyes.look(ID)
    assert "render('draft')" in _step()


@pytest.mark.parametrize("mode", ["brief", "free"])
def test_owner_is_the_eyes(mode, own_hosts):
    _ready("owner", mode)
    assert "ask=" in _step()
    with pytest.raises(ValueError, match="papan cerita belum disetujui"):
        server.render(ID)
    with pytest.raises(ValueError, match="pemilik yang menjadi matamu"):
        eyes.look(ID)
    for bad in ([{"line": "9.9", "question": "x"}], [{"line": "0.0"}], ["x"]):
        with pytest.raises(ValueError):
            review.submit(ID, "board", bad)
    review.submit(ID, "board", [{"line": "0.0", "question": "Gelasnya kelihatan?"}])
    v, n = review.read(ID)["versions"][-1], len(_plan())
    assert v["ask"][0]["line"] == "0.0" and len(v["frames"]) == len(own_hosts[-1]) == 3 * n
    D = app.details(ID)
    assert D["stage"] == "board" and D["eyes"] == "owner" and [x["id"] for x in D["order"]] == (["story", "board", "draft"] if mode == "brief" else ["board"])
    review.add_note(ID, "Gelasnya lepas", "0.0", 0.5)
    review.decide(ID, False)
    assert "submit(stage='board')" in _step() and "module_code" not in review.for_agent(ID)[0]
    review.answer_note(ID, 1, "Digambar ulang")
    review.submit(ID, "board")
    review.decide(ID, True)
    assert "render('draft')" in _step()
    if mode == "free":
        review.guard(ID, "final")  # nobody asked to see the draft
    else:
        with pytest.raises(ValueError, match="draf belum disetujui"):
            review.guard(ID, "final")


def _plan():
    return video.load(ID, "plan.json")["lines"]


def test_agent_only_gets_look_with_a_model(monkeypatch):
    for sight in eyes.EYES:
        _ready(sight) if sight == "none" else review.set_eyes(ID, sight)
        seen = []
        monkeypatch.setattr(llm, "call", lambda m, tools: (seen.append(([t["function"]["name"] for t in tools], m[0]["content"])), ({"content": "x"}, {"tokens_in": 1, "exit": 1, "rupiah": 1.0, "stop_reason": "stop"}))[1])
        agent.run_agent(ID, steps=1)
        assert ("look" in seen[0][0]) == (sight == "model") and agent.SIGHT[sight] in seen[0][1]


def test_changed_module_cancels_approval(tmp_path, monkeypatch):
    """The picture of a module is part of what the owner approved."""
    monkeypatch.setattr(review, "ROOT", tmp_path)
    (tmp_path / "modules").mkdir()
    (tmp_path / "modules/gelas.js").write_text("1")
    server.start(ID, "lucu")
    video.write(video.folder(ID) / "direction.json", {"scenes": [{"lines": [], "modules": [{"name": "gelas"}]}]})
    old = review.fingerprint(ID, "draft")
    (tmp_path / "modules/gelas.js").write_text("2")
    assert review.fingerprint(ID, "draft") != old
    with review._edit(ID) as T:
        T["notes"] = [{"no": 1, "stage": "board", "line": "", "content": "geser", "status": "terbuka", "round_no": 1, "history": []}]
    assert review.for_agent(ID)[0]["module_code"] == {"gelas": "2"}, "tanpa kode lama, agen menggambar ulang semuanya"


def test_reported_problems_hold_the_draft_once(monkeypatch):
    """The eye saw four overlaps and the agent rendered anyway."""
    _ready("model")
    monkeypatch.setattr(server.tools, "render", lambda *a: {"ok": True})
    answer = {"content": REPLY}
    monkeypatch.setattr(llm, "call", lambda m, **k: (answer, {"rupiah": 1}))
    with pytest.raises(ValueError, match="belum pernah dilihat"):
        server.render(ID)
    eyes.look(ID)
    assert "Perbaiki seen_problems" in _step()
    with pytest.raises(ValueError, match="gelas terpotong di kiri"):
        server.render(ID)
    assert server.render(ID) == {"ok": True}, "mata bisa keliru, jadi agen boleh bersikeras"
    d = video.folder(ID)
    video.write(d / "plan.json", {**video.load(ID, "plan.json"), "x": 1})
    with pytest.raises(ValueError, match="berubah sejak terakhir dilihat"):
        server.render(ID)
    answer["content"] = '{"answer": "Aman", "panels": [{"t": 1, "seen": "meja", "problem": ""}]}'
    eyes.look(ID)
    assert server.render(ID) == {"ok": True}


def test_module_of_another_video_is_not_overwritten(tmp_path, monkeypatch):
    from stage import modules
    monkeypatch.setattr(modules, "ROOT", tmp_path)
    (tmp_path / "modules").mkdir()
    (tmp_path / "modules/gelas.json").write_text('{"purpose": "x"}')
    for v in ("satu", "dua"):
        video.write(video.folder(v) / "direction.json", {"scenes": [{"lines": [], "modules": [{"name": "gelas"}]}]})
    assert modules.users("gelas") == ["dua", "satu"]
    send = lambda: modules.create_module("gelas", "export function build(api, data) { return { draw(t) {} }; }", {"purpose": "y", "content": "", "example": {}}, replace=True)
    monkeypatch.setattr(modules, "trial", lambda *a: {"passed": False, "error": ["sampai di uji"]})
    for me in ("", "satu"):
        monkeypatch.setattr(modules, "WORKING_ON", me)
        with pytest.raises(modules.ModuleError, match="dipakai video lain"):
            send()
    video.write(video.folder("dua") / "direction.json", {"scenes": []})
    with pytest.raises(modules.ModuleError, match="sampai di uji"):
        send()


def test_holding_back_has_an_end(monkeypatch):
    """Every edit gives a new picture, and each one used to hold the draft again: 40 steps and no video."""
    _ready("model")
    monkeypatch.setattr(server.tools, "render", lambda *a: {"ok": True})
    d = video.folder(ID)
    for i in range(eyes.MAX_HOLDS):
        video.write(d / "plan.json", {**video.load(ID, "plan.json"), "x": i})
        with pytest.raises(ValueError):
            server.render(ID)
    video.write(d / "plan.json", {**video.load(ID, "plan.json"), "x": "lagi"})
    assert server.render(ID) == {"ok": True}
