"""Checks an agent's direction and turns it into a timed plan (SPEC-008)."""
import json
import re
from pathlib import Path

import numpy as np

from .environment import ROOT
from .music import COMMANDS, music_names
from .suggest import choices
from .voice.timing import split, plain

TEMPO = ("slow", "normal", "fast")
SINGLE_SHOTS = ("extreme_close", "close", "medium", "full")
CAMERA_MOVES = ("cut", "pan", "smooth", "push_in", "pull_out", "hold")
FREE_TARGETS = ("left", "right", "top", "bottom", "camera", "front")
LINE_KEYS = {"character", "text", "emotion", "addressee", "tempo", "gap", "pause", "stress", "spelling", "camera", "camera_move", "actions", "interrupt", "sounds", "music", "card"}
SCENE_KEYS = {"intent", "set", "mood", "positions", "emotion", "facing", "props", "lines", "modules", "music", "time", "backdrop"}
TOP_KEYS = {"id", "title", "style", "set", "mood", "voice", "characters", "scenes", "music", "script", "story", "subtitle", "size", "time", "narrator"}
NARRATOR = "narrator"  # a voice without a body; may speak in any scene
_CARD_KEYS = {"kind", "duration", "delay", "on_word", "before_word", "after_word", "color", "highlight", "brand", "logo", "address"}
CARD_KEYS = {"ponsel": _CARD_KEYS | {"label", "typed", "button", "result", "cap", "each"}, "outro": _CARD_KEYS | {"by", "text", "image", "asleep", "notes"}}
TIMING_KEYS = ("on_word", "before_word", "after_word")


def _load(path: Path):
    return json.loads(path.read_text("utf8"))


def library() -> dict:
    """Every name that may be used right now."""
    props = re.findall(r"^  ([a-z_]+): \[", (ROOT / "engine/props.js").read_text("utf8"), re.M)
    from .sound import SOUNDS
    return {
        "characters": sorted(f.stem for f in (ROOT / "characters").glob("*@*.json")), "set": sorted(f.parent.name for f in (ROOT / "set").glob("*@*/set.json")),
        "style": sorted(f.stem for f in (ROOT / "styles").glob("*@*.json")), "modules": sorted(f.stem for f in (ROOT / "modules").glob("*.js")),
        "actions": _load(ROOT / "library/actions.json"), "emotion": _load(ROOT / "library/emotions.json"), "props": props, "sounds": list(SOUNDS),
        "motion": {f.stem: _load(f) for f in (ROOT / "library/gestures").glob("*.json")}}


class DirectionError(ValueError):
    def __init__(self, errors: list[str], limit: int = 10):
        self.errors = errors
        extra_part = f"\n(dan {len(errors) - limit} lagi; perbaiki ini dulu)" if len(errors) > limit else ""
        super().__init__("Arahan belum bisa dipakai:\n- " + "\n- ".join(errors[:limit]) + extra_part)


def character_name(t) -> tuple[str, str]:
    if isinstance(t, dict):
        k = str(t.get("card", ""))
        return t.get("name") or k.split("@")[0], k
    return str(t).split("@")[0], str(t)


def parse_camera(k, character: list[str], props: list[str], speaker: str | None = None):
    """"close_raka" -> {shot, who}. Returns (camera, error)."""
    if isinstance(k, dict):
        b = k.get("shot")
        if b not in (*SINGLE_SHOTS, "two", "shoulder", "wide", "prop", "free"):
            return None, f'bidik "{b}" tidak ada. {choices(b, [*SINGLE_SHOTS, "two", "shoulder", "wide", "prop", "free"])}'
        for s in [k.get("who") or []] if isinstance(k.get("who"), str) else [k.get("who") or []][0]:
            if s not in character:
                return None, f'siapa "{s}" tidak ada di video ini. {choices(s, character)}'
        return dict(k), None
    k = str(k)
    if k == "wide":
        return {"shot": "wide"}, None
    if k in SINGLE_SHOTS and speaker in character:  # the size alone means whoever is speaking
        return {"shot": k, "who": speaker}, None
    if k in ("two", "two_a_b") and len(character) == 2:
        return {"shot": "two", "who": list(character)}, None
    for b in SINGLE_SHOTS:
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            return ({"shot": b, "who": s}, None) if s in character else (None, f'tokoh "{s}" tidak ada di video ini. {choices(s, character)}')
    for b in ("two", "shoulder"):
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            if len(character) < 2:
                return None, f'"{k}" perlu dua tokoh yang hadir di adegan ini; yang punya posisi: {", ".join(character) or "belum ada. Isi posisi di adegan"}'
            for x in character:
                if s.startswith(x + "_") and s[len(x) + 1:] in character:
                    return {"shot": b, "who": [x, s[len(x) + 1:]]}, None
            return None, f'"{k}" perlu dua tokoh, misalnya {b}_{character[0]}_{character[-1]}'
    if k.startswith("prop_"):
        return ({"shot": "prop", "prop": k[5:]}, None) if k[5:] in props else (None, f'benda "{k[5:]}" tidak ada di adegan ini. {choices(k[5:], props)}')
    example = ["wide", *(f"{b}_{t}" for t in character for b in SINGLE_SHOTS), *(f"two_{a}_{b}" for a in character for b in character if a != b), *(f"shoulder_{a}_{b}" for a in character for b in character if a != b)]
    return None, f'"{k}" tidak dikenal. {choices(k, example)}'


def find_word(text: str, word: str) -> int | None:
    """Position of a word in the text; "pulang#2" means the second occurrence. A phrase of several words is represented by its first word."""
    number = 1
    m = re.match(r"^(.*)#(\d+)$", word)
    if m:
        word, number = m[1], int(m[2])
    everything, wanted = [plain(k) for k in split(text)["shown"]], [plain(k) for k in word.split() if plain(k)]
    if not wanted:
        return None
    matches = [i for i in range(len(everything)) if everything[i:i + len(wanted)] == wanted]
    return matches[number - 1] if len(matches) >= number else None


def check(A: dict, P: dict | None = None) -> list[str]:
    P = P or library()
    g: list[str] = []
    if not isinstance(A, dict):
        return ["arahan harus berupa satu objek JSON"]

    def unknown(where, d, allowed):
        for k in d:
            if k not in allowed:
                g.append(f'{where}: "{k}" tidak dikenal. {choices(k, sorted(allowed), "Yang ada", 20)}')

    unknown("direction", A, TOP_KEYS)
    for k, items in (("style", P["style"]),):
        if A.get(k, "utama@1") not in items:
            g.append(f'{k}: "{A.get(k)}" tidak ada. {choices(A.get(k), items)}')
    if A.get("narrator") is not None and not isinstance(A["narrator"], dict):
        g.append('narrator: tulis objek, misalnya {"voice": "M3", "tempo": "normal"}')
    names = []
    for i, t in enumerate(A.get("characters") or []):
        n, k = character_name(t)
        names.append(n)
        if n == NARRATOR:
            g.append(f'characters[{i}]: "narrator" sudah dipakai untuk suara tanpa tubuh. Pakai nama lain')
        if k not in P["characters"]:
            g.append(f'characters[{i}]: "{k}" tidak ada. {choices(k, P["characters"])}. Tokoh baru dibuat dengan alat create tokoh')
    if len(set(names)) < len(names):
        g.append('characters: ada nama yang sama. Pakai {"name": "penjaga2", "card": "penjaga@1"}')
    g += _check_music("music", A.get("music", "none"))
    if not A.get("scenes"):
        g.append("scenes: isi minimal satu adegan berisi baris")
        return g
    style = _load(ROOT / "styles" / f"{A.get('style', 'utama@1')}.json") if A.get("style", "utama@1") in P["style"] else {"mood": {}}
    prev_set, prev_props, prev_positions = A.get("set"), {}, {}
    for i, s in enumerate(A["scenes"]):
        where = f"scenes[{i}]"
        if not isinstance(s, dict):
            g.append(f"{where}: harus berupa objek")
            continue
        unknown(where, s, SCENE_KEYS)
        st = s.get("set") or prev_set
        su = s.get("mood") or A.get("mood", "evening")
        points, kinds = {}, {}
        if st not in P["set"]:
            g.append(f'{where}.set: "{st}" tidak ada. {choices(st, P["set"])}. Set baru dibuat dengan alat create set')
        else:
            D = _load(ROOT / "set" / st / "set.json")
            points, kinds = D["points"], {k: v["kind"] for k, v in D["points"].items()}
        if style["mood"] and su not in style["mood"]:
            g.append(f'{where}.mood: "{su}" tidak ada. {choices(su, style["mood"])}')
        if st != prev_set:
            prev_props, prev_positions = {}, {}
        prev_set = st
        if "music" in s:
            g += _check_music(f"{where}.music", s["music"])
        for dj, d in ((where, s), ("direction", A if not i else {})):
            if "time" in d and not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", str(d["time"])):
                g.append(f'{dj}.time: tulis seperti "08:40"')
        if not s.get("intent"):
            g.append(f"{where}.intent: tulis satu kalimat, apa yang harus terjadi atau terasa di adegan ini")
        g += _check_backdrop(f"{where}.backdrop", s.get("backdrop"))
        props = dict(prev_props)
        for n, b in (s.get("props") or {}).items():
            if not isinstance(b, dict):
                g.append(f'{where}.props.{n}: tulis {{"kind": "gelas", "at": "on_table"}}')
                continue
            if "shapes" in b:
                from .characters import check_shapes
                g += check_shapes(b, f"{where}.props.{n}")
            elif b.get("kind") not in P["props"]:
                g.append(f'{where}.props.{n}.kind: "{b.get("kind")}" tidak ada. {choices(b.get("kind"), P["props"])}. Benda lain bisa digambar sendiri dengan "size" dan "shapes"; lihat guide free')
            if b.get("held_by"):
                if b["held_by"] not in names:
                    g.append(f'{where}.props.{n}.held_by: "{b["held_by"]}" tidak ada. {choices(b["held_by"], names)}')
            elif points and b.get("at") not in points:
                put = [k for k, v in kinds.items() if v == "surface"]
                g.append(f'{where}.props.{n}.at: "{b.get("at")}" tidak ada di {st}. {choices(b.get("at"), put or points)}')
            props[n] = b
        prev_props = props
        pos = {**prev_positions, **(s.get("positions") or {})}
        for n, q in (s.get("positions") or {}).items():
            if n not in names:
                g.append(f'{where}.positions: "{n}" bukan tokoh video ini. {choices(n, names)}')
            elif q != "outside" and points and (q not in points or kinds[q] not in PLACES):
                g.append(f'{where}.positions.{n}: "{q}" tidak bisa ditempati di {st}. {choices(q, [k for k, v in kinds.items() if v in PLACES])}')
        if points:
            entering = _entering(s, names, pos)
            present = [n for n in names if pos.get(n, "outside") != "outside" or n in entering]
            if not present and names and not (st == BLANK or s.get("modules") or any(isinstance(b, dict) and b.get("character") == NARRATOR for b in s.get("lines") or [])):
                g.append(f"{where}.positions: tentukan tempat tokoh, misalnya {{\"{names[0] if names else 'raka'}\": \"{next((k for k, v in kinds.items() if v == 'stand'), '')}\"}}. {choices('', [k for k, v in kinds.items() if v in PLACES])}")
            used = [q for q in pos.values() if q != "outside"]
            for q in {q for q in used if used.count(q) > 1}:
                g.append(f'{where}.positions: titik "{q}" dipakai lebih dari satu tokoh')
        else:
            present = names
        leaving, walks_again = {}, set()
        for j, b in enumerate(s.get("lines") or []):
            for a in (b.get("actions") or []) if isinstance(b, dict) else []:
                if isinstance(a, dict) and a.get("do") == "walk" and a.get("to") == "outside":
                    leaving.setdefault(a.get("who", b.get("character")), j)
        for j, b in enumerate(s.get("lines") or []):
            if not isinstance(b, dict) or not points:
                continue
            for n in {b.get("character"), *(a.get("who") for a in b.get("actions") or [] if isinstance(a, dict))} - {None}:
                if n in entering and j < entering[n]:
                    g.append(f'{where}.lines[{j}]: {n} masih di luar. Ia masuk di baris {entering[n]}; pindahkan aksi jalan masuknya ke sini atau lebih awal')
                elif n in leaving and j > leaving[n] and n not in walks_again:
                    walks_again.add(n)
                    g.append(f"{where}.lines[{j}]: {n} sudah keluar di baris {leaving[n]}. Untuk masuk lagi, mulai adegan baru")
        prev_positions = {**pos, **{n: next((a["to"] for b in s["lines"] for a in b.get("actions") or [] if a.get("who", b.get("character")) == n and a.get("do") == "walk" and a.get("to") in points), _door(points)) for n in entering}, **dict.fromkeys(leaving, "outside")} if points and not g else pos
        for n, e in (s.get("emotion") or {}).items():
            if n not in (*names, NARRATOR):
                g.append(f'{where}.emotion: "{n}" bukan tokoh video ini. {choices(n, names)}')
            if e not in P["emotion"]:
                g.append(f'{where}.emotion.{n}: "{e}" tidak ada. {choices(e, P["emotion"], limit=20)}')
        for j, mo in enumerate(s.get("modules") or []):
            n = mo.get("name") if isinstance(mo, dict) else mo
            if n not in P["modules"]:
                g.append(f'{where}.modules[{j}]: "{n}" tidak ada. {choices(n, P["modules"])}. Modul baru dibuat dengan alat create modul')
        if not s.get("lines"):
            g.append(f'{where}.lines: kosong. Isi dialog, atau {{"pause": 1.5, "actions": [...]}} untuk adegan tanpa kata')
        for j, b in enumerate(s.get("lines") or []):
            g += _check_line(f"{where}.lines[{j}]", b, P, names, present, points, kinds, props, unknown, st)
    g += compare_script(A)
    return g


BLANK = "blank@1"


def _check_backdrop(where: str, b) -> list[str]:
    """A colour, or several from top to bottom. Only the blank stage shows it."""
    colors = [b] if isinstance(b, str) else b
    if b is None or isinstance(colors, list) and 1 <= len(colors) <= 5 and all(isinstance(c, str) and re.fullmatch(r"#[0-9a-fA-F]{6}", c) for c in colors):
        return []
    return [f'{where}: tulis warna seperti "#12343b", atau daftar 2 sampai 5 warna dari atas ke bawah']


def _door(points: dict) -> str:
    """The point where people enter and leave: the door, or the end of the street in outdoor sets."""
    return next((n for n in ("entrance", "far_left", "far_right") if n in points), None) or max((n for n, v in points.items() if v["kind"] == "stand"), key=lambda n: abs(points[n]["pos"][0]))


def _entering(s: dict, names: list[str], pos: dict) -> dict[str, int]:
    """Characters who start outside and then walk in: the line number where each one enters."""
    h = {}
    for j, b in enumerate(s.get("lines") or []):
        for a in (b.get("actions") or []) if isinstance(b, dict) else []:
            if isinstance(a, dict) and a.get("do") == "walk" and a.get("to") != "outside":
                n = a.get("who", b.get("character"))
                if n in names and pos.get(n, "outside") == "outside":
                    h.setdefault(n, j)
    return h


def _check_line(where, b, P, names, present, points, kinds, props, unknown, st):
    g = []
    if not isinstance(b, dict):
        return [f"{where}: harus berupa objek"]
    unknown(where, b, LINE_KEYS)
    text = b.get("text", "")
    if not text and "pause" not in b:
        g.append(f'{where}: isi "text", atau "pause" dalam detik untuk baris tanpa kata')
    if "pause" in b and not (isinstance(b["pause"], (int, float)) and 0.1 <= b["pause"] <= 8):
        g.append(f"{where}.pause: isi detik antara 0.1 dan 8")
    if text and len(text) > 300:
        g.append(f"{where}.text: {len(text)} huruf. Pecah menjadi beberapa baris, maksimal 300")
    if text and b.get("character") not in (*present, NARRATOR):
        t = b.get("character")
        g.append(f'{where}.character: "{t}" ' + ("belum punya posisi di adegan ini" if t in names else f"tidak ada. {choices(t, [*present, NARRATOR])}"))
    if b.get("emotion") and b["emotion"] not in P["emotion"]:
        g.append(f'{where}.emotion: "{b["emotion"]}" tidak ada. {choices(b["emotion"], P["emotion"], limit=20)}')
    if b.get("addressee") and b["addressee"] not in (*present, *FREE_TARGETS, *points):
        g.append(f'{where}.addressee: "{b["addressee"]}" tidak ada. {choices(b["addressee"], [*present, "camera"])}')
    if b.get("tempo") and b["tempo"] not in TEMPO:
        g.append(f'{where}.tempo: "{b["tempo"]}" tidak ada. {choices(b["tempo"], TEMPO)}')
    if "gap" in b and not (isinstance(b["gap"], (int, float)) and 0 <= b["gap"] <= 5):
        g.append(f"{where}.gap: isi detik antara 0 dan 5")
    for k in b.get("stress") or []:
        if find_word(text, k) is None:
            g.append(f'{where}.stress: "{k}" tidak ada di teks. {choices(plain(k), [plain(x) for x in text.split()])}')
    if "camera" in b:
        _, e = parse_camera(b["camera"], present, list(props), b.get("character"))
        if e:
            g.append(f"{where}.camera: {e}")
    if b.get("camera_move") and b["camera_move"] not in CAMERA_MOVES:
        g.append(f'{where}.camera_move: "{b["camera_move"]}" tidak ada. {choices(b["camera_move"], CAMERA_MOVES)}')
    music = b.get("music") or []
    if not isinstance(music, list) or not all(isinstance(m, dict) for m in music):
        g.append(f'{where}.music: harus daftar perintah, misalnya [{{"do": "stop", "before_word": "..."}}]. Musik untuk satu adegan ditulis di adegan: "music": "funny"')
        music = []
    for n, m in enumerate(music):
        if m.get("do") not in COMMANDS:
            g.append(f'{where}.music[{n}].do: "{m.get("do")}" tidak ada. {choices(m.get("do"), COMMANDS)}')
        if "song" in m:
            g += _check_music(f"{where}.music[{n}].song", m["song"])
    items = [(f"{where}.actions[{n}]", a, True) for n, a in enumerate(b.get("actions") or [])] + [(f"{where}.sounds[{n}]", a, False) for n, a in enumerate(b.get("sounds") or [])] + [(f"{where}.music[{n}]", a, None) for n, a in enumerate(music)]
    cards = b.get("card") or []
    if not isinstance(cards, list):
        g.append(f'{where}.card: harus daftar, misalnya [{{"kind": "ponsel", "brand": "...", "typed": "..."}}]')
        cards = []
    for n, k in enumerate(cards):
        items.append((f"{where}.card[{n}]", k, None))
        g += _check_card(f"{where}.card[{n}]", k) if isinstance(k, dict) else []
    for da, a, is_action in items:
        if not isinstance(a, dict):
            g.append(f"{da}: harus berupa objek, misalnya " + ('{"do": "nod", "on_word": "..."}' if is_action else '{"name": "gelas", "on_word": "..."}'))
            continue
        for w in TIMING_KEYS:
            if w in a:
                if not text:
                    g.append(f"{da}.{w}: baris ini tidak punya teks; pakai tunda (detik dari awal baris)")
                elif find_word(text, str(a[w])) is None:
                    everything = [plain(x) for x in text.split()]
                    g.append(f'{da}.{w}: "{a[w]}" tidak ada di teks. {choices(plain(str(a[w]).split("#")[0]), everything, "Kata yang ada")}')
        if is_action is None:
            continue
        if not is_action:
            if a.get("name") not in P["sounds"]:
                g.append(f'{da}.name: "{a.get("name")}" tidak ada. {choices(a.get("name"), P["sounds"], limit=30)}')
            continue
        who = a.get("who", b.get("character"))
        if who not in present:
            g.append(f'{da}.who: "{who}" tidak ada di adegan ini. {choices(who, present)}')
        k = a.get("do")
        if isinstance(k, dict):
            g += _check_sequence(f"{da}.do", k)
            continue
        if k in P["motion"]:
            continue
        if k not in P["actions"]:
            g.append(f'{da}.do: "{k}" tidak ada. {choices(k, [*P["actions"], *P["motion"]], limit=40)}. Bila memang belum ada, rangkai sendiri: {{"name": "...", "steps": [{{"duration": 0.3, "body": {{"tilt": 10}}}}]}}')
            continue
        for w in P["actions"][k]["required"]:
            if w not in a:
                g.append(f'{da}: "{k}" perlu "{w}" ({P["actions"][k]["content"][w]})')
        ke = a.get("to")
        if ke is not None:
            allowed = [*names, *points, *props] + (list(FREE_TARGETS) if k not in ("walk", "give") else [])
            if k == "give":
                allowed = [n for n in present if n != who]
            if k == "walk":
                allowed = [*present, *(t for t, v in kinds.items() if v in ("stand", "sit", "surface")), *props, "outside"]
            if ke not in allowed:
                g.append(f'{da}.to: "{ke}" tidak ada{" di " + st if st else ""}. {choices(ke, allowed, limit=20)}')
        if k == "sit" and a.get("at") and kinds.get(a["at"]) != "sit":
            g.append(f'{da}.at: "{a["at"]}" bukan tempat duduk. {choices(a["at"], [t for t, v in kinds.items() if v == "sit"])}')
        if k == "lie" and a.get("at") and kinds.get(a["at"]) != "lie":
            g.append(f'{da}.at: "{a["at"]}" bukan tempat berbaring. {choices(a["at"], [t for t, v in kinds.items() if v == "lie"])}')
        if k == "hold" and a.get("part") not in ("cheek", "forehead", "belly", "chest"):
            g.append(f'{da}.part: "{a.get("part")}" tidak ada. {choices(a.get("part"), ["cheek", "forehead", "belly", "chest"])}')
        if k == "put" and a.get("at") and kinds.get(a["at"]) != "surface":
            g.append(f'{da}.at: "{a["at"]}" bukan tempat menaruh. {choices(a["at"], [t for t, v in kinds.items() if v == "surface"])}')
        if a.get("prop") is not None and a["prop"] not in props:
            g.append(f'{da}.prop: "{a["prop"]}" belum ada di adegan. {choices(a["prop"], props)}. Tambahkan di scenes[].props')
        if k == "emotion" and a.get("become") not in P["emotion"]:
            g.append(f'{da}.become: "{a.get("become")}" tidak ada. {choices(a.get("become"), P["emotion"], limit=20)}')
    return g


DISHES = {"piring", "gelas", "cangkir"}  # eaten or drunk from, so they stay; as in engine/props.js
REACHING = ("take", "put", "give", "eat")
MOVING = (*REACHING, "walk", "sit", "stand", "lie")


def deed_offsets(actions: list, speaker, duration: float) -> dict[int, float]:
    """When on the line each deed without its own time happens: one person's deeds follow each other, and a hand goes out a moment into the sentence so the legs can get there."""
    by_person = {}
    for a in actions:
        if isinstance(a.get("do"), str) and a["do"] in MOVING and not any(k in a for k in (*TIMING_KEYS, "delay")):
            by_person.setdefault(a.get("who", speaker), []).append(a)
    result = {}
    for L in by_person.values():
        first = min(0.8, duration * 0.35) if L[0]["do"] in REACHING else 0.0
        step = max(0.95, (duration - first) / len(L))
        result |= {id(a): round(first + n * step, 3) for n, a in enumerate(L)}
    return result


PLACES = ("stand", "sit", "lie")  # kinds of set points a character can occupy
BODY_PARTS = {"head": {"turn": 100, "lift": 43, "tilt": 34}, "body": {"turn": 360, "tilt": 86, "lean": 51, "rise": 2, "crouch": 1, "shift": 2, "squash": 0.35},
          "hand_left": {"side": 1, "top": 1, "front": 1}, "hand_right": {"side": 1, "top": 1, "front": 1},
          "face": {k: 1.5 for k in ("eyelids", "smile", "brows", "brow_tilt", "brow_split", "wide_eyes", "squint", "cheeks", "sweat", "waver", "mouth_tilt", "width", "open", "round", "gaze_y")}}
DRAWN_MOVES = {"angle": (-360, 360), "grow": (-1, 3), "side": (-3, 3), "up": (-3, 3)}  # parts drawn by hand, by name
QUALITIES = ("plain", "soft", "heavy", "hesitant", "jerky", "springy")


def _check_music(where: str, m) -> list[str]:
    from .songs import MOODS
    N = music_names()
    return [] if m in N else [f'{where}: "{m}" tidak ada. {choices(m, ["none", *MOODS])}. Lagu tertentu: cari musik']


def _check_card(where: str, k: dict) -> list[str]:
    if k.get("kind") not in CARD_KEYS:
        return [f'{where}.kind: "{k.get("kind")}" tidak ada. {choices(k.get("kind"), CARD_KEYS)}']
    allowed = CARD_KEYS[k["kind"]]
    g = [f'{where}: "{n}" tidak dikenal. {choices(n, sorted(allowed), "Yang ada", 20)}' for n in k if n not in allowed]
    for n in ("text", "result"):
        if n in k and not (isinstance(k[n], list) and 0 < len(k[n]) <= 6 and all(isinstance(x, str) for x in k[n])):
            g.append(f"{where}.{n}: isi daftar 1 sampai 6 kalimat pendek")
    for n in ("logo", "image"):
        j = k.get(n)
        if j is not None:
            f = (ROOT / str(j)).resolve()
            if not f.is_relative_to(ROOT / "assets") or not f.is_file() or f.suffix not in (".svg", ".png", ".jpg", ".webp"):
                g.append(f'{where}.{n}: "{j}" tidak ada. Simpan gambar svg, png, jpg, atau webp di folder assets/brands/')
    for n in ("color", "highlight"):
        if n in k and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(k[n])):
            g.append(f'{where}.{n}: tulis seperti "#2c3a9e"')
    if "duration" in k and not (isinstance(k["duration"], (int, float)) and 0.5 <= k["duration"] <= 15):
        g.append(f"{where}.duration: isi detik antara 0.5 dan 15")
    return g


def _place_card(items: list[dict], k: dict, start: float, finished: float) -> None:
    """Adjacent cards of the same kind become one, so the phone screen does not slide in and out on every line."""
    content = {n: v for n, v in k.items() if n not in (*TIMING_KEYS, "delay", "duration")}
    prev = items[-1] if items else None
    if prev and prev["kind"] == k["kind"] and start - prev["until"] < 0.5:
        prev.update(content, until=round(finished, 3))
    else:
        prev = {**content, "t": round(start, 3), "until": round(finished, 3)}
        items.append(prev)
    if "result" in k:
        prev["result_t"] = round(start, 3)


def _check_sequence(where, r):
    """Free-form sequence: body part, time, quality. Its limits are physical, not taste."""
    g = []
    L = r.get("steps")
    if not isinstance(L, list) or not L:
        return [f'{where}.steps: isi minimal satu langkah, misalnya [{{"duration": 0.3, "head": {{"tilt": 15}}}}]']
    for i, l in enumerate(L):
        for k, v in l.items():
            if k in ("duration", "after"):
                if not isinstance(v, (int, float)) or not 0 <= v <= 6:
                    g.append(f"{where}.steps[{i}].{k}: isi detik antara 0 dan 6")
            elif k == "quality":
                if v not in QUALITIES:
                    g.append(f'{where}.steps[{i}].quality: "{v}" tidak ada. {choices(v, QUALITIES)}')
            elif k == "drawn":
                for n, q in v.items() if isinstance(v, dict) else [("?", None)]:
                    if not isinstance(q, dict) or not q or any(x not in DRAWN_MOVES or isinstance(y, bool) or not isinstance(y, (int, float)) or not DRAWN_MOVES[x][0] <= y <= DRAWN_MOVES[x][1] for x, y in q.items()):
                        g.append(f'{where}.steps[{i}].drawn.{n}: tulis misalnya {{"sayap": {{"angle": 40}}}}; angle -360..360, grow -1..3, side dan up -3..3')
            elif k not in BODY_PARTS:
                g.append(f'{where}.steps[{i}]: bagian "{k}" tidak ada. {choices(k, [*BODY_PARTS, "duration", "after", "quality"])}')
            elif not isinstance(v, dict):
                g.append(f'{where}.steps[{i}].{k}: tulis misalnya {{"{next(iter(BODY_PARTS[k]))}": 0.5}}')
            else:
                for n, x in v.items():
                    if n not in BODY_PARTS[k]:
                        g.append(f'{where}.steps[{i}].{k}: "{n}" tidak ada. {choices(n, BODY_PARTS[k], limit=16)}')
                    elif not isinstance(x, (int, float)) or abs(x) > BODY_PARTS[k][n]:
                        g.append(f"{where}.steps[{i}].{k}.{n}: {x} di luar batas -{BODY_PARTS[k][n]} sampai {BODY_PARTS[k][n]}")
    return g


_EQUIVALENTS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _canonical(t: str) -> list[str]:
    """Normalises equivalent punctuation (straight/curly quotes, ellipsis); words and tone are still compared exactly."""
    return [k for k in t.translate(_EQUIVALENTS).replace("…", "...").split() if k != "-"]


def spoken_words(t: str) -> str:
    """What is said aloud: a note in parentheses is for the actor, not for the voice."""
    return " ".join(re.sub(r"\([^)]*\)", " ", t).split())


def _dialogue(script: str) -> list[tuple[str, str]]:
    """Owner script: "NAME: sentence" per line. Other lines count as notes."""
    return [(m[1].strip().lower().replace(" ", "_"), spoken) for m in _DIALOGUE_LINE.finditer(script) if (spoken := spoken_words(m[2]))]


_DIALOGUE_LINE = re.compile(r"^\s*([\w .]{1,30}?)\s*(?:\([^)]*\))?\s*:\s*(\S.*)$", re.M)


def number_script(script: str) -> str:
    """Script for the agent: every dialogue line gets a number, so the agent points to a line and does not copy the sentence."""
    n = iter(range(1, 10 ** 6))
    return _DIALOGUE_LINE.sub(lambda m: f"[{next(n)}] {m[0].strip()}" if spoken_words(m[2]) else m[0], script)


def fill_from_script(A: dict) -> list[str]:
    """Replace {"script": 12} with the character and sentence from the script. Returns the errors; missing and repeated lines are named together."""
    wanted, used, g = _dialogue(A.get("script") or ""), [], []
    for i, s in enumerate(A.get("scenes") or []):
        for j, b in enumerate((s.get("lines") or []) if isinstance(s, dict) else []):
            if not isinstance(b, dict) or "script" not in b:
                continue
            n = b["script"]
            if not isinstance(n, int) or not 1 <= n <= len(wanted):
                g.append(f"scenes[{i}].lines[{j}].script: {n!r} tidak ada. Isi nomor 1 sampai {len(wanted)}" if wanted else f"scenes[{i}].lines[{j}].script: video ini tidak punya naskah pemilik; tulis tokoh dan teks")
                continue
            b.pop("script")
            b["character"], b["text"] = wanted[n - 1]
            used.append(n)
    if used and not g and not any(b.get("text") for s in A["scenes"] for b in s["lines"] if (b.get("character"), b.get("text")) not in wanted):
        missing, duplicates = sorted(set(range(1, len(wanted) + 1)) - set(used)), sorted({n for n in used if used.count(n) > 1})
        if missing:
            g.append(f"nomor naskah yang belum dipakai: {', '.join(map(str, missing))}")
        if duplicates:
            g.append(f"nomor naskah yang dipakai dua kali: {', '.join(map(str, duplicates))}")
        if not missing and not duplicates and used != sorted(used):
            n = next(b for a, b in zip(used, used[1:]) if b < a)
            g.append(f"urutan naskah tidak boleh ditukar: nomor {n} terlambat")
    return g


def compare_script(A: dict) -> list[str]:
    """The dialogue must match the owner's script word for word."""
    if not A.get("script"):
        return []
    wanted = _dialogue(A["script"])
    if not wanted:
        return ['naskah: tidak ada dialog yang terbaca. Tulis per baris: "NAMA: kalimat"']
    # one script sentence may be split over several direction lines; what is compared is the sequence of words
    a = [(k, n, i) for i, (n, t) in enumerate(wanted) for k in _canonical(t)]
    b = [(k, str(x.get("character")), f"scenes[{i}].lines[{j}]") for i, s in enumerate(A["scenes"]) if isinstance(s, dict) for j, x in enumerate(s.get("lines") or []) if isinstance(x, dict) for k in _canonical(str(x.get("text") or ""))]
    for p, q in zip(a, b):
        if p[0] != q[0]:
            return [f'{q[2]}.text: "{q[0]}" seharusnya "{p[0]}". Dialog naskah pemilik tidak boleh diubah: "{wanted[p[2]][1]}"']
        if p[1] != q[1]:
            return [f'{q[2]}.character: di naskah kalimat ini milik "{p[1]}", bukan "{q[1]}"']
    if len(a) > len(b):
        return [f'dialog naskah belum lengkap. Lanjutkan dari: "{wanted[a[len(b)][2]][1]}"']
    if len(b) > len(a):
        return [f'{b[len(a)][2]}.text: dialog ini tidak ada di naskah pemilik: "{b[len(a)][0]} ..."']
    return []


# ---------------------------------------------------------------- mouth and subtitles
VOWELS = {"a": (0.92, 0.0), "e": (0.55, 0.0), "i": (0.36, -0.1), "o": (0.66, 0.85), "u": (0.4, 1.0)}
CLOSED_CONSONANTS, TEETH_CONSONANTS = set("mbp"), set("fvw")


def mouth_shapes(words: list[dict], t0: float, x: np.ndarray | None = None, sr: int = 1) -> list[dict]:
    """Mouth shape per sound. Closes fully on m, b, p and in silence; the opening follows the energy of the voice."""
    energy = None
    if x is not None and len(x):
        n = max(1, sr // 100)
        m = len(x) // n
        energy = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) if m else None
        peak = float(np.percentile(energy, 92)) + 1e-6 if energy is not None else 1

    def loudness_at(t):
        if energy is None:
            return 1.0
        i = min(len(energy) - 1, max(0, int(t * 100)))
        return float(np.clip((energy[max(0, i - 2):i + 3].max() / peak) ** 0.55, 0.25, 1.08))

    u = []
    last = -1.0
    for k in words:
        a, b = k["start"], k["end"]
        if a - last > 0.09:
            if last >= 0:
                u.append((last + 0.05, 0, 0))
            u.append((a - 0.045, 0, 0))
        h = re.sub(r"[^a-z]", "", plain(k["text"])) or "aa"  # digits and symbols: plain open and close
        if h == "aa":
            h = "asala" * max(1, round((b - a) / 0.35))
        h = re.sub(r"ng|ny|kh|sy", "n", h)
        weights = [1.0 if c in VOWELS else 0.62 for c in h]
        t, s = a, (b - a) / sum(weights)
        for c, w in zip(h, weights):
            d = w * s
            q = t + d * 0.5
            if c in VOWELS:
                u.append((q, VOWELS[c][0] * loudness_at(q), VOWELS[c][1]))
            elif c in CLOSED_CONSONANTS:
                u += [(t + d * 0.22, 0, 0), (t + d * 0.78, 0, 0)]
            elif c in TEETH_CONSONANTS:
                u.append((q, 0.1, 0.25))
            else:
                u.append((q, 0.22 * loudness_at(q), 0.0))
            t += d
        last = b
    if u:
        u.append((last + 0.06, 0, 0))
    u.sort(key=lambda p: p[0])
    done = []
    for t, b, o in u:
        if done and t + t0 - done[-1]["t"] < 0.012:
            if b == 0:
                done[-1].update(open=0, round=0)
            continue
        done.append({"t": round(t + t0, 3), "open": round(b, 2), "round": round(o, 2)})
    return done


CONNECTIVES = {"yang", "di", "ke", "dari", "dan", "atau", "tapi", "buat", "untuk", "sama", "dengan", "kalau", "karena", "supaya", "biar", "jadi", "terus", "pas", "waktu", "soalnya", "padahal", "sampai", "sebelum", "sesudah", "habis"}
STICKY_WORDS = CONNECTIVES | {"tidak", "nggak", "gak", "jangan", "belum", "sudah", "udah", "mau", "bisa", "harus", "lagi", "akan", "se", "satu", "dua", "tiga", "jam", "bu", "pak", "mbah", "mas", "mbak", "si", "paling", "sangat", "para", "ini", "itu"} - {"lagi", "ini", "itu"}


def split_subtitles(words: list[dict], t0: float, max_chars: int = 24) -> list[dict]:
    """Cut by phrase: at punctuation, before connectives, and balanced. Never leaves one short word alone while the sentence still fits."""
    result, sentence = [], [[]]
    for k in words:
        if sentence[-1] and k["start"] - sentence[-1][-1]["end"] > 0.45:
            sentence.append([])
        sentence[-1].append(k)
        if re.search(r"[.?!…:;]$", k["text"]):
            sentence.append([])

    def span_length(a, b, K):
        return len(" ".join(q["text"] for q in K[a:b]))
    for K in filter(None, sentence):
        n = len(K)
        cheapest = [0.0] + [float("inf")] * n
        came_from = [0] * (n + 1)
        for b in range(1, n + 1):
            for a in range(max(0, b - 6), b):
                p = span_length(a, b, K)
                if p > max_chars and b - a > 1:
                    continue
                c = cheapest[a] + 1.0 + ((max_chars * 0.75 - p) / max_chars) ** 2 * 2 + (1.5 if b - a == 1 and n > 1 and p < 9 else 0)
                if b < n:
                    last, first = K[b - 1]["text"], plain(K[b]["text"])
                    c += -0.8 if last.endswith(",") else -0.3 if first in CONNECTIVES else 0.4
                    c += 1.2 if plain(last) in STICKY_WORDS else 0
                if c < cheapest[b]:
                    cheapest[b], came_from[b] = c, a
        cuts, b = [], n
        while b:
            cuts.append((came_from[b], b))
            b = came_from[b]
        for a, b in reversed(cuts):
            result.append({"t": round(K[a]["start"] + t0, 3), "until": round(K[b - 1]["end"] + t0, 3), "text": " ".join(k["text"] for k in K[a:b])})
    for a, b in zip(result, result[1:]):  # hold until the next segment so it does not flicker
        a["until"] = b["t"] if b["t"] - a["until"] < 0.35 else round(a["until"] + 0.18, 3)
    if result:
        result[-1]["until"] = round(result[-1]["until"] + 0.22, 3)
    return result


def stresses(words: list[dict], chosen: set[int], t0: float, x=None, sr=1) -> list[float]:
    """Words that get a movement accent: the requested ones, plus energetic words spaced far enough apart."""
    strengths = []
    for i, k in enumerate(words):
        e = float(np.sqrt(np.mean(x[int(k["start"] * sr):int(k["end"] * sr) + 1] ** 2))) if x is not None and len(x) else 1
        strengths.append((i in chosen, e * min(1.4, len(plain(k["text"])) / 5), i))
    picked = []
    for chosen_, _, i in sorted(strengths, reverse=True):
        t = words[i]["start"] + 0.3 * (words[i]["end"] - words[i]["start"])
        if chosen_ or all(abs(t - q) > 0.95 for q in picked):
            picked.append(t)
    return [round(t + t0, 3) for t in sorted(picked)]


# ---------------------------------------------------------------- laying out time
def default_pause(text: str) -> float:
    e = text.rstrip(" \"'”’)")
    return 0.55 if e.endswith(("...", "…")) else 0.3 if e.endswith((".", "!", "?")) else 0.16


def _random(*k):
    from random import Random
    return Random("/".join(map(str, k))).random()


def compile_plan(A: dict, voices: dict, P: dict | None = None) -> dict:
    """direction + audio per line -> plan. voices[(i, j)] = (x, sr, words, warnings)."""
    P = P or library()
    cards = dict(character_name(t) for t in A.get("characters") or [])
    names = list(cards)
    t, rooms, clips, sounds, warnings, line_map = 0.35, [], [], [], [], []
    music = [{"t": 0.0, "song": A.get("music", "none")}]
    set_, mood = A.get("set"), A.get("mood", "evening")
    positions, emotion, props = {}, {}, {}
    eaten: set[str] = set()
    vid = A.get("id", "video")
    for i, s in enumerate(A["scenes"]):
        new_set = s.get("set") or set_
        new_mood = s.get("mood") or A.get("mood", "evening")
        if new_set != set_ and i:
            positions, props = {}, {}
        set_, mood = new_set, new_mood
        positions = {**positions, **(s.get("positions") or {})}
        entering = _entering(s, names, positions)
        continues = bool(rooms) and not entering and new_set == rooms[-1]["set"] and new_mood == rooms[-1]["mood"] and not s.get("positions") and not s.get("props") and not s.get("modules") and not s.get("facing") and not s.get("time") and not s.get("backdrop") and not rooms[-1]["modules"]
        emotion = {**emotion, **(s.get("emotion") or {})}
        props = {**{n: b for n, b in props.items() if n not in eaten}, **(s.get("props") or {})}  # what was eaten does not reappear
        eaten = {x["prop"] for b in s["lines"] for x in b.get("actions") or [] if x.get("do") == "eat" and x.get("prop") and (props.get(x["prop"]) or {}).get("kind") not in DISHES}
        if not continues:
            if rooms:
                rooms[-1]["until"] = round(t, 3)
            door = _door(_set_points(set_)) if _set_points(set_) else None
            present = [n for n in names if positions.get(n, "outside") != "outside" or n in entering]
            rooms.append({"id": f"{vid}-{len(rooms)}", "seed": f"{vid}/{len(rooms)}", "start": round(t, 3) if rooms else 0.0, "style": A.get("style", "utama@1"), "set": set_, **({"door": door} if door else {}), "mood": mood, "fps": 30, "size": A.get("size", [1080, 1920]),
                          "characters": [{"name": n, "card": cards[n], "at": door if n in entering else positions[n], **({"appears": 1e9} if n in entering else {}), "emotion": emotion.get(n, "neutral"), **({"facing": s["facing"][n]} if n in (s.get("facing") or {}) else {}), "events": [], "speech": [], "stresses": []} for n in present],
                          "props": [{"name": n, **b} for n, b in props.items()], **({"time": clock} if (clock := s.get("time") or A.get("time")) else {}), **({"backdrop": s["backdrop"]} if s.get("backdrop") else {}), "camera": [], "subtitle": [], "card": [], "modules": [m if isinstance(m, dict) else {"name": m} for m in s.get("modules") or []]})
        elif s.get("emotion"):
            for n, e in s["emotion"].items():
                q = next((x for x in rooms[-1]["characters"] if x["name"] == n), None)
                if q:
                    q["events"].append({"t": round(t, 3), "do": "emotion", "become": e})
        R = rooms[-1]
        if "music" in s:
            music.append({"t": round(t, 3) if i else 0.0, "song": s["music"]})
        T = {x["name"]: x for x in R["characters"]}
        speaker = None
        last_shot = None
        for j, b in enumerate(s["lines"]):
            text, who = b.get("text", ""), b.get("character")
            start = t
            if b.get("interrupt") and j:
                start = max(t - 0.55, 0)
            words, x, sr = [], None, 1
            if text:
                x, sr, words, line_warnings = voices[(i, j)]
                warnings += [f"scenes[{i}].lines[{j}]: {q}" for q in line_warnings]
                clips.append({"t": round(start, 3), "keys": [i, j], "character": who})
                duration = len(x) / sr
                speaker_track = T.get(who) or {"speech": [], "stresses": [], "events": []}  # the narrator has no body
                speaker_track["speech"] += mouth_shapes(words, start, x, sr)
                speaker_track["stresses"] += stresses(words, {find_word(text, k) for k in b.get("stress") or []}, start, x, sr)
                if A.get("subtitle", True):
                    R["subtitle"] += split_subtitles(words, start)
                if b.get("emotion") and emotion.get(who) != b["emotion"]:
                    speaker_track["events"].append({"t": round(max(0, start - 0.14), 3), "do": "emotion", "become": b["emotion"]})
                    emotion[who] = b["emotion"]
            else:
                duration = float(b["pause"])
            line_map.append({"at": f"scenes[{i}].lines[{j}]", "start": round(start, 3), "end": round(start + duration, 3), "character": who, "text": text, "words": [{**k, "start": round(k["start"] + start, 3), "end": round(k["end"] + start, 3)} for k in words]})

            offsets = deed_offsets(b.get("actions") or [], who, duration)

            def time_of(a):
                d = float(a.get("delay", offsets.get(id(a), 0)))
                for w in TIMING_KEYS:
                    if w in a and words:
                        k = words[find_word(text, str(a[w]))]
                        return start + d + {"on_word": k["start"] - 0.06, "before_word": k["start"] - 0.4, "after_word": k["end"] + 0.04}[w]
                return start + d
            turning = set()
            for a in b.get("actions") or []:
                n = a.get("who", who)
                e = {k: v for k, v in a.items() if k not in (*TIMING_KEYS, "who", "delay")}
                if isinstance(e["do"], str) and e["do"] in P["motion"]:
                    e["do"] = P["motion"][e["do"]]
                e["t"] = round(max(0.0, time_of(a)), 3)
                T[n]["events"].append(e)
                if e["do"] in ("look", "glance", "face", "walk", "point", "take", "put", "give"):
                    turning.add(n)
                if e["do"] == "emotion":
                    emotion[n] = e["become"]
                if e["do"] == "walk":  # without words, the line does not end before the character is halfway there
                    if T[n].get("appears") == 1e9:
                        T[n]["appears"] = round(e["t"] - 0.02, 3)
                    positions[n] = "outside" if e["to"] == "outside" else e["to"] if (_set_points(set_).get(e["to"]) or {}).get("kind") in PLACES else positions[n]
                if e["do"] in ("sit", "lie") and e.get("at"):
                    positions[n] = e["at"]
            for a in b.get("music") or []:
                music.append({"t": round(max(0.0, time_of(a)), 3), "do": a["do"], **({"song": a["song"]} if "song" in a else {})})
            for a in b.get("sounds") or []:
                sounds.append({"t": round(max(0.0, time_of(a)), 3), "name": a["name"], "strength": a.get("strength", 1.0)})
            # listeners turn to the speaker after varying delays; the speaker looks at the person spoken to
            if text and who in T:
                ke = b.get("addressee") or (speaker if speaker and speaker != who else next((n for n in T if n != who and positions.get(n, "outside") != "outside"), "camera"))
                if who not in turning and (speaker != who or b.get("addressee")):
                    T[who]["events"].append({"t": round(max(0, start - 0.1), 3), "do": "look", "to": ke})
                if speaker != who:
                    for n in T:
                        if n not in (who, *turning):
                            T[n]["events"].append({"t": round(start + 0.16 + 0.34 * _random(vid, i, j, n), 3), "do": "look", "to": who})
                # listeners react in the middle and at the end of a sentence, unless the direction already gives them an action on this line
                busy = {a.get("who", who) for a in b.get("actions") or []}
                for n in T:
                    if n != who and n not in busy and duration > 1.0 and positions.get(n, "outside") != "outside":
                        for ke_, u in enumerate((0.45, 0.95) if duration > 2.6 else (0.9,)):
                            if _random(vid, i, j, n, "simak", ke_) < 0.8:
                                T[n]["events"].append({"t": round(start + duration * u + 0.25 * _random(vid, i, j, n, ke_), 3), "do": "_listen", "feeling": emotion.get(n, "neutral")})
            # camera
            if "camera" in b:
                k, _ = parse_camera(b["camera"], list(T), list(props), who)
                k["motion"] = b.get("camera_move", k.get("motion", "cut"))
            else:
                k = _default_camera(R, T, who if who in T else None, j, speaker, last_shot, b)
            if k:
                tk = start - 0.1 if R["camera"] else R["start"]
                if k["shot"] == "wide" and who in T:
                    k["speaking"] = who
                R["camera"].append({"t": round(max(R["start"], tk), 3), **k})
                last_shot = k
                # the wide shot is long enough to introduce the place; the rest of the sentence moves to the speaker so the face is readable
                moving = any(e.get("do") in ("walk", "jump", "sit", "lie", "stand") for e in b.get("actions") or [])
                if k["shot"] == "wide" and words and len(T) > 1 and who in T and not moving and not k.get("fixed"):
                    switch_at = next((q["start"] for q in words[1:] if q["start"] >= 1.0), None)
                    if switch_at and duration - switch_at >= 0.9:
                        last_shot = {"shot": "medium", "who": who, "motion": "cut"}
                        R["camera"].append({"t": round(start + switch_at - 0.06, 3), **last_shot})
            if text and who in T:
                speaker = who
            last = start + duration + (float(b["gap"]) if "gap" in b else default_pause(text) if text else 0)
            for a in b.get("card") or []:
                m = round(max(R["start"], time_of(a)), 3)
                _place_card(R["card"], a, m, m + a["duration"] if "duration" in a else last)
            t = last
    for k in rooms[-1]["card"]:  # a card that reaches the end closes the video; it does not vanish before the last frame
        if k["until"] >= t - 0.05:
            k["until"] = round(t + 1, 3)
    t += 0.45
    rooms[-1]["until"] = round(t, 3)
    for R in rooms:
        R["total_duration"] = round(t, 3)
        if R["modules"]:  # modules can follow the voice word by word
            R["lines"] = [{"t": b["start"], "until": b["end"], "who": b["character"], "text": b["text"], "words": [{"text": w["word"] if "word" in w else w.get("text", ""), "t": w["start"], "until": w["end"]} for w in b["words"]]} for b in line_map if b["text"] and b["start"] < R["until"] and b["end"] > R["start"]]
        for x in R["characters"]:
            x["events"].sort(key=lambda e: e["t"])
        if not R["camera"]:
            R["camera"] = [{"t": R["start"], "shot": "wide"}]
        if A.get("subtitle", True):
            for a, b in zip(R["subtitle"], R["subtitle"][1:]):
                a["until"] = min(a["until"], b["t"])
    return {"id": vid, "title": A.get("title", vid), "fps": 30, "size": A.get("size", [1080, 1920]), "total_duration": round(t, 3), "music": music, "rooms": rooms, "clips": clips, "sounds": sounds, "lines": line_map, "warnings": warnings}


def _set_points(name_set: str) -> dict:
    return _load(ROOT / "set" / name_set / "set.json")["points"]


def _default_camera(R, T, who, j, speaker, prev, b):
    """Safe choice when the agent names no camera: introduce the room, then follow whoever speaks."""
    people = list(T)
    if not people:
        return {"shot": "wide", "motion": "cut"} if j == 0 else None
    if j == 0:
        return {"shot": "two", "who": people[:2], "motion": "cut"} if len(people) > 1 else {"shot": "medium", "who": people[0], "motion": "cut"}
    if who and who != speaker:
        size = "medium" if prev and prev.get("shot") == "close" and _random(R["seed"], j) < 0.45 else "close"
        return {"shot": size, "who": who, "motion": "cut"}
    return None


def summarise(R: dict) -> dict:
    return {"total_duration": R["total_duration"], "rooms": len(R["rooms"]), "lines": len(R["lines"]), "warnings": R["warnings"][:5]}


