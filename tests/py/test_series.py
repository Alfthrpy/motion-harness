"""Series studio (SPEC-019). No render, no voice, no LLM, no browser; every file goes to a temporary folder."""
import http.client
import json
import threading

import pytest
from stage import agent, app, llm, review, series, series_work, server, tools, video
from stage.environment import ROOT

A = json.loads((ROOT / "examples/kopi-utang.json").read_text("utf8"))
BIBLE = {"title": "Warkop", "theme": "Raka selalu punya alasan untuk tidak bayar di warkop.", "tone": "hangat", "rules": ["Bu Sari tidak pernah menaikkan suara", "Raka tidak pernah mengaku lapar"], "running_jokes": ["Raka salah hitung"],
         "cast": [{"card": "raka@1", "role": "pelanggan", "want": "makan gratis", "secret": "mencatat utang"}, {"card": "bu_sari@1", "role": "pemilik", "want": "utang lunas", "secret": "hafal utang"}], "places": [{"set": "warkop@1", "note": "warung"}]}
IDEAS = [{"title": "Payung Pinjaman", "conflict": "janji bertabrakan", "idea": "Raka menjanjikan payung yang sama kepada dua orang karena tidak enak menolak. Akhirnya mereka pulang berdua dan Raka kehujanan."},
         {"title": "Resep Rahasia", "conflict": "bohong membesar", "idea": "Raka mengaku bisa memasak rendang turunan nenek moyang. Bu Sari menyuruhnya membuktikan, lalu panci gosong membongkar semuanya."}]
IDEAS = [{**x, "characters": ["raka@1", "bu_sari@1"], "places": ["warkop@1"]} for x in IDEAS]


@pytest.fixture(autouse=True)
def own_folders(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(series, "SERIES", tmp_path / "series")
    monkeypatch.setattr(series, "WORK", tmp_path / "work")
    monkeypatch.setattr(series_work, "draw", lambda names: None)
    monkeypatch.setattr(series_work, "ensure_runner", lambda: None)
    monkeypatch.setattr(llm, "is_ready", lambda: True)
    monkeypatch.setattr(llm, "model", lambda: llm.DEFAULT)


@pytest.fixture
def launched(monkeypatch):
    """Videos whose agent or render was started; they count as working until taken out of `busy`."""
    L, busy = [], set()
    monkeypatch.setattr(app, "_launch", lambda id_, task, *c: (L.append((id_, task)), busy.add(id_)))
    monkeypatch.setattr(app, "_job", lambda id_: {"what": "agent", "pid": 1} if id_ in busy else {})
    monkeypatch.setattr(app, "_stop", busy.discard)
    L_busy = type("Launched", (list,), {})(L)
    L_busy.log, L_busy.busy = L, busy
    return L_busy


def _series(episodes=3):
    id_ = series.create({"title": "Warkop", "theme": "x"})["id"]
    series.save_bible(id_, BIBLE)
    for i in range(episodes):
        series.edit_episode(id_, {"action": "add", "title": f"Ide {i + 1}", "idea": f"Kejadian nomor {i + 1}"})
    return id_


def _order(id_):
    return [e["id"] for e in series.read(id_)["episodes"]]


def _story(v, approve=True):
    server.write_direction(v, A)
    review.submit(v, "story")
    if approve:
        review.decide(v, True)


def _answers(monkeypatch, *content, rupiah=10.0):
    asked, G = [], iter(content)
    monkeypatch.setattr(llm, "call", lambda m, t=None, max=0: (asked.append([dict(x) for x in m]), ({"content": x if isinstance(x := next(G), str) else json.dumps(x)}, {"rupiah": rupiah, "stop_reason": "stop"}))[1])
    return asked


def _run(monkeypatch, id_, kind, **k):
    monkeypatch.setattr(series_work, "_spawn", lambda kind, i, run: (series_work.run(kind, i, run), 1)[1])
    series_work.launch(id_, kind, **k)
    return series.read_work(id_)[kind]


# ------------------------------------------------------------- bible and episodes
def test_bible_is_checked_and_edits_do_not_overwrite_each_other():
    id_ = _series(0)
    with pytest.raises(ValueError) as e:
        series.save_bible(id_, {"cast": [{"card": "raka"}, {"card": "raka@1"}, {"card": "raka@1"}], "places": [{"set": "../x"}], "defaults": {"style": "minyak"}, "title": ""})
    for part in ('Maksudmu "raka@1"', "dua kali", "places[0]", "defaults.style", "title"):
        assert part in str(e.value)
    rev = series.read(id_)["rev"]
    series.save_bible(id_, {"tone": "pahit"}, rev)
    with pytest.raises(ValueError, match="di tempat lain"):
        series.save_bible(id_, {"tone": "manis"}, rev)
    assert series.read(id_)["tone"] == "pahit" and series.read(id_)["cast"][0]["want"] == "makan gratis"


def test_order_arcs_and_removal():
    id_ = _series(3)
    series.edit_episode(id_, {"action": "arc", "episode": "e3", "title": "Babak dua"})
    series.edit_episode(id_, {"action": "move", "episode": "e1", "to": "down"})
    assert _order(id_) == ["e2", "e1", "e3"]
    series.edit_episode(id_, {"action": "move", "episode": "e1", "to": "down"})  # past the heading: same place, next arc
    S = series.read(id_)
    assert _order(id_) == ["e2", "e1", "e3"] and [bool(e["arc"]) for e in S["episodes"]] == [False, True, True]
    series.edit_episode(id_, {"action": "move", "episode": "e2", "to": "up"})  # already first
    series.edit_episode(id_, {"action": "arc_remove", "arc": S["arcs"][0]["id"]})
    assert series.read(id_)["arcs"] == [] and not any(e["arc"] for e in series.read(id_)["episodes"])
    series.edit_episode(id_, {"action": "remove", "episode": "e3"})
    assert series.edit_episode(id_, {"action": "add", "idea": "baru"})["episode"] == "e4", "nomor lama tidak dipakai ulang"


def test_removing_never_touches_the_video(launched):
    id_ = _series(1)
    v = series.make_episode(id_, "e1")["id"]
    with pytest.raises(ValueError, match="sudah punya video"):
        series.make_episode(id_, "e1")
    other = series.create({"title": "Lain"})["id"]
    with pytest.raises(ValueError, match="sudah masuk"):
        series.edit_episode(other, {"action": "add_video", "video": v})
    series.edit_episode(id_, {"action": "remove", "episode": "e1"})
    assert video.folder(v).is_dir()
    series.edit_episode(other, {"action": "add_video", "video": v})
    series.delete(other)
    assert video.folder(v).is_dir() and other not in series.ids() and list((series.WORK / "deleted").glob("*.json"))


def test_parallel_writes_are_all_kept():
    id_ = _series(0)
    T = [threading.Thread(target=series.edit_episode, args=(id_, {"action": "add", "idea": f"ide {i}"})) for i in range(12)]
    [t.start() for t in T], [t.join() for t in T]
    assert len(set(_order(id_))) == 12


# ------------------------------------------------------------- making one episode
def test_episode_uses_defaults_and_agent_gets_the_world(launched):
    id_ = _series(3)
    series.save_bible(id_, {"defaults": {"style": "kertas@1", "mode": "full", "music": "mystery", "duration": 45}})
    first = series.make_episode(id_, "e1")["id"]
    C = json.loads((video.folder(first) / "notes.json").read_text("utf8"))
    assert launched.log == [(first, "agent")] and all(x in C["request"] for x in ("Kejadian nomor 1", "45 detik", "kertas@1", "mystery")) and review.read(first)["mode"] == "full"
    _story(first)
    second = series.make_episode(id_, "e2")["id"]
    W = server.start(second)["series"]
    assert W["episode"] == "2 dari 3" and W["cast"][0]["secret"] == "mencatat utang" and W["rules"] == BIBLE["rules"]
    assert A["scenes"][0]["intent"][:20] in W["previous_episodes"][0]["happened"]
    assert "Kejadian nomor 3" in W["reserved_for_later_episodes"][0]
    assert "series" not in server.start("video-biasa", "lucu")
    assert app.details(second)["series"] == {"id": id_, "title": "Warkop", "no": 2}


def test_context_never_pushes_out_the_direction(launched):
    id_ = _series(0)
    series.save_bible(id_, {"theme": "kata " * 170, "rules": ["aturan " * 30] * 16, "cast": [{"card": k, "want": "mau " * 50, "secret": "rahasia " * 25} for k in list(series.cards())[:10]]})
    for i in range(60):
        series.edit_episode(id_, {"action": "add", "title": f"Judul {i}", "idea": "panjang " * 100})
    v = series.make_episode(id_, "e50")["id"]
    for budget in (4500, 2000, 700, 300):
        assert len(json.dumps(series.context(v, budget), ensure_ascii=False)) <= max(budget, 400)
    B = json.loads(json.dumps(A))
    B["scenes"] = [{**B["scenes"][0], "intent": "x" * 1900} for _ in range(5)]
    video.write(video.folder(v) / "direction.json", B)
    h = tools.start(v)
    n = len(json.dumps(h, ensure_ascii=False))
    assert "direction" in h and "series" in h and 21000 < n <= 24000, n


# ------------------------------------------------------------- summaries
def test_summary_by_model_by_hand_and_without_key(launched, monkeypatch):
    id_ = _series(2)
    v = series.make_episode(id_, "e1")["id"]
    _story(v, approve=False)
    assert not series_work.summarise(id_), "cerita yang belum disetujui belum diringkas"
    review.decide(v, True)
    launched.busy.clear()
    asked = _answers(monkeypatch, {"happened": "Raka gagal.", "changed": "Utangnya naik.", "jokes": ["salah hitung"]})
    assert series_work.summarise(id_) and not series_work.summarise(id_), "ditulis satu kali saja"
    s = series.read(id_)["episodes"][0]["summary"]
    assert s["by"] == "model" and s["jokes"] == "salah hitung" and "RAKA:" in asked[0][1]["content"] and series.read_work(id_)["spent"] == 10
    series.edit_episode(id_, {"action": "edit", "episode": "e1", "summary": {"happened": "Versi pemilik"}})
    tools.write_direction(v, {**A["scenes"][0]["lines"][2], "text": "Kalimat baru soal utang."}, "0.2")
    assert not series_work.summarise(id_) and series.read(id_)["episodes"][0]["summary"]["happened"] == "Versi pemilik"
    series.edit_episode(id_, {"action": "edit", "episode": "e1", "summary": {"happened": ""}})
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    assert series_work.summarise(id_) and series.read(id_)["episodes"][0]["summary"]["by"] == "script"


# ------------------------------------------------------------- proposals
def test_bible_proposal_feeds_errors_back(monkeypatch):
    id_ = series.create({"theme": "warkop penuh alasan"})["id"]
    asked = _answers(monkeypatch, "bukan json {", {**BIBLE, "cast": [{**BIBLE["cast"][0], "card": "raka@9"}, BIBLE["cast"][1]]}, BIBLE)
    J = _run(monkeypatch, id_, "bible")
    assert J["status"] == "ready" and J["rupiah"] == 30 and "JSON rusak" in asked[1][-1]["content"] and 'Maksudmu "raka@1"' in asked[2][-1]["content"]
    assert not series.read(id_)["cast"], "tidak ada yang berubah sebelum pemilik memilih"
    series_work.accept(id_, "bible", ["cast", "rules"])
    S = series.read(id_)
    assert len(S["cast"]) == 2 and S["rules"] and not S["places"] and series.details(id_)["jobs"]["bible"] is None


def test_ideas_must_fit_and_differ(monkeypatch):
    id_ = _series(0)
    series.edit_episode(id_, {"action": "add", **{k: IDEAS[0][k] for k in ("title", "idea")}})
    S, old = series.read(id_), [{"title": "Payung Pinjaman", "idea": IDEAS[0]["idea"]}]
    bad = [{**IDEAS[0], "title": "Judul Lain"}, {**IDEAS[1], "characters": ["nina@1"]}, {**IDEAS[1], "places": ["kapal@1"]}, {**IDEAS[1], "conflict": "x" * 41}, {**IDEAS[1], "idea": "pendek"}]
    good, errors = series_work.check_ideas({"episodes": bad}, S, 5, old)
    assert not good and [w for w in ("mirip", "bukan tokoh seri", "bukan tempat seri", "conflict", "akhir yang jelas") if not any(w in e for e in errors)] == []
    third = {**IDEAS[1], "title": "Lomba Diam", "conflict": "gengsi", "idea": "Raka menantang Mbah siapa paling lama membisu sore itu. Ia kalah karena tertawa melihat kambing memakai sarung tetangga."}
    _answers(monkeypatch, {"episodes": [IDEAS[1], third]})
    J = _run(monkeypatch, id_, "episodes", count=2)
    assert J["status"] == "ready"
    series_work.accept(id_, "episodes", [{"id": "u1", "title": "Resep Nenek"}])
    assert [e["title"] for e in series.read(id_)["episodes"]] == ["Payung Pinjaman", "Resep Nenek"]
    asked = _answers(monkeypatch, *[{"episodes": [third]}] * 3)
    J = _run(monkeypatch, id_, "episodes", count=1)
    assert J["status"] == "failed" and "Lomba Diam" in asked[0][0]["content"], "ide yang ditolak tidak boleh kembali"


def test_proposal_limits_cancel_and_restart(monkeypatch):
    id_ = _series(0)
    _answers(monkeypatch, *["rusak"] * 3, rupiah=300.0)
    J = _run(monkeypatch, id_, "bible")
    assert J["status"] == "failed" and "Batas biaya" in J["error"] and J["rupiah"] == 600, "percobaan ketiga tidak dimulai"

    def cancelled(*a, **k):
        series_work.cancel(id_, "bible")
        return {"content": json.dumps(BIBLE)}, {"rupiah": 7.0}
    monkeypatch.setattr(llm, "call", cancelled)
    _run(monkeypatch, id_, "bible")
    assert series.details(id_)["jobs"]["bible"] is None and series.read_work(id_)["spent"] == 607, "yang terlanjur dipakai tetap dihitung"
    with series.work(id_) as W:
        W["bible"] = {"run": "a", "status": "running", "pid": 2 ** 22 + 5, "start": 0}
    assert "Terputus" in series.details(id_)["jobs"]["bible"]["error"]
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    with pytest.raises(ValueError, match="kunci LLM"):
        series_work.launch(id_, "bible")


def test_outside_agent_only_proposes():
    id_ = _series(0)
    assert server.TOOLS["create"]("episodes", {"series": id_, "episodes": IDEAS})["next_step"].startswith("BERHENTI")
    assert not series.read(id_)["episodes"] and len(series.details(id_)["jobs"]["episodes"]["proposal"]) == 2
    with pytest.raises(ValueError, match="menunggu dipilih"):
        tools.create("episodes", {"series": id_, "episodes": IDEAS})
    with pytest.raises(ValueError, match="tidak ada"):
        tools.create("episodes", {"series": "../x", "episodes": IDEAS})
    assert tools.search("series", id_)["series"][id_]["rules"] == BIBLE["rules"] and id_ in tools.search("series")["series"]
    assert tools.create("series", {**BIBLE, "title": "Dunia Baru"})["series"] == "dunia-baru" and not series.read("dunia-baru")["cast"]


def test_guide_example_is_valid():
    import re
    ideas, bible = map(json.loads, re.findall(r"```json\n(.*?)```", tools.guide("series"), re.S))
    series_work.check_proposal(bible)
    assert series_work.check_ideas(ideas, {"cast": bible["cast"], "places": bible["places"]}, 1, [])[1] == []


# ------------------------------------------------------------- the queue
def _queue(id_):
    return series.read_work(id_)["queue"]


def test_queue_one_at_a_time_and_waits_for_the_owner(launched, monkeypatch):
    id_ = _series(3)
    series_work.control_queue(id_, {"action": "start", "episodes": ["e3", "e1"], "limit": "4000"})
    series_work.tick(id_), series_work.tick(id_)
    first = series.read(id_)["episodes"][0]["video"]
    assert [x[0] for x in launched.log] == [first], "urutan seri, dan hanya satu yang berjalan"
    _story(first, approve=False)
    launched.busy.clear()
    series_work.tick(id_), series_work.tick(id_)
    assert _queue(id_)["status"] == "waiting" and len(launched.log) == 1
    review.decide(first, True)
    series_work.tick(id_)
    assert _queue(id_)["status"] == "waiting", "jeda singkat sesudah persetujuan bukan berarti berhenti"
    monkeypatch.setattr(app, "summary", lambda v, real=app.summary: {**real(v), "status": "jadi"} if v == first else real(v))
    (video.folder(first) / "agent.jsonl").write_text(json.dumps({"kind": "cost", "rupiah": 1500.0}) + "\n")
    series_work.tick(id_)
    third = series.read(id_)["episodes"][2]["video"]
    assert third and not series.read(id_)["episodes"][1]["video"] and json.loads((video.folder(third) / "notes.json").read_text())["rupiah_limit"] == 2500, "batas video = sisa batas antrean"
    series_work.control_queue(id_, {"action": "stop"})
    assert not launched.busy and _queue(id_)["status"] == "stopped"
    series_work.tick(id_)
    assert len(launched.log) == 2


def test_queue_stops_at_the_cap_and_on_errors(launched, monkeypatch):
    id_ = _series(2)
    series_work.control_queue(id_, {"action": "start", "episodes": ["e1", "e2"], "limit": 1000})
    series_work.tick(id_)
    v = series.read(id_)["episodes"][0]["video"]
    launched.busy.clear()
    monkeypatch.setattr(app, "details", lambda i: {"error": "LLM tidak bisa dihubungi"})
    monkeypatch.setattr(series_work, "STOPPED_AFTER", -1)
    series_work.tick(id_), series_work.tick(id_)
    assert _queue(id_)["status"] == "stopped" and "dihubungi" in _queue(id_)["note"]
    series_work.control_queue(id_, {"action": "resume"})
    assert launched.log[-1] == (v, "agent") and _queue(id_)["status"] == "running"
    (video.folder(v) / "agent.jsonl").write_text(json.dumps({"kind": "cost", "rupiah": 1001.0}) + "\n")
    launched.busy.clear()
    monkeypatch.setattr(app, "summary", lambda i: {"status": "jadi", "words": "", "title": i, "poster": False, "modified": 0})
    series_work.tick(id_)
    assert _queue(id_)["status"] == "limit" and not series.read(id_)["episodes"][1]["video"]
    with pytest.raises(ValueError, match="Naikkan"):
        series_work.control_queue(id_, {"action": "resume"})
    series_work.control_queue(id_, {"action": "resume", "limit": 5000})
    series_work.tick(id_)
    assert series.read(id_)["episodes"][1]["video"] and series.details(id_)["queue"]["spent"] == 1001
    assert agent.spending(v) == 1001


def test_queues_of_two_series_do_not_overlap(launched):
    a, b = _series(1), _series(1)
    for i in (a, b):
        series_work.control_queue(i, {"action": "start", "episodes": ["e1"], "limit": 3000})
        series_work.tick(i)
    assert len(launched.log) == 1 and _queue(b)["status"] == "waiting"


# ------------------------------------------------------------- over HTTP
@pytest.fixture
def web():
    s = app.create_server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = s.server_address[1]

    def ask(how, path, content=None):
        h = http.client.HTTPConnection("127.0.0.1", p, timeout=20)
        h.request(how, path, json.dumps(content or {}) if how == "POST" else None, {"Host": f"localhost:{p}", **({"X-Stage": "1", "Content-Type": "application/json"} if how == "POST" else {})})
        r = h.getresponse()
        return r.status, r.read()
    yield ask
    s.shutdown()
    s.server_close()


def test_routes_and_fences(web, tmp_path, monkeypatch):
    monkeypatch.setattr(llm, "is_ready", lambda: False)
    monkeypatch.setenv("LLM_API_KEY", "rahasia-uji-123")
    (tmp_path / "rahasia.json").write_text('{"title": "bocor"}')
    k, b = web("POST", "/api/series", {"theme": "<img src=x> satpam", "propose": True})
    id_ = json.loads(b)["id"]
    assert k == 200 and id_ == "img-src-x-satpam"
    assert web("POST", f"/api/series/{id_}/episode", {"action": "add", "idea": "<b>ide</b>"})[0] == 200
    k, b = web("GET", f"/api/series/{id_}")
    assert k == 200 and json.loads(b)["episodes"][0]["words"] == "Belum dibuat" and b"rahasia-uji" not in b
    assert json.loads(web("GET", "/api/series")[1])["series"][0]["planned"] == 1
    for path in ("/api/series/..%2frahasia", "/api/series/../rahasia", "/api/series/%2e%2e%2f%2e%2e%2f.env", "/api/series/picture/..%2f..%2fx@1", "/api/series/picture/raka@1.json", "/api/series/Besar", "/api/series/tidak-ada", "/api/series/picture/raka@1"):
        assert web("GET", path)[0] in (400, 404), path
    for path, content in (("/api/series/..%2frahasia/delete", {}), (f"/api/series/{id_}/apa", {}), (f"/api/series/{id_}/bible", {"title": "x"}), (f"/api/series/{id_}/bible", {"rev": 1, "cast": "x"}), (f"/api/series/{id_}/episode", {"action": "add", "idea": {"a": 1}}),
                          (f"/api/series/{id_}/episode", {"action": "add_video", "video": "../.."}), (f"/api/series/{id_}/episode", {"action": "make", "episode": ["e1"]}), (f"/api/series/{id_}/queue", {"action": "start", "episodes": ["e1"], "limit": 1000}), (f"/api/series/{id_}/propose", {"kind": "bible"}), (f"/api/series/{id_}/accept", {"kind": "../x", "keep": [1]})):
        k, b = web("POST", path, content)
        assert k in (400, 404) and b"rahasia-uji" not in b, (path, content, b)
    assert (tmp_path / "rahasia.json").is_file()
    assert series.create({"title": "Library"})["id"] == "seri-library"


def test_a_series_without_people_is_allowed():
    from stage import series_work
    d = {"title": "Laut", "theme": "Fakta laut dalam", "tone": "sunyi", "cast": [], "places": [], "rules": ["Narator berbisik"], "running_jokes": []}
    assert series_work.check_proposal(d)["cast"] == []
    idea = {"title": "Lampu", "idea": "Gelap dulu beberapa detik, lalu satu titik cahaya muncul dan membesar. Ternyata itu umpan, dan layar kembali gelap.", "conflict": "gelap ke terang", "characters": [], "places": ["blank@1"]}
    good, errors = series_work.check_ideas({"episodes": [idea]}, {"cast": [], "places": []}, 1, [])
    assert errors == [] and good[0]["characters"] == [] and good[0]["conflict"] == "gelap ke terang"
