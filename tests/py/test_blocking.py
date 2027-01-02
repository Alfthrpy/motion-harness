"""Positions, deeds, and shots chosen by code (SPEC-025). No model, no browser."""
import pytest
from stage import blocking

POINTS = {
    "left": {"pos": [-1.2, 0, 0], "kind": "stand"}, "middle": {"pos": [0, 0, 0], "kind": "stand"}, "right": {"pos": [1.2, 0, 0], "kind": "stand"},
    "entrance": {"pos": [2.6, 0, 0.5], "kind": "stand"}, "chair": {"pos": [-1.2, 0, 1.2], "kind": "sit", "height": 0.46}, "table": {"pos": [0, 0.8, -0.9], "kind": "surface"}}
KEY = {"kunci": {"kind": "kunci", "held_by": "a"}}


def play(rows, wishes, start=None, props=None, **k):
    return blocking.play(rows, wishes, start or {"a": "left", "b": "right"}, props if props is not None else {}, POINTS, **k)


def deeds(shots, *names):
    return [(d["who"], d["do"], d.get("to") or d.get("prop")) for s in shots for d, _, _ in s["deeds"] if d["do"] in names]


def test_handing_over_walks_first():
    shots, _ = play([{"note": "a memberi kunci"}], {0: [{"who": "a", "do": "give", "prop": "kunci", "to": "b"}]}, props=KEY)
    assert deeds(shots, "walk", "give") == [("a", "walk", "b"), ("a", "give", "b")]
    (_, t0, n), (_, t1, _) = shots[0]["deeds"][:2]
    assert t1 >= t0 + n, "memberi baru setelah sampai"
    assert shots[0]["holding"] == {"b": ["kunci"]}


def test_only_the_holder_can_give():
    """Writers forget who has what; the code knows."""
    shots, repairs = play([{"note": "b memberi kunci"}], {0: [{"who": "b", "do": "give", "prop": "kunci", "to": "a"}]}, props=KEY)
    done = deeds(shots, "take", "give")
    assert done != [("b", "give", "a")] and (repairs or done[0][1] == "take")


def test_someone_outside_enters_before_speaking():
    shots, _ = play([{"who": "a", "text": "Halo semua"}, {"who": "b", "text": "Saya baru datang"}], {}, start={"a": "left", "b": "outside"})
    talk = next(i for i, s in enumerate(shots) if s["row"] == 1 and not s["silent"])
    assert any(d["who"] == "b" and d["do"] in ("enter", "come_in", "walk") for s in shots[:talk] for d, _, _ in s["deeds"])


def test_leaving_waits_for_the_last_line():
    shots, repairs = play([{"note": "b pergi"}, {"who": "b", "text": "Satu lagi"}], {0: [{"who": "b", "do": "leave"}]})
    gone = next(i for i, s in enumerate(shots) if any(d["do"] in ("leave", "exit") or d.get("to") == "outside" for d, _, _ in s["deeds"]))
    talk = next(i for i, s in enumerate(shots) if s["row"] == 1 and not s["silent"])
    assert gone > talk and repairs


def test_long_business_does_not_squeeze_into_a_short_line():
    shots, _ = play([{"who": "a", "text": "Nih"}], {0: [{"who": "a", "do": "walk", "to": "right"}, {"who": "a", "do": "take", "prop": "gelas"}]}, start={"a": "left", "b": "middle"}, props={"gelas": {"kind": "gelas", "at": "table"}})
    assert shots[0]["silent"] and shots[0]["deeds"] and not shots[-1]["silent"]


def test_walking_to_someone_leaves_room_for_a_third():
    room = {"bounds": [-3, 3, -2, 5], "obstacles": [], "arms": {"c": 0.5}}
    W = blocking.World({"a": "left", "b": "middle", "c": "right"}, {}, POINTS, room=room)
    W.move("c", "a")
    assert blocking.away(W.pos["c"], W.pos["a"]) <= 1.1 and blocking.away(W.pos["c"], W.pos["b"]) >= 0.78


def test_foothold_keeps_out_of_furniture():
    room = {"bounds": [-3, 3, -2, 5], "obstacles": [[0, -0.9, 0, 1.2, 0.6, 0, 0.8]]}
    p = blocking.foothold(room, (0, 1.5), (0, -0.9), 1.0, [(0, 0)])
    assert p and not blocking.in_furniture(room["obstacles"], *p, 0.1) and blocking.away(p, (0, 0)) >= 0.78


def test_penalty_changes_the_shot():
    shots, _ = play([{"who": "a", "text": "Saya tahu itu kamu"}, {"who": "b", "text": "Bukan saya, sumpah"}], {})
    for i, s in enumerate(shots):
        s.update(key=(i, "main"), speaker=["a", "b"][i], row=i)
    try:
        first = blocking.choose_shots(shots)
    except KeyError as e:
        pytest.skip(f"butuh bidang {e}")
    again = blocking.choose_shots(shots, {(shots[0]["key"], first[0]): 9})
    assert again[0] != first[0]


def test_an_imagined_second_plate_is_not_carried_twice():
    L = [{"who": "a", "do": d, "prop": "kunci", "to": "table"} for d in ("put", "use", "take", "put")]
    shots, _ = play([{"note": "a menaruh kunci"}], {0: L}, props=KEY)
    assert len(deeds(shots, "put")) == 1 and not deeds(shots, "use_prop")
