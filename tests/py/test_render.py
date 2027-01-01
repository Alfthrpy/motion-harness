"""Kontrak render (SPEC-002) diuji pada video kecil yang sungguhan."""
import copy
import json
import os
import shutil
import signal
import subprocess
import time

import pytest
from panggung.lingkungan import AKAR

R0 = {"id": "tes-render", "fps": 30, "durasi": 4.0, "ukuran": [180, 320], "ruang": [
    {"id": "r0", "seed": "s", "mulai": 0, "sampai": 2.4, "gaya": "utama@1", "set": "warkop@1", "suasana": "sore", "fps": 30, "ukuran": [180, 320],
     "kamera": [{"t": 0, "bidik": "sedang", "siapa": "raka"}], "subtitle": [{"t": 1.5, "sampai": 2.2, "teks": "Halo."}],
     "tokoh": [{"nama": "raka", "kartu": "raka@1", "di": "tengah", "kejadian": [{"t": 0.3, "lakukan": "lambai"}, {"t": 1.9, "lakukan": "kaget"}]}]},
    {"id": "r1", "seed": "s1", "mulai": 2.4, "sampai": 4.0, "gaya": "utama@1", "set": "taman@1", "suasana": "malam", "fps": 30, "ukuran": [180, 320],
     "kamera": [{"t": 2.4, "bidik": "sedang", "siapa": "nina"}], "subtitle": [], "tokoh": [{"nama": "nina", "kartu": "nina@1", "di": "jalan_setapak_kiri", "kejadian": [{"t": 2.8, "lakukan": "angguk"}]}]}]}
R0["ruang"][1]["tokoh"][0]["di"] = next(k for k, v in json.loads((AKAR / "set/taman@1/set.json").read_text("utf8"))["titik"].items() if v["jenis"] == "berdiri")


def perintah(d, *a):
    return ["node", str(AKAR / "alat/render.mjs"), str(d), *map(str, a)]


def jalan(d, *a):
    p = subprocess.run(perintah(d, *a), capture_output=True, text=True, timeout=100)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def urut(d, mode="draf"):
    return [b.split("'")[1] for b in (d / f"frame-{mode}/daftar.txt").read_text().splitlines() if b.startswith("file")]


@pytest.fixture(scope="module")
def penuh(tmp_path_factory):
    d = tmp_path_factory.mktemp("penuh")
    (d / "rencana.json").write_text(json.dumps(R0))
    h = jalan(d, "--bisu")
    assert h["frame"] == h["dirender"] == 60 and h["peringatan"] == []
    return d


def isi(d):
    return [open(f, "rb").read() for f in urut(d)]


def test_dua_puluh_frame_sendirian_identik(penuh, tmp_path):
    import random
    A = isi(penuh)
    shutil.copy(penuh / "rencana.json", tmp_path)
    for i in random.Random(3).sample(range(60), 5) + [0, 35, 36, 59]:  # halaman baru tiap potong, termasuk batas antar ruang
        n = min(3, 60 - i)
        jalan(tmp_path, "--bisu", "--dari", i / 15, "--sampai", (i + n) / 15)
        assert isi(tmp_path) == A[i:i + n], i


def test_dimatikan_paksa_lalu_lanjut(penuh, tmp_path):
    shutil.copy(penuh / "rencana.json", tmp_path)
    p = subprocess.Popen(perintah(tmp_path, "--bisu"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    f = tmp_path / "frame-draf"
    while p.poll() is None and not (f.is_dir() and len(list(f.glob("*.jpg"))) > 12):
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    h = jalan(tmp_path, "--bisu")
    assert 0 < h["dirender"] < 60 and isi(tmp_path) == isi(penuh)


def test_perubahan_sebagian(penuh, tmp_path):
    d = tmp_path / "v"
    shutil.copytree(penuh, d)
    r = copy.deepcopy(R0)
    r["ruang"][1]["tokoh"][0]["kejadian"][0]["lakukan"] = "geleng"
    (d / "rencana.json").write_text(json.dumps(r))
    (d / "frame-draf").exists()
    h = jalan(d, "--bisu")
    assert 0 < h["dirender"] <= 36, h  # paling banyak ruang kedua ditambah jeda ancang-ancang
    assert isi(d)[:36] == isi(penuh)[:36]


@pytest.mark.parametrize("ubah,cari", [
    (lambda r: r["ruang"][0]["tokoh"][0].update(kartu="hilang@1"), "hilang@1.json"),
    (lambda r: r["ruang"][0].update(set="hilang@1"), "hilang@1"),
    (lambda r: r["ruang"][0].update(suasana="kabut"), "kabut"),
])
def test_aset_hilang_menyebut_nama(tmp_path, ubah, cari):
    r = copy.deepcopy(R0)
    ubah(r)
    (tmp_path / "rencana.json").write_text(json.dumps(r))
    p = subprocess.run(perintah(tmp_path, "--bisu"), capture_output=True, text=True, timeout=60)
    assert p.returncode == 1 and cari in p.stderr, p.stderr


def test_rasio_lain(tmp_path):
    for u in ([320, 180], [240, 240]):
        r = copy.deepcopy(R0)
        r["ukuran"] = u
        for q in r["ruang"]:
            q["ukuran"] = u
        (tmp_path / "rencana.json").write_text(json.dumps(r))
        assert jalan(tmp_path, "--bisu", "--dari", 0, "--sampai", 0.2)["ukuran"] == [u[0] // 2, u[1] // 2]
