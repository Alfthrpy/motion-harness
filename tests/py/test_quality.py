"""Every defect has an example broken on purpose (SPEC-012)."""
import copy
import subprocess

import numpy as np
import pytest
from stage import sound, quality

PEOPLE = {"head": [0.5, 0.35], "radius": 0.18, "distance_apart": 3.0, "turn": 0.2, "hand": [[0.3, 0.8], [0.7, 0.8]], "feet": [{"x": 0.0, "grounded": True}, {"x": 0.2, "grounded": True}], "position": [0, 0, 0]}
R = {"size": [1080, 1920], "total_duration": 6.0, "lines": [{"at": "scenes[0].lines[0]", "start": 0, "end": 5, "character": "a", "text": "Halo."}],
     "rooms": [{"start": 0, "until": 6.0, "subtitle": [{"t": 0, "until": 5, "text": "Halo."}], "camera": [{"t": 0, "shot": "close", "who": "a"}], "characters": [{"name": "a", "events": [{"t": 1, "do": "nod"}]}]}]}
L = {"screen": [{"rooms": 0, "t": i * 0.05, "camera": [0, 1, 3], "characters": {"a": copy.deepcopy(PEOPLE), "b": {**copy.deepcopy(PEOPLE), "head": [1.4, 0.3]}}} for i in range(20)]}


def kind(r, l):
    return {x["kind"] for x in quality.check_layout(r, l) + quality.check_rhythm(r)}


def test_clean():
    assert kind(R, L) == set()


@pytest.mark.parametrize("defect,changes", [
    ("wajah_terpotong", lambda r, l: [f["characters"]["a"].update(head=[1.05, 0.3]) for f in l["screen"]]),
    ("wajah_membelakangi", lambda r, l: [f["characters"]["a"].update(turn=-3) for f in l["screen"]]),
    ("subtitle_di_wajah", lambda r, l: [f["characters"]["a"].update(head=[0.5, 0.68]) for f in l["screen"]]),
    ("wajah_tertutup", lambda r, l: [f["characters"]["a"].update(covered={"fraction": 0.5, "by": "b"}) for f in l["screen"]]),
    ("kaki_meluncur", lambda r, l: [f["characters"]["a"]["feet"][0].update(x=i * 0.05) for i, f in enumerate(l["screen"])]),
    ("potongan_kilat", lambda r, l: r["rooms"][0]["camera"].append({"t": 5.8, "shot": "wide"})),
    ("bidikan_mati", lambda r, l: (r["rooms"][0].update(until=12), r["rooms"][0]["characters"][0].update(events=[]))),
])
def test_defects_are_caught(defect, changes):
    r, l = copy.deepcopy(R), copy.deepcopy(L)
    changes(r, l)
    assert defect in kind(r, l)


def _mp4(f, image, voice):
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", image, *(["-f", "lavfi", "-i", voice] if voice else []), "-t", "4", "-pix_fmt", "yuv420p", *(["-shortest"] if voice else []), str(f)], check=True)
    return {x["kind"] for x in quality.video({**R, "total_duration": 4}, f)}


def test_video_defects(tmp_path):
    f = tmp_path / "a.mp4"
    assert {"frame_kosong", "gambar_macet", "tanpa_suara"} <= _mp4(f, "color=black:s=90x160:r=15", None)
    h = _mp4(f, "testsrc2=s=90x160:r=15", "sine=frequency=300:sample_rate=44100,volume=0.02")
    assert "kenyaringan" in h and "frame_kosong" not in h and "gambar_macet" not in h


def test_all_sounds_are_healthy():
    for n, (f, _) in sound.SOUNDS.items():
        x = f(np.random.default_rng(1))
        assert np.isfinite(x).all() and 0.05 < np.abs(x).max() < 8, n
        assert np.array_equal(x, f(np.random.default_rng(1))), n


@pytest.mark.parametrize("m", ["none", "funny", "sad"])
def test_final_mix(m, tmp_path):
    sr = 44100
    t = np.arange(sr * 2) / sr
    speech = (np.sin(2 * np.pi * 180 * t) * (np.sin(2 * np.pi * 4 * t) > 0) * 0.2).astype(np.float32)
    r = {"id": "x", "total_duration": 8.0, "music": m, "clips": [{"t": 3, "keys": [0, 0]}], "sounds": [], "rooms": [{"set": "warkop@1", "mood": "night", "start": 0, "until": 8.0}]}
    h = sound.mix(r, {(0, 0): (speech, sr, [], [])}, [{"t": 1, "name": "langkah"}], tmp_path / "a.wav")
    assert (h["music_under_dialogue_db"] or -19) <= -15 and bool(h["music"]) == (m != "none")
    assert abs(h["lufs"] + 14) <= 0.5 and h["peak_db"] <= -0.9


def test_prop_and_handover_from_too_far():
    from stage.quality import check_reach
    def R(ke):
        return {"lines": [{"at": "scenes[0].lines[0]", "start": 0, "end": 3, "character": "raka", "text": "x"}], "rooms": [{"start": 0, "until": 5, "characters": [{"name": "raka", "events": [{"do": "give", "prop": "gelas", "to": "ayu", "t": 1}]}, {"name": "ayu", "events": []}]}]}, {"error": ["raka: gelas terlalu jauh (2.1 m) untuk diraih pada detik 2.0; tambahkan jalan lebih dulu"], "screen": [{"t": 1, "characters": {"raka": {"position": [0, 0, 0], "hand": [[0.5, 0.6]]}, "ayu": {"position": [ke, 0, 0]}}}]}
    h = check_reach(*R(3.0))
    assert [x["kind"] for x in h] == ["benda_terlalu_jauh", "beri_terlalu_jauh"] and h[0]["t"] == 2 and h[0]["line"]
    assert len(check_reach(*R(0.9))) == 1


def test_finding_points_to_the_current_line():
    R = {"lines": [{"at": "a", "start": 0, "end": 1}, {"at": "b", "start": 1.0, "end": 3}]}
    assert [quality._line_at(R, t) for t in (0.5, 1.2, 3.2, 9)] == ["a", "b", "b", None]


def test_old_plan_is_not_checked():
    import os
    import shutil
    from stage import tools, video
    d = video.folder("tes-rencana-lama")
    try:
        d.mkdir(parents=True, exist_ok=True)
        for n, t in (("plan.json", 1000), ("direction.json", 2000)):
            (d / n).write_text("{}")
            os.utime(d / n, (t, t))
        for f in (tools.check, tools.render):
            with pytest.raises(ValueError, match="arahan berubah"):
                f("tes-rencana-lama")
    finally:
        shutil.rmtree(d, ignore_errors=True)


def test_small_face_back_view_and_repeated_shot():
    r, l = copy.deepcopy(R), copy.deepcopy(L)
    r["rooms"][0]["camera"] = [{"t": 0, "shot": "wide"}]
    l["screen"] = [{**copy.deepcopy(l["screen"][0]), "t": i * 0.1} for i in range(30)]
    for f in l["screen"]:
        f["characters"]["a"].update(radius=0.06, turn=2.8)
    assert {"wajah_kecil", "pembicara_membelakangi"} <= kind(r, l)
    r["rooms"][0]["camera"] = [{"t": i, "shot": "medium", "who": "a"} for i in range(5)]
    assert "bidikan_berulang" in {x["kind"] for x in quality.check_rhythm(r)}


def test_too_close():
    r, l = copy.deepcopy(R), copy.deepcopy(L)
    l["screen"] = [{**f, "t": i * 0.1, "characters": {"a": {**f["characters"]["a"], "head": [0.3, 0.35]}, "b": {**f["characters"]["b"], "head": [0.8, 0.35], "position": [0.6, 0, 0]}}} for i, f in enumerate(l["screen"])]
    assert "terlalu_rapat" in kind(r, l)


def test_speaker_missing_from_stage():
    r, l = copy.deepcopy(R), copy.deepcopy(L)
    for f in l["screen"]:
        del f["characters"]["a"]
    assert "pembicara_tidak_ada" in kind(r, l)
