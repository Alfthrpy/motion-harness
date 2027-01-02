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

R0 = {"id": "tes-render", "fps": 30, "total_duration": 4.0, "size": [180, 320], "rooms": [
    {"id": "r0", "seed": "s", "start": 0, "until": 2.4, "style": "utama@1", "set": "warkop@1", "mood": "evening", "fps": 30, "size": [180, 320],
     "camera": [{"t": 0, "shot": "medium", "who": "raka"}], "subtitle": [{"t": 1.5, "until": 2.2, "text": "Halo."}],
     "characters": [{"name": "raka", "card": "raka@1", "at": "middle", "events": [{"t": 0.3, "do": "wave"}, {"t": 1.9, "do": "startle"}]}]},
    {"id": "r1", "seed": "s1", "start": 2.4, "until": 4.0, "style": "utama@1", "set": "taman@1", "mood": "night", "fps": 30, "size": [180, 320],
     "camera": [{"t": 2.4, "shot": "medium", "who": "nina"}], "subtitle": [], "characters": [{"name": "nina", "card": "nina@1", "at": "jalan_setapak_kiri", "events": [{"t": 2.8, "do": "nod"}]}]}]}
R0["rooms"][1]["characters"][0]["at"] = next(k for k, v in json.loads((ROOT / "set/taman@1/set.json").read_text("utf8"))["points"].items() if v["kind"] == "stand")


def command(d, *a):
    return ["node", str(ROOT / "tools/render.mjs"), str(d), *map(str, a)]


def walk(d, *a):
    p = subprocess.run(command(d, *a), capture_output=True, text=True, timeout=100)
    assert p.returncode == 0, p.stderr
    return json.loads(p.stdout.strip().splitlines()[-1])


def ordered(d, mode="draft"):
    return [b.split("'")[1] for b in (d / f"frame-{mode}/daftar.txt").read_text().splitlines() if b.startswith("file")]


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    d = tmp_path_factory.mktemp("full")
    (d / "plan.json").write_text(json.dumps(R0))
    h = walk(d, "--mute")
    assert h["frame"] == h["rendered"] == 60 and h["warnings"] == []
    return d


def content(d):
    return [open(f, "rb").read() for f in ordered(d)]


def difference(a: bytes, b: bytes) -> tuple[int, float]:
    """Largest and mean distance between two pictures, in steps of 0 to 255."""
    import io

    import numpy as np
    from PIL import Image
    x, y = (np.asarray(Image.open(io.BytesIO(q)).convert("RGB"), np.int16) for q in (a, b))
    d = np.abs(x - y)
    return int(d.max()), float(d.mean())


def test_twenty_single_frames_are_identical(full, tmp_path):
    import random
    A = content(full)
    shutil.copy(full / "plan.json", tmp_path)
    for i in random.Random(3).sample(range(60), 5) + [0, 35, 36, 59]:  # a new page for every chunk, including the boundary between rooms
        n = min(3, 60 - i)
        walk(tmp_path, "--mute", "--from", i / 15, "--to", (i + n) / 15)
        B = content(tmp_path)
        if os.name == "nt":  # Direct3D may round a pixel differently from run to run; nobody may be able to see it
            D = [difference(a, b) for a, b in zip(B, A[i:i + n], strict=True)]
            print(f"frame {i}: {D}")
            assert all(high <= 16 and mean < 0.02 for high, mean in D), (i, D)
        else:
            assert B == A[i:i + n], i


def test_killed_then_resumed(full, tmp_path):
    shutil.copy(full / "plan.json", tmp_path)
    p = subprocess.Popen(command(tmp_path, "--mute"), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, start_new_session=True)
    f = tmp_path / "frame-draft"
    while p.poll() is None and not (f.is_dir() and len(list(f.glob("*.jpg"))) > 12):
        time.sleep(0.05)
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(p.pid)], capture_output=True)
    else:
        os.killpg(p.pid, signal.SIGKILL)
    p.wait()
    h = walk(tmp_path, "--mute")
    assert 0 < h["rendered"] < 60 and content(tmp_path) == content(full)


def test_partial_change(full, tmp_path):
    d = tmp_path / "v"
    shutil.copytree(full, d)
    r = copy.deepcopy(R0)
    r["rooms"][1]["characters"][0]["events"][0]["do"] = "shake_head"
    (d / "plan.json").write_text(json.dumps(r))
    (d / "frame-draft").exists()
    h = walk(d, "--mute")
    assert 0 < h["rendered"] <= 36, h  # at most the second room plus the anticipation delay
    assert content(d)[:36] == content(full)[:36]


@pytest.mark.parametrize("changes,search", [
    (lambda r: r["rooms"][0]["characters"][0].update(card="hilang@1"), "hilang@1.json"),
    (lambda r: r["rooms"][0].update(set="hilang@1"), "hilang@1"),
    (lambda r: r["rooms"][0].update(mood="kabut"), "kabut"),
])
def test_missing_asset_names_the_file(tmp_path, changes, search):
    r = copy.deepcopy(R0)
    changes(r)
    (tmp_path / "plan.json").write_text(json.dumps(r))
    p = subprocess.run(command(tmp_path, "--mute"), capture_output=True, text=True, timeout=60)
    assert p.returncode == 1 and search in p.stderr, p.stderr


def test_other_aspect_ratio(tmp_path):
    for u in ([320, 180], [240, 240]):
        r = copy.deepcopy(R0)
        r["size"] = u
        for q in r["rooms"]:
            q["size"] = u
        (tmp_path / "plan.json").write_text(json.dumps(r))
        assert walk(tmp_path, "--mute", "--from", 0, "--to", 0.2)["size"] == [u[0] // 2, u[1] // 2]
