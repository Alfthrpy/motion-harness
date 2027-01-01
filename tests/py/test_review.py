"""Titik berhenti pemilik dan pagar aplikasi lokal. Tanpa render, tanpa suara, tanpa LLM."""
import http.client
import json
import os
import shutil
import threading
import time

import pytest
from panggung import alat, aplikasi, lingkungan, llm, server, tinjauan, video
from panggung.lingkungan import AKAR

ID = "pos"
A = json.loads((AKAR / "contoh/kopi-utang.json").read_text("utf8"))


@pytest.fixture(autouse=True)
def rumah(tmp_path, monkeypatch):
    monkeypatch.setattr(video, "VIDEO", tmp_path / "video")
    monkeypatch.setattr(llm, "siap", lambda: True)
    server.mulai(ID, "lucu")
    server.tulis_arahan(ID, A)


def _hasil():
    """Tiruan hasil suara() dan render('draf')."""
    d = video.folder(ID)
    for n, t in (("arahan.json", 30), ("rencana.json", 20), ("audio.wav", 20), ("draf.mp4", 10)):
        if n != "arahan.json":
            (d / n).write_bytes(b'{"baris":[]}' if n == "rencana.json" else os.urandom(1000))
        os.utime(d / n, (time.time() - t,) * 2)


def _sampai_draf():
    tinjauan.serahkan(ID, "cerita")
    tinjauan.putuskan(ID, True)
    _hasil()
    tinjauan.serahkan(ID, "draf")


def _ganti(k, **u):
    i, j = map(int, k.split("."))
    server.tulis_arahan(ID, {**video.muat(ID)["adegan"][i]["baris"][j], **u}, k)


def test_agen_tidak_bisa_melangkahi_pemilik():
    for f in (lambda: server.suara("buat", ID), lambda: server.render(ID)):
        with pytest.raises(ValueError, match="cerita belum disetujui"):
            f()
    with pytest.raises(ValueError, match="draf belum disetujui"):
        server.render(ID, "final")
    assert "serahkan(tahap='cerita')" in server.mulai(ID)["langkah_berikutnya"]
    tinjauan.serahkan(ID, "cerita")
    for f in (lambda: server.tulis_arahan(ID, A), lambda: server.suara("buat", ID), lambda: tinjauan.serahkan(ID, "cerita")):
        with pytest.raises(ValueError, match="sedang ditinjau"):
            f()
    assert "BERHENTI" in server.mulai(ID)["langkah_berikutnya"]
    assert not {"putuskan", "ganti_mode", "catat", "ulangi", "buka_draf"} & set(server.ALAT)


def test_persetujuan_gugur_bila_isinya_berubah():
    _sampai_draf()
    tinjauan.putuskan(ID, True)
    tinjauan.jaga(ID, "final")
    _ganti("0.2", emosi="marah")
    with pytest.raises(ValueError, match="sudah berubah sejak disetujui"):
        tinjauan.jaga(ID, "final")
    assert tinjauan.pernah(tinjauan.baca(ID), "cerita"), "cerita cukup disetujui sekali"


def test_tidak_bisa_menyetujui_isi_yang_bukan_ditonton():
    _sampai_draf()
    alat.tulis_arahan(ID, {**A["adegan"][0]["baris"][2], "emosi": "marah"}, "0.2")
    with pytest.raises(ValueError, match="berubah setelah diserahkan"):
        tinjauan.putuskan(ID, True)


def test_putaran_catatan():
    _sampai_draf()
    with pytest.raises(ValueError, match="minimal satu catatan"):
        tinjauan.putuskan(ID, False)
    c = tinjauan.catat(ID, "kurang marah", "0.2", 3.1)
    tinjauan.putuskan(ID, False)
    N = server.mulai(ID)["tinjauan"]["catatan_pemilik"]
    assert N[0]["catatan"] == "kurang marah" and N[0]["isi_baris_sekarang"]["teks"] == A["adegan"][0]["baris"][2]["teks"]
    for ke in range(1, 4):
        _ganti("0.2", emosi=["marah", "kesal", "curiga"][ke - 1])
        if ke == 1:
            _ganti("0.4", emosi="senang")
        _hasil()
        with pytest.raises(ValueError, match="belum dijawab"):
            tinjauan.serahkan(ID, "draf")
        tinjauan.jawab_catatan(ID, c["no"], "emosinya diganti")
        u = {x["baris"]: x["diminta"] for x in tinjauan.serahkan(ID, "draf")["baris_berubah"]}
        assert u == ({"0.2": True, "0.4": False} if ke == 1 else {"0.2": True}), "perubahan di luar catatan harus ketahuan"
        c = tinjauan.ulangi(ID, c["no"])
        if ke < 3:
            tinjauan.putuskan(ID, False)
    assert c["status"] == "mentok", "putaran keempat tidak ada"
    tinjauan.putuskan(ID, True)
    assert {x["status"] for x in tinjauan.baca(ID)["catatan"]} == {"selesai"}


def test_sisipan_tidak_membuat_semua_baris_berubah():
    B = json.loads(json.dumps(A))
    B["adegan"][0]["baris"].insert(3, {"tokoh": "raka", "teks": "Eh."})
    assert tinjauan.beda(A, B) == [{"jenis": "ditambah", "baris": "0.3", "dulu": ""}]


def test_mode_bebas_dan_video_lama():
    tinjauan.ganti_mode(ID, "bebas")
    tinjauan.jaga(ID, "final")
    tinjauan.ganti_mode(ID, "penuh")
    tinjauan.serahkan(ID, "cerita")
    tinjauan.putuskan(ID, True)
    with pytest.raises(ValueError, match="papan cerita belum disetujui"):
        tinjauan.jaga(ID, "draf")
    (video.folder(ID) / "tinjauan.json").unlink()
    tinjauan.jaga(ID, "final")  # video yang dibuat lewat terminal tetap seperti dulu


# ------------------------------------------------------------- aplikasi
@pytest.fixture
def web():
    s = aplikasi.buat_server(0)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    p = s.server_address[1]

    def minta(cara, j, isi=None, **kepala):
        h = http.client.HTTPConnection("127.0.0.1", p, timeout=20)
        K = {"Host": f"localhost:{p}", **({"X-Panggung": "1", "Content-Type": "application/json"} if cara == "POST" else {}), **{k.replace("_", "-"): v for k, v in kepala.items()}}
        h.putrequest(cara, j, skip_host=True)
        b = json.dumps(isi or {}).encode() if cara == "POST" else b""
        for k, v in {**K, "Content-Length": str(len(b))}.items():
            h.putheader(k, v.replace("PORT", str(p)))
        h.endheaders(b)
        r = h.getresponse()
        return r.status, r.read(), r.headers
    yield minta
    s.shutdown()
    s.server_close()


def test_situs_lain_ditolak(web):
    assert web("GET", "/api/video")[0] == 200
    assert web("GET", "/api/video", Host="jahat.example:PORT")[0] == 403
    assert web("GET", "/api/video", Origin="https://jahat.example")[0] == 403
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, Origin="https://jahat.example")[0] == 403
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, X_Panggung="")[0] == 403
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True}, Content_Type="text/plain")[0] == 403


def test_hanya_berkas_hasil(web):
    _hasil()
    isi = (video.folder(ID) / "draf.mp4").read_bytes()
    k, b, h = web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=100-199")
    assert k == 206 and b == isi[100:200] and h["Content-Range"] == "bytes 100-199/1000"
    assert web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=-50")[1] == isi[-50:]
    assert web("GET", f"/berkas/{ID}/draf.mp4", Range="bytes=5000-")[0] == 416
    for j in ("arahan.json", "../../.env", "..%2f..%2f.env", "versi/../../../.env", "agen.jsonl"):
        assert web("GET", f"/berkas/{ID}/{j}")[0] == 404, j
    for j in ("/berkas/..%2f..%2fetc/draf.mp4", "/../.env", "/api/video/..", "/huruf/../../.env"):
        assert web("GET", j)[0] in (400, 404), j


def test_kunci_tidak_pernah_keluar(web, tmp_path, monkeypatch):
    monkeypatch.setattr(aplikasi, "AKAR", tmp_path)
    monkeypatch.setattr(lingkungan, "AKAR", tmp_path)
    monkeypatch.setattr(aplikasi, "_kelengkapan", [{"nama": "x", "wajib": True, "ada": True, "info": "", "cara": ""}])
    for n in aplikasi.KUNCI:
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


def test_dari_ide_sampai_final(web, monkeypatch):
    K = []
    monkeypatch.setattr(aplikasi, "_jalankan", lambda id_, apa, *p: K.append((id_, apa, p)))
    k, b, _ = web("POST", "/api/video", {"isi": "Satpam takut kucing <b>", "durasi": "20", "gaya": "kertas@1"})
    i = json.loads(b)["id"]
    assert k == 200 and i == "satpam-takut-kucing-b" and K == [(i, "agen", ("kerjakan", i))]
    assert web("POST", "/api/video", {"isi": "  "})[0] == 400
    K.clear()
    tinjauan.serahkan(ID, "cerita")
    assert json.loads(web("GET", "/api/video")[1])["video"][0]["id"] == ID, "yang menunggu pemilik paling atas"
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True})[0] == 200 and K[-1][1] == "agen"
    _hasil()
    tinjauan.serahkan(ID, "draf")
    assert web("POST", f"/api/video/{ID}/catatan", {"isi": "kurang marah", "baris": "0.2"})[0] == 200
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": False})[0] == 200 and K[-1][1] == "agen"
    tinjauan.jawab_catatan(ID, 1, "sudah")
    tinjauan.serahkan(ID, "draf")
    assert web("POST", f"/api/video/{ID}/putuskan", {"setuju": True})[0] == 200
    assert K[-1] == (ID, "final", ("render", ID, "--mode", "final"))
    assert web("GET", "/api/video/tidak-ada")[0] == 404


def test_agen_bawaan_berhenti_di_titik_tinjau(monkeypatch):
    from panggung import agen
    shutil.rmtree(video.folder(ID))
    server.mulai(ID, "lucu")
    f = lambda n, **a: {"content": "", "tool_calls": [{"id": n, "type": "function", "function": {"name": n, "arguments": json.dumps(a)}}]}
    G = iter([f("mulai", id=ID), f("render", id=ID), f("mulai", id="video-lain"), f("tulis_arahan", id=ID, arahan=A), {"content": "sudah"}, f("serahkan", id=ID, tahap="cerita"), {"content": "Silakan dibaca."}])
    P = []
    monkeypatch.setattr(llm, "panggil", lambda p, d: (P.append(list(p)), (next(G), {"masuk": 1, "keluar": 1, "rupiah": 10.0, "henti": "stop"}))[1])
    h = agen.kerjakan(ID)
    assert h["hasil"] == "diserahkan" and h["rupiah"] == 70 == agen.pengeluaran(ID)
    jawab = [m["content"] for m in P[-1] if m["role"] == "tool"]
    assert "cerita belum disetujui" in jawab[1] and "hanya boleh mengerjakan" in jawab[2]
    d = video.folder(ID)
    video.tulis(d / "catatan.json", {**json.loads((d / "catatan.json").read_text("utf8")), "batas_rupiah": 60})
    assert "batas biaya" in agen.kerjakan(ID)["hasil"]


@pytest.mark.skipif(os.name == "nt", reason="memakai grup proses POSIX")
def test_henti_ikut_mematikan_render(tmp_path, monkeypatch):
    """Render agen hidup di grup proses sendiri; menghentikan agen tidak boleh meninggalkannya."""
    import subprocess
    import sys
    monkeypatch.setattr(alat, "AKAR", tmp_path)
    (tmp_path / "out/kerja").mkdir(parents=True)
    P = [subprocess.Popen([sys.executable, "-c", "import time; time.sleep(60)", ID], start_new_session=True) for _ in range(3)]
    for p in P:
        alat._ANAK[p.pid] = p
    video.tulis(video.folder(ID) / "kerja.json", {"pid": P[0].pid, "apa": "agen", "mulai": 0})
    video.tulis(tmp_path / f"out/kerja/render-{ID}-draf.json", {"pid": P[1].pid})
    try:
        aplikasi._hentikan(ID)
        assert P[0].wait(5) and P[1].wait(5)
        assert P[2].poll() is None, "proses lain tidak boleh ikut mati"
    finally:
        for p in P:
            p.poll() is None and p.kill()


def test_rencana_basi_ditolak():
    _hasil()
    d = video.folder(ID)
    os.utime(d / "arahan.json")
    for f in (video.lihat, video.render):
        with pytest.raises(ValueError, match="berubah setelah suara dibuat"):
            f(ID)


def test_pemilik_mengganti_musik(web, monkeypatch):
    """Persetujuan ikut musik pilihan pemilik sendiri; agen tetap tidak bisa menyelipkan perubahan."""
    ditempel = []
    monkeypatch.setattr(tinjauan, "siapkan", lambda i: [os.utime(video.folder(i) / n) for n in ("rencana.json", "audio.wav")])
    monkeypatch.setattr(tinjauan, "tempel_suara", lambda i, n: (ditempel.append(n), (video.folder(i) / n).write_bytes(b"suara baru")))
    _sampai_draf()
    k, b, _ = web("POST", f"/api/video/{ID}/musik", {"lagu": "jazz"})
    assert k == 400 and b"jazz" in b
    assert web("POST", f"/api/video/{ID}/musik", {"lagu": "pulang"})[0] == 200
    A2 = video.muat(ID)
    assert A2["musik"] == "pulang" and ditempel == ["draf.mp4"] and [m["lakukan"] for b in A2["adegan"][-1]["baris"] for m in b.get("musik", [])] == ["henti", "masuk"]
    assert (video.folder(ID) / "versi/2.mp4").read_bytes() == b"suara baru"
    tinjauan.putuskan(ID, True)
    assert json.loads(web("GET", f"/api/video/{ID}")[1])["musik"] == "pulang"
    assert len(json.loads(web("GET", "/api/musik")[1])["suasana"]) == 7
    assert web("GET", "/cuplikan/..%2f..%2f.env")[0] == 404 and web("GET", "/cuplikan/tanpa")[0] == 404


def test_naskah_baru_membawa_pilihan_musik(monkeypatch):
    monkeypatch.setattr(llm, "siap", lambda: False)
    i = aplikasi.baru({"isi": "Kucing jadi satpam", "musik": "misteri"})["id"]
    assert '"musik": "misteri"' in json.loads((video.folder(i) / "catatan.json").read_text("utf8"))["kebutuhan"]
    with pytest.raises(ValueError, match="tidak ada"):
        aplikasi.baru({"isi": "x", "musik": "jazz"})
