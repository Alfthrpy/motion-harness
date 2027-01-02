"""The assembler: every card is valid, the same seed gives the same person, and people are easy to tell apart."""
import itertools
import json
from random import Random

from stage import cast, characters
from stage.environment import ROOT


def brief(r: Random) -> dict:
    return {k: r.sample(v, r.randint(0, 2)) if k == "extras" else r.choice(v) for k, v in cast.FIELDS.items()}


def whole(k: dict, i: int = 0) -> dict:
    return {"id": f"uji{i}@1", "name": "Uji", "role": "penguji", "traits": "teliti", "speaking_style": "pelan", "catchphrases": [], "voice": {"dalang": "M1"}, **k}


def test_any_brief_makes_a_valid_card():
    r = Random(1)
    for i in range(600):
        b = brief(r)
        assert characters.check(whole(cast.grow(b, str(i), cast.dna(str(i % 20))), i)) == [], b


def test_same_seed_same_person():
    b = brief(Random(3))
    assert cast.grow(b, "a", cast.dna("x")) == cast.grow(b, "a", cast.dna("x")) != cast.grow(b, "b", cast.dna("x"))


def test_shipped_cards_are_still_valid():
    for f in (ROOT / "characters").glob("*.json"):
        assert characters.check(json.loads(f.read_text("utf8"))) == [], f.name


def test_one_cast_is_easy_to_tell_apart():
    r, weak = Random(5), 0
    for w in range(12):
        D, L = cast.dna(f"w{w}"), []
        for i in range(4):
            L.append(cast.choose(brief(r), f"{w}/{i}", D, L))
        weak += sum(cast.distance(a, b) < 1.0 for a, b in itertools.combinations(L, 2))
    assert weak <= 2  # of 72 pairs


def test_twenty_owners_who_ask_for_the_same_cast_get_different_people():
    """The release criterion of SPEC-022: the same answers in twenty installations may not give the same picture."""
    b = {"species": "manusia", "build": "biasa", "outfit": "santai", "age": "dewasa", "gender": "perempuan", "hat": "", "extras": []}
    L = [cast.choose(b, f"{i}/a/0", cast.dna(str(i)), []) for i in range(20)]
    D = [cast.distance(x, y) for x, y in itertools.combinations(L, 2)]
    assert min(D) > 0.15 and sum(D) / len(D) > 0.9
    assert len({tuple(cast.dna(str(i))["palette"]) for i in range(200)}) == 200
