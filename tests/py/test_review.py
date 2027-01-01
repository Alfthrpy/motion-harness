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
    server.start(ID, "lucu")
    server.write_direction(ID, A)


def _result():
    """Imitates the results of voice() and render('draf')."""
    d = video.folder(ID)
    for n, t in (("arahan.json", 30), ("rencana.json", 20), ("audio.wav", 20), ("draf.mp4", 10)):
        if n != "arahan.json":
            (d / n).write_bytes(b'{"baris":[]}' if n == "rencana.json" else os.urandom(1000))
        os.utime(d / n, (time.time() - t,) * 2)


def _until_draft():
    review.submit(ID, "cerita")
    review.decide(ID, True)
    _result()
    review.submit(ID, "draf")


def _replace(k, **u):
    i, j = map(int, k.split("."))
    server.write_direction(ID, {**video.load(ID)["adegan"][i]["baris"][j], **u}, k)


def test_agent_cannot_bypass_owner():
    for f in (lambda: server.voice("create", ID), lambda: server.render(ID)):
        with pytest.raises(ValueError, match="cerita belum disetujui"):
            f()
    with pytest.raises(ValueError, match="draf belum disetujui"):
        server.render(ID, "final")
    assert "submit(stage='cerita')" in server.start(ID)["langkah_berikutnya"]
    review.submit(ID, "cerita")
    for f in (lambda: server.write_direction(ID, A), lambda: server.voice("create", ID), lambda: review.submit(ID, "cerita")):
        with pytest.raises(ValueError, match="sedang ditinjau"):
            f()
    assert "BERHENTI" in server.start(ID)["langkah_berikutnya"]
    assert not {"putuskan", "ganti_mode", "catat", "ulangi", "buka_draf"} & set(server.TOOLS)


def test_approval_lapses_when_content_changes():
    _until_draft()
    review.decide(ID, True)
    review.guard(ID, "final")
    _replace("0.2", emosi="marah")
    with pytest.raises(ValueError, match="sudah berubah sejak disetujui"):
        review.guard(ID, "final")
    assert review.was_approved(review.read(ID), "cerita"), "cerita cukup disetujui sekali"


def test_cannot_approve_content_that_was_not_watched():
    _until_draft()
    tools.write_direction(ID, {**A["adegan"][0]["baris"][2], "emosi": "marah"}, "0.2")
    with pytest.raises(ValueError, match="berubah setelah diserahkan"):
        review.decide(ID, True)


def test_note_rounds():
    _until_draft()
    with pytest.raises(ValueError, match="minimal satu catatan"):
        review.decide(ID, False)
    c = review.add_note(ID, "kurang marah", "0.2", 3.1)
    review.decide(ID, False)
    N = server.start(ID)["tinjauan"]["catatan_pemilik"]
    assert N[0]["catatan"] == "kurang marah" and N[0]["isi_baris_sekarang"]["teks"] == A["adegan"][0]["baris"][2]["teks"]
    for ke in range(1, 4):
        _replace("0.2", emosi=["marah", "kesal", "curiga"][ke - 1])
        if ke == 1:
            _replace("0.4", emosi="senang")
        _result()
        with pytest.raises(ValueError, match="belum dijawab"):
            review.submit(ID, "draf")
        review.answer_note(ID, c["no"], "emosinya diganti")
        u = {x["baris"]: x["diminta"] for x in review.submit(ID, "draf")["baris_berubah"]}
        assert u == ({"0.2": True, "0.4": False} if ke == 1 else {"0.2": True}), "perubahan di luar catatan harus ketahuan"
        c = review.reopen(ID, c["no"])
        if ke < 3:
            review.decide(ID, False)
    assert c["status"] == "mentok", "putaran keempat tidak ada"
    review.decide(ID, True)
    assert {x["status"] for x in review.read(ID)["catatan"]} == {"selesai"}


def test_insert_does_not_mark_every_line_changed():
    B = json.loads(json.dumps(A))
    B["adegan"][0]["baris"].insert(3, {"tokoh": "raka", "teks": "Eh."})
    assert review.diff(A, B) == [{"jenis": "ditambah", "baris": "0.3", "dulu": ""}]


def test_free_mode_and_old_video():
    review.set_mode(ID, "bebas")
    review.guard(ID, "final")
    review.set_mode(ID, "penuh")
    review.submit(ID, "cerita")
    review.decide(ID, True)
    with pytest.raises(ValueError, match="papan cerita belum disetujui"):
        review.guard(ID, "draf")
    (video.folder(ID) / "tinjauan.json").unlink()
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
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, Origin="https://jahat.example")[0] == 403
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, X_Stage="")[0] == 403
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, Content_Type="text/plain")[0] == 403


def test_only_result_files(web):
    _result()
    content = (video.folder(ID) / "draf.mp4").read_bytes()
    k, b, h = web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=100-199")
    assert k == 206 and b == content[100:200] and h["Content-Range"] == "bytes 100-199/1000"
    assert web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=-50")[1] == content[-50:]
    assert web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=5000-")[0] == 416
    for j in ("arahan.json", "../../.env", "..%2f..%2f.env", "versi/../../../.env", "agen.jsonl"):
        assert web("GET", f"/berkas/{ID}/{j}")[0] == 404, j
    for j in ("/berkas/..%2f..%2fetc/draf.mp4", "/../.env", "/api/video/..", "/huruf/../../.env"):
        assert web("GET", j)[0] in (400, 404), j


def test_key_never_leaves(web, tmp_path, monkeypatch):
    monkeypatch.setattr(app, "ROOT", tmp_path)
    monkeypatch.setattr(environment, "ROOT", tmp_path)
    monkeypatch.setattr(app, "_requirements", [{"nama": "x", "wajib": True, "ada": True, "info": "", "cara": ""}])
    for n in app.KEYS:
        monkeypatch.delenv(n, raising=False)
    (tmp_path / ".env").write_text("LAIN=tetap\n")
    R = "rahasia-uji-987"
    for n in ("LLM_API_KEY", "ELEVENLABS_API_KEY"):
        k, b, _ = web("POST", "/api/kunci", {"nama": n, "nilai": R})
        assert k == 200 and R.encode() not in b and json.loads(b)[n] is True
    for j in ("/api/lengkap", "/api/video", f"/api/video/{ID}"):
        assert R.encode() not in web("GET", j)[1]
    assert "LAIN=tetap" in (tmp_path / ".env").read_text() and (os.name == "nt" or (tmp_path / ".env").stat().st_mode & 0o77 == 0)
    k, b, _ = web("POST", "/api/kunci", {"nama": "LLM_API_KEY", "nilai": R + "\nPATH=/x"})
    assert k == 400 and R.encode() not in b
    assert web("POST", "/api/kunci", {"nama": "PATH", "nilai": "x"})[0] == 400
    assert web("POST", "/api/kunci", {"nama": "LLM_BASE_URL", "nilai": "http://jahat.example"})[0] == 400
    web("POST", "/api/kunci", {"nama": "LLM_API_KEY", "nilai": ""})
    assert "LLM_API_KEY" not in (tmp_path / ".env").read_text()


def test_from_idea_to_final(web, monkeypatch):
    K = []
    monkeypatch.setattr(app, "_launch", lambda id_, task, *p: K.append((id_, task, p)))
    k, b, _ = web("POST", "/api/video", {"isi": "Satpam takut kucing <b>", "durasi": "20", "gaya": "kertas@1"})
    i = json.loads(b)["id"]
    assert k == 200 and i == "satpam-takut-kucing-b" and K == [(i, "agen", ("agent", i))]
    assert web("POST", "/api/video", {"isi": "  "})[0] == 400
    K.clear()
    review.submit(ID, "cerita")
    assert json.loads(web("GET", "/api/video")[1])["video"][0]["id"] == ID, "yang menunggu pemilik paling atas"
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True})[0] == 200 and K[-1][1] == "agen"
    _result()
    review.submit(ID, "draf")
    assert web("POST", f"/api/video/{ID}/catatan", {"isi": "kurang marah", "baris": "0.2"})[0] == 200
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": False})[0] == 200 and K[-1][1] == "agen"
    review.answer_note(ID, 1, "sudah")
    review.submit(ID, "draf")
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True})[0] == 200
    assert K[-1] == (ID, "final", ("render", ID, "--mode", "final"))
    assert web("GET", "/api/video/tidak-ada")[0] == 404


def test_builtin_agent_stops_at_review_point(monkeypatch):
    from stage import agent
    shutil.rmtree(video.folder(ID))
    server.start(ID, "lucu")
    f = lambda n, **a: {"content": "", "tool_calls": [{"id": n, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}]}
    G = iter([f("start", id=ID), f("render", id=ID), f("start", id="video-lain"), f("write_direction", id=ID, direction=A), {"content": "sudah"}, f("submit", id=ID, stage="cerita"), {"content": "Silakan dibaca."}])
    P = []
    monkeypatch.setattr(llm, "call", lambda p, d: (P.append(list(p)), (next(G), {"masuk": 1, "keluar": 1, "rupiah": 10.0, "henti": "stop"}))[1])
    h = agent.run_agent(ID)
    assert h["hasil"] == "diserahkan" and h["rupiah"] == 70 == agent.spending(ID)
    answer = [m["content"] for m in P[-1] if m["role"] == "tool"]
    assert "cerita belum disetujui" in answer[1] and "hanya boleh mengerjakan" in answer[2]
    d = video.folder(ID)
    video.write(d / "catatan.json", {**json.loads((d / "catatan.json").read_text("utf8")), "batas_rupiah": 60})
    assert "batas biaya" in agent.run_agent(ID)["hasil"]


@pytest.mark.skipif(os.name == "nt", reason="memakai grup proses POSIX")
def test_stop_also_kills_render(tmp_path, monkeypatch):
    """The agent's render lives in its own process group; stopping the agent must not leave it behind."""
    import subprocess
    import sys
    monkeypatch.setattr(tools, "ROOT", tmp_path)
    (tmp_path / "out/jobs").mkdir(parents=True)
    P = [subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", ID], start_new_session=True) for _ in range(3)]
    for p in P:
        tools._CHILDREN[p.pid] = p
    video.write(video.folder(ID) / "kerja.json", {"pid": P[0].pid, "apa": "agen", "mulai": 0})
    video.write(tmp_path / f"out/jobs/render-{ID}-draf.json", {"pid": P[1].pid})
    try:
        app._stop(ID)
        assert P[0].wait(5) and P[1].wait(5)
        assert P[2].poll() is None, "proses lain tidak boleh ikut mati"
    finally:
        for p in P:
            p.poll() is None and p.kill()


def test_stale_plan_is_rejected():
    _result()
    d = video.folder(ID)
    os.utime(d / "arahan.json")
    for f in (video.preview, video.render):
        with pytest.raises(ValueError, match="berubah setelah suara dibuat"):
            f(ID)


def test_owner_changes_music(web, monkeypatch):
    """Approval follows the owner's own music choice; an agent still cannot slip in a change."""
    patched = []
    monkeypatch.setattr(review, "prepare", lambda i: [os.utime(video.folder(i) / n) for n in ("rencana.json", "audio.wav")])
    monkeypatch.setattr(review, "replace_audio", lambda i, n: (patched.append(n), (video.folder(i) / n).write_bytes(b"suara baru")))
    _until_draft()
    k, b, _ = web("POST", f"/api/video/{ID}/musik", {"lagu": "jazz"})
    assert k == 400 and b"jazz" in b
    assert web("POST", f"/api/video/{ID}/musik", {"lagu": "pulang"})[0] == 200
    A2 = video.load(ID)
    assert A2["musik"] == "pulang" and patched == ["draf.mp4"] and [m["lakukan"] for b in A2["adegan"][-1]["baris"] for m in b.get("musik", [])] == ["henti", "masuk"]
    assert (video.folder(ID) / "versi/2.mp4").read_bytes() == b"suara baru"
    review.decide(ID, True)
    assert json.loads(web("GET", f"/api/video/{ID}")[1])["musik"] == "pulang"
    assert len(json.loads(web("GET", "/api/musik")[1])["suasana"]) == 7
    assert web("GET", "/cuplikan/..%2f..%2f.env")[0] == 404 and web("GET", "/cuplikan/tanpa")[0] == 404


def test_new_script_carries_music_choice(monkeypatch):
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    i = app.create_video({"isi": "Kucing jadi satpam", "musik": "misteri"})["id"]
    assert '"musik": "misteri"' in json.loads((video.folder(i) / "catatan.json").read_text("utf8"))["kebutuhan"]
    with pytest.raises(ValueError, match="tidak ada"):
        app.create_video({"isi": "x", "musik": "jazz"})
