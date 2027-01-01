"""The render contract (SPEC-002), tested on a small but real video."""
import copy
import json
import os
import shutil
import signal
import subprocess
import time

import pytest
from stage.environment import ROOT

R0 = {"id": "tes-render", "fps": 30, "durasi": 4.0, "ukuran": [180, 320], "ruang": [
    {"id": "r0", "seed": "s", "mulai": 0, "sampai": 2.4, "gaya": "utama@1", "set": "warkop@1", "suasana": "sore", "fps": 30, "ukuran": [180, 320],
     "kamera": [{"t": 0, "bidik": "sedang", "siapa": "raka"}], "subtitle": [{"t": 1.5, "sampai": 2.2, "teks": "Halo."}],
     "tokoh": [{"nama": "raka", "kartu": "raka@1", "di": "tengah", "kejadian": [{"t": 0.3, "lakukan": "lambai"}, {"t": 1.9, "lakukan": "kaget"}]}]},
    {"id": "r1", "seed": "s1", "mulai": 2.4, "sampai": 4.0, "gaya": "utama@1", "set": "taman@1", "suasana": "malam", "fps": 30, "ukuran": [180, 320],
     "kamera": [{"t": 2.4, "bidik": "sedang", "siapa": "nina"}], "subtitle": [], "tokoh": [{"nama": "nina", "kartu": "nina@1", "di": "jalan_setapak_kiri", "kejadian": [{"t": 2.8, "lakukan": "angguk"}]}]}]}
R0["ruang"][1]["tokoh"][0]["di"] = next(k for k, v in json.loads((ROOT / "set/taman@1/set.json").read_text("utf8"))["titik"].items() if v["jenis"] == "berdiri")


def command(d, *a):
    return ["node", str(ROOT / "tools/render.mjs"), str(d), *map(str, a)]


def walk(d, *a):
    p = subprocess.run(command(d, *a), capture_output=True, text=True, timeout=100)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def ordered(d, mode="draf"):
    return [b.split("'")[1] for b in (d / f"frame-{mode}/daftar.txt").read_text().splitlines() if b.startswith("file")]


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    d = tmp_path_factory.mktemp("penuh")
    (d / "rencana.json").write_text(json.dumps(R0))
    h = walk(d, "--mute")
    assert h["frame"] == h["dirender"] == 60 and h["peringatan"] == []
    return d


def content(d):
    return [open(f, "rb").read() for f in ordered(d)]


def test_twenty_single_frames_are_identical(full, tmp_path):
    import random
    A = content(full)
    shutil.copy(full / "rencana.json", tmp_path)
    for i in random.Random(3).sample(range(60), 5) + [0, 35, 36, 59]:  # a new page for every chunk, including the boundary between rooms
        n = min(3, 60 - i)
        walk(tmp_path, "--mute", "--from", i / 15, "--to", (i + n) / 15)
        assert content(tmp_path) == A[i:i + n], i


def test_killed_then_resumed(full, tmp_path):
    shutil.copy(full / "rencana.json", tmp_path)
    p = subprocess.Popen(command(tmp_path, "--mute"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    f = tmp_path / "frame-draf"
    while p.poll() is None and not (f.is_dir() and len(list(f.glob("*.jpg"))) > 12):
        time.sleep(0.05)
    os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    h = walk(tmp_path, "--mute")
    assert 0 < h["dirender"] < 60 and content(tmp_path) == content(full)


def test_partial_change(full, tmp_path):
    d = tmp_path / "v"
    shutil.copytree(full, d)
    r = copy.deepcopy(R0)
    r["ruang"][1]["tokoh"][0]["kejadian"][0]["lakukan"] = "geleng"
    (d / "rencana.json").write_text(json.dumps(r))
    (d / "frame-draf").exists()
    h = walk(d, "--mute")
    assert 0 < h["dirender"] <= 36, h  # at most the second room plus the anticipation delay
    assert content(d)[:36] == content(full)[:36]


@pytest.mark.parametrize("changes,search", [
    (lambda r: r["ruang"][0]["tokoh"][0].update(kartu="hilang@1"), "hilang@1.json"),
    (lambda r: r["ruang"][0].update(set="hilang@1"), "hilang@1"),
    (lambda r: r["ruang"][0].update(suasana="kabut"), "kabut"),
])
def test_missing_asset_names_the_file(tmp_path, changes, search):
    r = copy.deepcopy(R0)
    changes(r)
    (tmp_path / "rencana.json").write_text(json.dumps(r))
    p = subprocess.run(command(tmp_path, "--mute"), capture_output=True, text=True, timeout=60)
    assert p.returncode == 1 and search in p.stderr, p.stderr


def test_other_aspect_ratio(tmp_path):
    for u in ([320, 180], [240, 240]):
        r = copy.deepcopy(R0)
        r["ukuran"] = u
        for q in r["ruang"]:
            q["ukuran"] = u
        (tmp_path / "rencana.json").write_text(json.dumps(r))
        assert walk(tmp_path, "--mute", "--from", 0, "--to", 0.2)["ukuran"] == [u[0] // 2, u[1] // 2]
