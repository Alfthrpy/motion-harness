"""The owner's stopping points and the local app's fences. No render, no voice, no LLM."""
import http.client
import json
import os
import shutil
import threading
import time

import pytest
from stage import tools, app, environment, llm, server, review, video
from stage.environment import ROOT

ID = "pos"
A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))


@pytest.fixture(autouse=True)
def own_hosts(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    server.start(ID, "funny")
    server.write_direction(ID, A)


def _result():
    """Imitates the results of voice() and render('draft')."""
    d = video.folder(ID)
    for n, t in (("direction.json", 30), ("plan.json", 20), ("audio.wav", 20), ("draft.mp4", 10)):
        if n != "direction.json":
            (d / n).write_bytes(b'{"lines":[]}' if n == "plan.json" else os.urandom(1000))
        os.utime(d / n, (time.time() - t,) * 2)


def _until_draft():
    review.submit(ID, "story")
    review.decide(ID, True)
    _result()
    review.submit(ID, "draft")


def _replace(k, **u):
    i, j = map(int, k.split("."))
    server.write_direction(ID, {**video.load(ID)["scenes"][i]["lines"][j], **u}, k)


def test_agent_cannot_bypass_owner():
    for f in (lambda: server.voice("create", ID), lambda: server.render(ID)):
        with pytest.raises(ValueError, match="cerita belum disetujui"):
            f()
    with pytest.raises(ValueError, match="draf belum disetujui"):
        server.render(ID, "final")
    assert "submit(stage='story')" in server.start(ID)["next_step"]
    review.submit(ID, "story")
    for f in (lambda: server.write_direction(ID, A), lambda: server.voice("create", ID), lambda: review.submit(ID, "story")):
        with pytest.raises(ValueError, match="sedang ditinjau"):
            f()
    assert "BERHENTI" in server.start(ID)["next_step"]
    assert not {"decide", "ganti_mode", "catat", "ulangi", "buka_draf"} & set(server.TOOLS)


def test_approval_lapses_when_content_changes():
    _until_draft()
    review.decide(ID, True)
    review.guard(ID, "final")
    _replace("0.2", emotion="angry")
    with pytest.raises(ValueError, match="sudah berubah sejak disetujui"):
        review.guard(ID, "final")
    assert review.was_approved(review.read(ID), "story"), "cerita cukup disetujui sekali"


def test_cannot_approve_content_that_was_not_watched():
    _until_draft()
    tools.write_direction(ID, {**A["scenes"][0]["lines"][2], "emotion": "angry"}, "0.2")
    with pytest.raises(ValueError, match="berubah setelah diserahkan"):
        review.decide(ID, True)


def test_note_rounds():
    _until_draft()
    with pytest.raises(ValueError, match="minimal satu catatan"):
        review.decide(ID, False)
    c = review.add_note(ID, "kurang marah", "0.2", 3.1)
    review.decide(ID, False)
    N = server.start(ID)["review"]["owner_notes"]
    assert N[0]["notes"] == "kurang marah" and N[0]["current_line"]["text"] == A["scenes"][0]["lines"][2]["text"]
    for ke in range(1, 4):
        _replace("0.2", emotion=["angry", "annoyed", "suspicious"][ke - 1])
        if ke == 1:
            _replace("0.4", emotion="happy")
        _result()
        with pytest.raises(ValueError, match="belum dijawab"):
            review.submit(ID, "draft")
        review.answer_note(ID, c["no"], "emosinya diganti")
        u = {x["line"]: x["requested"] for x in review.submit(ID, "draft")["changed_lines"]}
        assert u == ({"0.2": True, "0.4": False} if ke == 1 else {"0.2": True}), "perubahan di luar catatan harus ketahuan"
        c = review.reopen(ID, c["no"])
        if ke < 3:
            review.decide(ID, False)
    assert c["status"] == "mentok", "putaran keempat tidak ada"
    review.decide(ID, True)
    assert {x["status"] for x in review.read(ID)["notes"]} == {"selesai"}


def test_insert_does_not_mark_every_line_changed():
    B = json.loads(json.dumps(A))
    B["scenes"][0]["lines"].insert(3, {"character": "raka", "text": "Eh."})
    assert review.diff(A, B) == [{"kind": "ditambah", "line": "0.3", "before_change": ""}]


def test_free_mode_and_old_video():
    review.set_mode(ID, "free")
    review.guard(ID, "final")
    review.set_mode(ID, "full")
    review.submit(ID, "story")
    review.decide(ID, True)
    with pytest.raises(ValueError, match="papan cerita belum disetujui"):
        review.guard(ID, "draft")
    (video.folder(ID) / "review.json").unlink()
    review.guard(ID, "final")  # videos made in the terminal stay as before


# ------------------------------------------------------------- app
@pytest.fixture
def web():
    s = app.create_server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = s.server_address[1]

    def ask(how, j, content=None, **head):
        h = http.client.HTTPConnection("127.0.0.1", p, timeout=20)
        K = {"Host": f"localhost:{p}", **({"X-Stage": "1", "Content-Type": "application/json"} if how == "POST" else {}), **{k.replace("_", "-"): v for k, v in head.items()}}
        h.putrequest(how, j, skip_host=True)
        b = json.dumps(content or {}).encode() if how == "POST" else b""
        for k, v in {**K, "Content-Length": str(len(b))}.items():
            h.putheader(k, v.replace("PORT", str(p)))
        h.endheaders(b)
        r = h.getresponse()
        return r.status, r.read(), r.headers
    yield ask
    s.shutdown()
    s.server_close()


def test_other_sites_are_rejected(web):
    assert web("GET", "/api/video")[0] == 200
    assert web("GET", "/api/video", Host="jahat.example:PORT")[0] == 403
    assert web("GET", "/api/video", Origin="https://jahat.example")[0] == 403
    assert web("POST", f"/api/video/{ID}/decide", {"approve": True}, Origin="https://jahat.example")[0] == 403
    assert web("POST", f"/api/video/{ID}/decide", {"approve": True}, X_Stage="")[0] == 403
    assert web("POST", f"/api/video/{ID}/decide", {"approve": True}, Content_Type="text/plain")[0] == 403


def test_only_result_files(web):
    _result()
    content = (video.folder(ID) / "draft.mp4").read_bytes()
    k, b, h = web("GET", f"/berkas/{ID}/draft.mp4", Range="bytes=100-199")
    assert k == 206 and b == content[100:200] and h["Content-Range"] == "bytes 100-199/1000"
    assert web("GET", f"/berkas/{ID}/draft.mp4", Range="bytes=-50")[1] == content[-50:]
    assert web("GET", f"/berkas/{ID}/draft.mp4", Range="bytes=5000-")[0] == 416
    for j in ("direction.json", "../../.env", "..%2f..%2f.env", "versions/../../../.env", "agent.jsonl"):
        assert web("GET", f"/berkas/{ID}/{j}")[0] == 404, j
    for j in ("/berkas/..%2f..%2fetc/draft.mp4", "/../.env", "/api/video/..", "/huruf/../../.env"):
        assert web("GET", j)[0] in (400, 404), j


def test_key_never_leaves(web, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(environment, "ROOT", tmp_path)
    monkeypatch.setattr(app, "_requirements", [{"name": "x", "required": True, "has": True, "info": "", "how": ""}])
    for n in app.KEYS:
        monkeypatch.delenv(n, raising=False)
    (tmp_path / ".env").write_text("LAIN=tetap\n")
    R = "rahasia-uji-987"
    for n in ("LLM_API_KEY", "ELEVENLABS_API_KEY"):
        k, b, _ = web("POST", "/api/key", {"name": n, "value": R})
        assert k == 200 and R.encode() not in b and json.loads(b)[n] is True
    for j in ("/api/requirements", "/api/video", f"/api/video/{ID}"):
        assert R.encode() not in web("GET", j)[1]
    assert "LAIN=tetap" in (tmp_path / ".env").read_text() and (os.name == "nt" or (tmp_path / ".env").stat().st_mode & 0o77 == 0)
    k, b, _ = web("POST", "/api/key", {"name": "LLM_API_KEY", "value": R + "\nPATH=/x"})
    assert k == 400 and R.encode() not in b
    assert web("POST", "/api/key", {"name": "PATH", "value": "x"})[0] == 400
    assert web("POST", "/api/key", {"name": "LLM_BASE_URL", "value": "http://jahat.example"})[0] == 400
    web("POST", "/api/key", {"name": "LLM_API_KEY", "value": ""})
    assert "LLM_API_KEY" not in (tmp_path / ".env").read_text()


def test_from_idea_to_final(web, monkeypatch):
    K = []
    monkeypatch.setattr(app, "_launch", lambda id_, task, *p: K.append((id_, task, p)))
    k, b, _ = web("POST", "/api/video", {"content": "Satpam takut kucing <b>", "duration": "20", "style": "kertas@1"})
    i = json.loads(b)["id"]
    assert k == 200 and i == "satpam-takut-kucing-b" and K == [(i, "agent", ("agent", i))]
    assert web("POST", "/api/video", {"content": "  "})[0] == 400
    K.clear()
    review.submit(ID, "story")
    assert json.loads(web("GET", "/api/video")[1])["video"][0]["id"] == ID, "yang menunggu pemilik paling atas"
    assert web("POST", f"/api/video/{ID}/decide", {"approve": True})[0] == 200 and K[-1][1] == "agent"
    _result()
    review.submit(ID, "draft")
    assert web("POST", f"/api/video/{ID}/notes", {"content": "kurang marah", "line": "0.2"})[0] == 200
    assert web("POST", f"/api/video/{ID}/decide", {"approve": False})[0] == 200 and K[-1][1] == "agent"
    review.answer_note(ID, 1, "sudah")
    review.submit(ID, "draft")
    assert web("POST", f"/api/video/{ID}/decide", {"approve": True})[0] == 200
    assert K[-1] == (ID, "final", ("render", ID, "--mode", "final"))
    assert web("GET", "/api/video/tidak-ada")[0] == 404


def test_builtin_agent_stops_at_review_point(monkeypatch):
    from stage import agent
    shutil.rmtree(video.folder(ID))
    server.start(ID, "funny")
    f = lambda n, **a: {"content": "", "tool_calls": [{"id": n, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}]}
    G = iter([f("start", id=ID), f("render", id=ID), f("start", id="video-lain"), f("write_direction", id=ID, direction=A), {"content": "sudah"}, f("submit", id=ID, stage="story"), {"content": "Silakan dibaca."}])
    P = []
    monkeypatch.setattr(llm, "call", lambda p, d: (P.append(list(p)), (next(G), {"tokens_in": 1, "exit": 1, "rupiah": 10.0, "stop_reason": "stop"}))[1])
    h = agent.run_agent(ID, free=True)
    assert h["result"] == "submitted" and h["rupiah"] == 70 == agent.spending(ID)
    answer = [m["content"] for m in P[-1] if m["role"] == "tool"]
    assert "cerita belum disetujui" in answer[1] and "hanya boleh mengerjakan" in answer[2]
    d = video.folder(ID)
    video.write(d / "notes.json", {**json.loads((d / "notes.json").read_text("utf8")), "rupiah_limit": 60})
    assert "batas biaya" in agent.run_agent(ID, free=True)["result"]


@pytest.mark.skipif(os.name == "nt", reason="memakai grup proses POSIX")
def test_stop_also_kills_render(tmp_path, monkeypatch):
    """The agent's render lives in its own process group; stopping the agent must not leave it behind."""
    import subprocess
    import sys
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    (tmp_path / "out/jobs").mkdir(parents=True)
    P = [subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", ID], start_new_session=True) for _ in range(4)]
    for p in P:
        tools._CHILDREN[p.pid] = p
    video.write(video.folder(ID) / "kerja.json", {"pid": P[0].pid, "what": "agent", "start": 0})
    video.write(tmp_path / f"out/jobs/render-{ID}-draft.json", {"pid": P[1].pid})
    video.write(tmp_path / f"out/jobs/render-{ID}-final.json", {"pid": P[3].pid})
    try:
        app._stop(ID)
        assert P[0].wait(5) and P[1].wait(5) and P[3].wait(5)
        assert P[2].poll() is None, "proses lain tidak boleh ikut mati"
    finally:
        for p in P:
            p.poll() is None and p.kill()


def test_stale_plan_is_rejected():
    _result()
    d = video.folder(ID)
    os.utime(d / "direction.json")
    for f in (video.preview, video.render):
        with pytest.raises(ValueError, match="berubah setelah suara dibuat"):
            f(ID)


def test_owner_changes_music(web, monkeypatch):
    """Approval follows the owner's own music choice; an agent still cannot slip in a change."""
    patched = []
    monkeypatch.setattr(review, "prepare", lambda i: [os.utime(video.folder(i) / n) for n in ("plan.json", "audio.wav")])
    monkeypatch.setattr(review, "replace_audio", lambda i, n: (patched.append(n), (video.folder(i) / n).write_bytes(b"suara baru")))
    _until_draft()
    k, b, _ = web("POST", f"/api/video/{ID}/music", {"song": "jazz"})
    assert k == 400 and b"jazz" in b
    assert web("POST", f"/api/video/{ID}/music", {"song": "pulang"})[0] == 200
    A2 = video.load(ID)
    assert A2["music"] == "pulang" and patched == ["draft.mp4"] and [m["do"] for b in A2["scenes"][-1]["lines"] for m in b.get("music", [])] == ["stop", "in"]
    assert (video.folder(ID) / "versions/2.mp4").read_bytes() == b"suara baru"
    review.decide(ID, True)
    assert json.loads(web("GET", f"/api/video/{ID}")[1])["music"] == "pulang"
    assert len(json.loads(web("GET", "/api/music")[1])["mood"]) == 7
    assert web("GET", "/cuplikan/..%2f..%2f.env")[0] == 404 and web("GET", "/cuplikan/tanpa")[0] == 404


def test_new_script_carries_music_choice(monkeypatch):
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    i = app.create_video({"content": "Kucing jadi satpam", "music": "mystery"})["id"]
    assert '"music": "mystery"' in json.loads((video.folder(i) / "notes.json").read_text("utf8"))["request"]
    with pytest.raises(ValueError, match="tidak ada"):
        app.create_video({"content": "x", "music": "jazz"})


def test_first_draft_gets_everything_at_once(monkeypatch):
    """Guides and materials are given up front, and recording the voice already brings its check."""
    from stage import agent, llm, server
    sent, calls = [], iter([[("voice", {"action": "create"})], []])

    def call(messages, tools_, **k):
        sent.append(json.loads(json.dumps(messages)))
        return {"content": "", "tool_calls": [{"id": "1", "function": {"name": n, "arguments": json.dumps(c)}} for n, c in next(calls)]}, {"rupiah": 1, "stop_reason": "stop"}
    monkeypatch.setattr(llm, "call", call)
    monkeypatch.setitem(server.TOOLS, "voice", lambda **k: {"duration": 9, "next_step": "check()"})
    monkeypatch.setitem(server.TOOLS, "check", lambda id: {"count": 0, "findings": [], "next_step": "render('draft')"})
    (video.folder(ID) / "direction.json").unlink()
    agent.run_agent(ID, steps=2, free=True)
    first, reply = sent[0][0]["content"], json.loads(sent[1][-1]["content"])
    assert "# Menulis arahan" in first and "tidak terasa buatan mesin" in first and "warkop@1" in first and "bu_sari@1" in first
    assert sent[1][0]["content"] in first and len(sent[1][0]["content"]) < len(first) / 3  # not resent once the draft has a voice
    assert reply["check"]["count"] == 0 and "render('draft')" in reply["next_step"]


def test_dead_job_of_an_older_plan_is_not_reported(tmp_path, monkeypatch):
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    jobs, started = tmp_path / "out/jobs", []
    jobs.mkdir(parents=True)

    class Done:
        pid = 999999991

        def __init__(self, *a, stdout, **k):
            started.append(a)
            stdout.write('{"video": "baru"}')
            stdout.flush()

        def poll(self):
            return 0
    monkeypatch.setattr(tools.subprocess, "Popen", Done)
    monkeypatch.setattr(tools, "_alive", lambda pid: False)
    for begun, runs in ((50, 1), (150, 0)):  # before and after the plan, which dates from 100
        started.clear()
        (jobs / "x.json").write_text(json.dumps({"pid": 999999992, "start": begun, "cached": False}), "utf8")
        (jobs / "x.log").write_text("180/945 frame", "utf8")
        assert tools._run_in_background("render", "x", ["render"], 1, 100)["status"] == ("selesai" if runs else "gagal") and len(started) == runs


def test_running_out_of_steps_still_gives_a_video(monkeypatch):
    from stage import agent, director
    monkeypatch.setattr(llm, "call", lambda *a, **k: ({"content": "masih berpikir"}, {"rupiah": 1, "stop_reason": "stop"}))
    monkeypatch.setattr(director, "finish", lambda id_, log=None: {"submitted": "draft"})
    assert agent.run_agent(ID, steps=2, free=True)["result"] == "submitted"
