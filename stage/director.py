"""The director (SPEC-025): a script becomes a finished video in a fixed number of questions. The model decides what things mean; blocking.py and the checker decide where, which hand, and which shot.

State: video/<id>/director.json. The result is an ordinary direction.json that anyone may change; a direction changed by someone else is never overwritten.
"""
import hashlib
import json
import re
import subprocess
import time

from . import blocking, eyes, llm, quality, review, tools, video, world
from .direction import _dialogue, _load, _set_points, compile_plan, find_word, library
from .environment import ROOT
from .llm import TEXT, maybe, obj, one_of

ROUNDS, LOOKS, HOLDS = 7, 2, 3  # measuring rounds, looks by the eyes, silent reactions added per scene
OUTSIDE, NARROW = "outside", 24
FACES = {"hold_cheek": "cheek", "hold_forehead": "forehead", "hold_belly": "belly", "hold_chest": "chest"}
NOT_A_GESTURE = {"walk", "sit", "lie", "stand", "take", "put", "give", "eat", "emotion", "look", "glance", "face", "hold", "type", "relax"}
STICKY = {"fold_arms", "hands_on_hips", "think"}
MUSIC = ("funny", "relaxed", "cheerful", "tense", "sad", "touching", "mystery")


class Stop(Exception):
    """The work pauses here; the text says why."""


# ---------------------------------------------------------------- script
HEADER = re.compile(r"^\W*ADEGAN\s*\d+\s*[-:–]\s*(?P<rest>.+)$", re.I)


def read_script(text: str) -> list[dict]:
    """Scenes of a script: {"set", "mood", "event", "rows": [{"who", "text", "note"} | {"note"}]}. Words stay exactly as written."""
    scenes = []

    def scene(**k):
        scenes.append({"set": "", "mood": "", "event": "", "rows": [], **k})
    for x in text.splitlines():
        if m := HEADER.match(x):
            part = re.split(r"\s+[-–]\s+", m["rest"], maxsplit=1)
            place, _, mood = (y.strip() for y in part[0].partition(","))
            scene(set=place, mood=mood, event=part[1].strip() if len(part) > 1 else "")
            continue
        if not x.strip():
            continue
        if not scenes:
            scene()
        R = scenes[-1]["rows"]
        said, notes = _dialogue(x), [n.strip() for n in re.findall(r"\(([^)]*)\)", x) if n.strip()]
        if said:
            R.append({"who": said[0][0], "text": said[0][1], **({"note": "; ".join(notes)} if notes else {})})
        elif notes or not re.match(r"^\W*(judul|set|tokoh|naskah|rencana)\b", x, re.I):
            note = "; ".join(notes) or x.strip()
            if R and "text" not in R[-1]:
                R[-1]["note"] += "; " + note
            else:
                R.append({"note": note})
    return [s for s in scenes if s["rows"]]


def newest_cards() -> dict[str, str]:
    """One card per person: the newest version."""
    best = {}
    for i in library()["characters"]:
        base, _, v = i.partition("@")
        if base not in best or int(v or 1) > int(best[base].partition("@")[2] or 1):
            best[base] = i
    return best


def numbered(rows: list[dict], extra: dict | None = None) -> str:
    return "\n".join(f"[{i}] " + (f"{r['who']}: {r['text']}" + (f"  ({r['note']})" if r.get("note") else "") if "text" in r else f"(tanpa kata: {r['note']})") + (f"   << {extra[i]} >>" if extra and extra.get(i) else "") for i, r in enumerate(rows))


# ---------------------------------------------------------------- questions
WRITE = """Kamu penulis drama pendek Indonesia untuk kartun: tokoh 2D yang bermain di ruang 3D. Dari kebutuhan pemilik, tulis naskahnya.
"kind": "drama" bila tokoh bermain dan berdialog dengan tokoh dan tempat yang ada di daftar. "other" bila pemilik meminta bentuk lain (penjelasan, narasi, teks bergerak, tanpa tokoh) atau ceritanya tidak mungkin tanpa tempat atau benda yang tidak ada di daftar; kosongkan sisanya. Peran umum seperti ibu, teman, atau atasan dimainkan tokoh yang paling cocok di daftar, dengan nama tokoh itu.
"scenes": satu adegan untuk satu tempat dan satu saat. Cerita di bawah satu menit biasanya cukup satu adegan; pindah hanya bila ceritanya butuh tempat atau waktu lain.
Baris berisi "who" nama tokoh dan "text" kalimatnya, atau "who": "note" dengan "text" tindakan singkat tanpa kata yang bisa dimainkan. Yang bicara harus hadir; tanpa suara telepon. Kejadian penting terdengar atau terlihat dari perbuatan.
Benda yang bisa dipegang hanya: {props}.

{guides}

# Tokoh
{cast}

# Tempat
{places}"""
LISTEN = """Kamu penonton biasa yang mendengar dialog ini sekali, sambil lalu. Jangan menebak dengan murah hati. Tulis ceritanya dalam dua kalimat, lalu hal yang membingungkan atau bertentangan, paling banyak lima, dengan kutipan. Kosongkan bila tidak ada."""
CAST = """Pilih tempat, waktu, dan kartu tokoh untuk naskah ini. Nama yang tidak punya kartu sendiri dimainkan kartu yang paling cocok umur dan sifatnya; satu kartu untuk satu orang."""
STAGE = """Kamu sutradara yang menata perbuatan di panggung. Wajah dan kamera dikerjakan sesudah ini. Mesin sudah mengurus cara berjalan, menoleh, tangan mana, dan jarak; kamu memutuskan siapa melakukan apa pada baris mana.

Tempat: {name}. {purpose}
Titik yang ada: {points}
Jarak antartitik dalam meter: {distances}

- "start": tempat tiap tokoh saat adegan dibuka. Pilih yang masuk akal bagi perannya di tempat ini, dan dekat dengan lawan bicaranya (0,9 sampai 1,9 m). "outside" hanya untuk yang datang belakangan.
- "props": benda yang benar-benar dipegang atau dipindahkan dalam cerita, di titik taruh atau sudah di tangan tokoh.
- "rows": perbuatan pada tiap baris, urut. Semua keterangan dalam kurung harus terjadi, dan janji dalam dialog ("saya ambil", "ini uangnya") harus terlihat dilakukan pada baris itu. Yang lain kosong: kebanyakan baris memang tidak berisi perbuatan.
- Perbuatan: {deeds}.
- Ingat siapa yang memegang benda pada tiap saat. Yang berikutnya bicara jangan disuruh pergi.
- "goal": siapa mau apa dan apa yang berubah, satu kalimat."""
ACT = """Kamu pengarah akting dan kamera. Perbuatan sudah ditetapkan di dalam << >>. Tugasmu perasaan, gerak tubuh, tekanan kata, reaksi, dan siapa yang dilihat penonton. Sudut kamera dicari mesin.

- Reaksi lebih kuat daripada kalimat. Saat ada kata yang mengubah keadaan, isi "listener": siapa yang terkena, perasaan barunya, dan kata pemicunya.
- Perasaan berubah mengikuti kejadian. Yang berbohong terlihat gugup di saat yang salah; yang yakin baru goyah saat terpojok.
- "gesture" hanya untuk momen yang membutuhkannya, kira-kira satu dari tiga baris, dan jangan mengulang gerak yang sama. Anggukan kecil, tangan saat bicara, dan saling menoleh sudah otomatis.
- "show": siapa yang paling menarik dilihat pada baris itu. "listener" bila wajah yang mendengar lebih bercerita, "both" bila hubungan atau jaraknya penting, "hands" bila benda di tangan penting.
- "weight": "peak" untuk satu atau dua momen terpenting seluruh adegan, "strong" untuk beberapa, sisanya "normal".
- "after": "cut" bila langsung disambar, "breath" bila perlu dicerna, "hold" bila penonton perlu menatap wajah yang terkena sesudah kalimat itu. "hold" paling banyak {holds} kali.
- "music": suasana adegan. "start": perasaan tiap tokoh saat adegan dibuka.

Perasaan: {emotions}
Gerak: {gestures}"""
WATCH = """Kamu penonton teliti. Tiap panel adalah satu saat dari video kartun, berlabel nomornya. Untuk tiap panel ada daftar yang seharusnya terlihat. Jawab hanya dari yang benar-benar tampak.
"seen": apa yang tampak, singkat. "problem": yang paling mengganggu, atau "none". Gaya gambar, latar yang terpotong, dan gerak tangan sesaat bukan masalah. Wajah yang hanya tampak dari samping bukan masalah.
- face_hidden: wajah yang penting tertutup, membelakangi, atau di luar gambar
- prop_unseen: benda yang harus terlihat tidak tampak atau tidak dikenali
- covered: perabot atau orang lain menutupi bagian penting
- wrong_feeling: wajahnya jelas bertentangan dengan perasaan yang diminta
- someone_missing: orang yang harus ada tidak tampak
"sure": true hanya bila kamu yakin."""
PROBLEMS = ("none", "face_hidden", "prop_unseen", "covered", "wrong_feeling", "someone_missing")


def story_schema(people, sets) -> dict:
    return obj({"kind": one_of(("drama", "other")), "title": TEXT, "plan": TEXT, "scenes": {"type": "array", "items": obj({"set": maybe(one_of(sets)), "mood": one_of(("morning", "evening", "night", "tense")),
                "rows": {"type": "array", "items": obj({"who": one_of([*people, "note"]), "text": TEXT})}})}})


def script_text(S: dict) -> str:
    """The story as a script, the same form an owner would paste."""
    return "\n\n".join(f"ADEGAN {i} - {x['set'] or ''}, {x['mood']} - {S['title']}\n" + "\n".join(f"{r['who'].upper()}: {r['text']}" if r["who"] != "note" else f"({r['text'].strip('()')})" for r in x["rows"] if r["text"]) for i, x in enumerate(S["scenes"], 1))


def stage_schema(rows: list[dict], people: list[str], points: dict, kinds: list[str]) -> dict:
    spots, tables = [n for n, v in points.items() if v["kind"] in blocking.ENTITY], [n for n, v in points.items() if v["kind"] == "surface"]
    step = obj({"who": one_of(people), "do": one_of(blocking.DEEDS), "prop": maybe({"$ref": "#/$defs/prop"}), "to": maybe({"$ref": "#/$defs/place"})})
    return {**obj({"goal": TEXT, "start": obj({n: one_of([*spots, OUTSIDE]) for n in people}), "props": {"type": "array", "items": obj({"prop": {"$ref": "#/$defs/prop"}, "where": one_of([*people, *tables])})},
                   "rows": obj({str(i): {"type": "array", "items": {"$ref": "#/$defs/step"}} for i in range(len(rows))})}),
            "$defs": {"step": step, "prop": one_of(kinds), "place": one_of([*people, *spots, *tables, *blocking.sights(points)])}}


def seconds_asked(request: str) -> int:
    m = re.search(r"(\d+(?:[.,]\d+)?)\s*(detik|menit)", request.lower())
    return min(300, max(15, round(float(m[1].replace(",", ".")) * (60 if m[2] == "menit" else 1)))) if m else 60


def words_of(text: str) -> list[str]:
    """Words of a sentence that the engine can find again, each once."""
    return list(dict.fromkeys(w for x in text.split() if (w := x.strip(".,!?;:\"'()…“”‘’-")) and find_word(text, w) is not None))


def gestures() -> dict[str, str]:
    P = library()
    own = {k: v.get("purpose", "") for k, v in P["actions"].items() if k not in NOT_A_GESTURE}
    G = {f.stem: json.loads(f.read_text("utf8")) for f in (ROOT / "library/gestures").glob("*.json")}
    return {**own, **{k: "memegang bagian badan sendiri" for k in FACES}, "look_away": "membuang muka", "look_at_camera": "menatap penonton", **{k: v.get("purpose", "") for k, v in G.items() if v.get("status") == "pustaka"}}


def act_schema(rows: list[dict], people: list[str], only: list[int] | None = None) -> dict:
    R = {}
    for i, r in enumerate(rows):
        if only is not None and i not in only:
            continue
        if "text" in r:
            word, others = one_of(words_of(r["text"]) or ["-"]), [n for n in people if n != r["who"]]
            R[str(i)] = obj({"feeling": {"$ref": "#/$defs/feeling"}, "stress": maybe(word), "gesture": maybe(obj({"do": {"$ref": "#/$defs/gesture"}, "word": word})),
                             "listener": maybe(obj({"who": one_of(others), "feeling": {"$ref": "#/$defs/feeling"}, "word": word})) if others else {"type": "null"},
                             "show": one_of(("speaker", "listener", "both", "hands")), "weight": {"$ref": "#/$defs/weight"}, "after": one_of(("cut", "breath", "hold"))})
        else:
            R[str(i)] = obj({"who": one_of(people), "feeling": {"$ref": "#/$defs/feeling"}, "gesture": maybe({"$ref": "#/$defs/gesture"}), "show": one_of(("face", "both", "hands")), "weight": {"$ref": "#/$defs/weight"}})
    P = library()
    return {**obj({**({"music": one_of(MUSIC), "start": obj({n: {"$ref": "#/$defs/feeling"} for n in people})} if only is None else {}), "rows": obj(R)}),
            "$defs": {"feeling": one_of(P["emotion"]), "gesture": one_of(gestures()), "weight": one_of(("normal", "strong", "peak"))}}


# ---------------------------------------------------------------- answers become a direction
def gesture_action(name: str, who: str, listener: str | None) -> dict | None:
    if name in FACES:
        return {"do": "hold", "part": FACES[name]}
    if name == "look_away":
        return {"do": "look", "to": "left"}
    if name == "look_at_camera":
        return {"do": "look", "to": "camera"}
    if name == "point":
        return {"do": "point", "to": listener} if listener else None
    needed = library()["actions"].get(name, {}).get("required") or []
    return None if needed else {"do": name}


def build_scene(k: int, S: dict, penalty: dict, cast: dict) -> tuple[dict, list[dict], list[str]]:
    """One scene from the two answers. Returns the scene of the direction, a description of every shot, and the repairs."""
    rows, st, ac, points = S["rows"], S["stage"], S["acting"], _set_points(S["set"])
    mine = {key[1:] if key[0] == k else None: v for key, v in penalty.items()}
    mine.pop(None, None)
    start = blocking.start_places(st["start"], points, mine)
    props = {p["prop"]: {"kind": p["prop"], **({"held_by": p["where"]} if p["where"] in start else {"at": p["where"]})} for p in st["props"]}
    wishes = {int(i): L for i, L in st["rows"].items()}
    M, repairs = blocking.play(rows, wishes, start, props, points, mine, {**_load(ROOT / "set" / S["set"] / "set.json"), "arms": {n: _load(ROOT / "characters" / f"{c}.json")["body"]["arm"] * 2 for n, c in cast.items()}})
    lines, shots, used, pose, previous = [], [], {}, {}, None
    last_held = {n: [b for b, v in props.items() if v.get("held_by") == n] for n in start}
    holds = 0

    def add(line, **shot):
        shot["key"] = (k, *shot["key"])
        lines.append(line)
        shots.append(shot)

    def gesture(name, who, listener, **when):
        """A gesture becomes tiresome the third time."""
        if not name or used.get((who, name), 0) >= 2:
            return []
        a = gesture_action(name, who, listener)
        if not a:
            return []
        used[(who, name)] = used.get((who, name), 0) + 1
        if name in STICKY:
            pose[who] = name
        return [{"who": who, **a, **when}]

    for m in M:
        i, r = m["row"], rows[m["row"]]
        a, here = ac["rows"].get(str(i)) or {}, m["present"]
        deeds = []
        for d, begin, _ in m["deeds"]:
            deeds.append({**d, **({"delay": begin} if begin else {})})
        giver = next((n for d, _, _ in m["deeds"] if d["do"] == "take" for n, B in last_held.items() if d.get("prop") in B and n != d["who"]), None)
        last_held = m["holding"] or last_held
        if m["silent"] and (m["made"] or "text" in r):  # a moment the engine needed: someone walks in or up to something
            who = m["deeds"][0][0]["who"]
            add({"pause": round(min(8, max(1.0, m["need"])), 2), "actions": deeds}, key=(i, "before"), present=here, speaker=who, listener=None, silent=True, deeds=m["deeds"], from_hand=giver, opening=not lines, show="both", weight="normal")
            continue
        if m["silent"]:
            who = a.get("who") if a.get("who") in here else (here or [None])[0]
            extra, face_at = [], round(max(0.25, m["need"] * 0.8), 2)
            if who and a.get("feeling"):
                extra.append({"who": who, "do": "emotion", "become": a["feeling"], "delay": face_at})
                extra += gesture(a.get("gesture"), who, previous if previous != who else next((n for n in here if n != who), None), delay=round(face_at + 0.1, 2)) if not any(d["who"] == who and d["do"] not in ("walk", "look") for d, _, _ in m["deeds"]) else []
            add({"pause": round(min(8, max(1.2, m["need"] + 0.5, face_at + (1.3 if len(extra) > 1 else 0.9))), 2), "actions": deeds + extra}, key=(i, "main"), present=here, speaker=who, listener=next((n for n in here if n != who), None), silent=True, deeds=m["deeds"], from_hand=giver,
                opening=not lines, show=a.get("show"), weight=a.get("weight"), feeling={who: a.get("feeling")})
            continue
        who, L = r["who"], a.get("listener")
        if L and L["who"] not in here:
            L = None
        other = L["who"] if L else previous if previous in here and previous != who else next((n for n in here if n != who), None)
        busy = {d["who"] for d, _, _ in m["deeds"] if d["do"] not in ("walk", "look")}
        actions = deeds + ([] if who in busy or not a.get("gesture") else gesture(a["gesture"]["do"], who, other, on_word=a["gesture"]["word"]))
        if pose.get(who) and not any(x.get("do") == pose[who] for x in actions):  # a held pose ends when that person moves on
            actions, _ = [{"who": who, "do": "relax"}, *actions], pose.pop(who)
        if ("turn", i) in mine and who not in busy:
            actions.insert(0, {"who": who, "do": "face", "to": "camera", "delay": 0})
        if L:
            actions.append({"who": L["who"], "do": "emotion", "become": L["feeling"], "after_word": L["word"]})
        after, final = a.get("after"), i == len(rows) - 1
        hold = other and ((after == "hold" and holds < HOLDS) or final) and m is not M[-1] or (other and final)
        line = {"character": who, "text": r["text"], "emotion": a.get("feeling", "neutral"), **({"stress": [a["stress"]]} if a.get("stress") else {}), **({"actions": actions} if actions else {})}
        line["gap"] = 0.15 if hold else {"cut": 0.08, "breath": 0.55}.get(after, 0.3)
        if m["need"] > 0.4 * len(r["text"].split()) + 1:  # the deed takes longer than the sentence
            line["gap"] = round(min(3, m["need"] - 0.35 * len(r["text"].split())), 2)
        add(line, key=(i, "main"), present=here, speaker=who, listener=other, silent=False, deeds=m["deeds"], from_hand=giver, opening=not lines, show="speaker" if hold and a.get("show") == "listener" else a.get("show"), weight=a.get("weight"), feeling={who: a.get("feeling"), **({L["who"]: L["feeling"]} if L else {})})
        previous = who
        if hold:
            holds += 1
            feeling = L["feeling"] if L else "flat"
            add({"pause": 1.9 if final else 1.3, "actions": [{"who": other, "do": "emotion", "become": feeling, "delay": 0.15}, *([{"who": other, "do": "look", "to": "camera", "delay": 0.8}] if final else [])]},
                key=(i, "after"), present=here, speaker=other, listener=who, silent=True, deeds=[], opening=False, show="face", weight="peak" if a.get("weight") == "peak" else "strong", feeling={other: feeling})
    peak = next((j for j in range(len(shots) - 1, 0, -1) if shots[j].get("weight") == "peak" and not shots[j]["silent"]), None)
    if peak and peak + 1 < len(lines):  # silence just before the line that matters most, once
        lines[peak]["music"], lines[peak + 1]["music"] = [{"do": "stop"}], [{"do": "in"}]
    scene = {"intent": st["goal"] or S["event"], "positions": {**S.get("absent", {}), **start}, "emotion": ac["start"], "props": props, "lines": lines, "set": S["set"], "mood": S["mood"], "music": ac["music"]}
    return scene, shots, repairs


def assemble(D: dict, penalty: dict) -> tuple[dict, list[dict]]:
    """The whole direction with its best camera for what is known so far."""
    scenes, shots, D["repairs"] = [], [], []
    for k, S in enumerate(D["scenes"]):
        scene, some, repairs = build_scene(k, S, penalty, D["cast"])
        for line, shot, name in zip(scene["lines"], some, blocking.choose_shots(some, penalty)):
            line["camera"] = shot["camera"] = name
            if shot.get("weight") == "peak" and name.startswith(("close", "medium")):
                line["camera_move"] = "push_in"
        scenes.append(scene)
        shots += [{**x, "at": (k, j)} for j, x in enumerate(some)]
        D["repairs"] += [f"adegan {k}, {x}" for x in repairs]
    first = D["scenes"][0]
    return {"title": D["title"], "set": first["set"], "mood": first["mood"], "music": scenes[0]["music"], "characters": [{"name": n, "card": c} if c.split("@")[0] != n else c for n, c in D["cast"].items()], **D.get("keep", {}), "scenes": scenes}, shots


# ---------------------------------------------------------------- measuring
def measure(id_: str, A: dict, shots: list[dict], voices: dict) -> tuple[list[dict], dict]:
    """What the engine says about this direction, without mixing sound or drawing."""
    d = ROOT / "out/director" / id_
    R = compile_plan({**A, "id": id_}, voices)
    video.write(d / "plan.json", R)
    video.node(d, "--report", "--every", "0.1")
    L = json.loads((d / "report.json").read_text("utf8"))
    H = quality.check_layout(R, L) + quality.check_reach(R, L) + quality.check_rhythm(R)
    for shot, b in zip(shots, R["lines"]):  # a prop that changes hands or is shown has to be in the picture
        for x, begin, seconds in shot.get("deeds") or []:
            if not x.get("prop") or x["do"] == "put":
                continue
            t0, name = b["start"] + (begin if shot["silent"] else 0.3), x["who"]
            F = [f["characters"][name]["hand"] for f in L["screen"] if t0 <= f["t"] <= t0 + seconds and f["t"] <= b["end"] + 0.3 and name in f["characters"]]
            if F and sum(any(0.02 < hx < 0.98 and 0.02 < hy < 0.93 for hx, hy in hands) for hands in F) < 0.5 * len(F):
                H.append({"kind": "benda_tak_terlihat", "t": t0, "line": b["at"], "content": f"tangan {name} dengan {x['prop']} di luar gambar", "suggestion": "bidikan lebih lebar"})
    return sorted(H, key=lambda x: x["t"]), R


def blame(H: list[dict], shots: list[dict], penalty: dict, tried: dict) -> bool:
    """Turn findings into penalties for the choice that caused them. False when nothing can be chosen differently."""
    by_line, changed = {x["at"]: x for x in shots}, False
    for h in H:
        k, j = blocking.line_number(h.get("line"))
        shot = by_line.get((k, j))
        if not shot:
            continue
        people = [n for n in shot["present"] if re.search(rf"\b{re.escape(n)}\b", h["content"])]
        close = h["kind"] in ("terlalu_rapat", "kepala_bertabrakan")
        if close or (h["kind"] == "wajah_tertutup" and len(people) > 1 and tried.get((k, j), 0) >= 2):
            walked = next(((d["who"], d["to"], x["key"][1]) for x in reversed([x for x in shots if x["at"][0] == k and x["at"][1] <= j]) for d, _, _ in reversed(x["deeds"] or []) if d["do"] == "walk" and d["who"] in people), None)
            key = (k, "walk", walked[2], walked[0], walked[1]) if walked else (k, "start", frozenset((n, p) for n, p in shot["places"].items() if n in people and p != OUTSIDE))
            penalty[key] = penalty.get(key, 0) + 4
            changed = True
            continue
        if h["kind"] in ("benda_terlalu_jauh", "beri_terlalu_jauh"):  # the legs needed longer than we thought
            for row in (shot["key"][1], shot["key"][1] + 1):
                penalty[(k, "slow", row)] = min(3, penalty.get((k, "slow", row), 0) + 0.8)
            changed = True
            continue
        if h["kind"] in ("wajah_membelakangi", "pembicara_membelakangi") and tried.get((k, j), 0) >= 2:  # no angle helps: the body turns
            penalty[(k, "turn", shot["key"][1])] = 1
        key = (shot["key"], shot["camera"])
        penalty[key] = penalty.get(key, 0) + (1.6 if h["kind"] in blocking.SERIOUS else 0.9)
        tried[(k, j)] = tried.get((k, j), 0) + 1
        changed = True
    return changed


def search(id_: str, D: dict, penalty: dict, rounds: int, log) -> dict:
    """Choose, measure, learn, choose again. The best direction wins, not the last."""
    best, tried, seen = None, {}, set()
    for n in range(rounds):
        A, shots = assemble(D, penalty)
        for x in shots:
            x["places"] = A["scenes"][x["at"][0]]["positions"]
        mark = hashlib.sha256(json.dumps(A, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
        if mark in seen and best:
            if not blame(best["findings"], best["shots"], penalty, tried):
                break
            continue
        seen.add(mark)
        H, R = measure(id_, A, shots, voices_for(id_, A))
        w = blocking.weigh(H)
        log(kind="measure", activity="Mencoba posisi dan kamera", round=n + 1, weight=w, findings=[f"{h['line']} {h['kind']}" for h in H][:12])
        if best is None or w < best["weight"]:
            best = {"direction": A, "shots": shots, "findings": H, "weight": w, "repairs": D["repairs"], "plan": R}
        if not H or not blame(H, shots, penalty, tried):
            break
    return best


_VOICES: dict = {}


def voices_for(id_: str, A: dict) -> dict:
    """Recordings per line. Camera and position do not change them, so the same sentence is only asked for once."""
    from .voice import create
    name, limit, L = video.voice_lines(A)
    marks = [(name, json.dumps(b, sort_keys=True, ensure_ascii=False)) for _, b in L]
    missing = [(m, b) for m, (_, b) in dict(zip(marks, L)).items() if m not in _VOICES]
    if missing:
        _VOICES.update(zip([m for m, _ in missing], create(name, [b for _, b in missing], limit)))
    return video.at_pace(A, {key: _VOICES[m] for m, (key, _) in zip(marks, L)})


# ---------------------------------------------------------------- the flow
class Director:
    def __init__(self, id_: str):
        self.id, self.dir, self.file = id_, video.folder(id_), video.folder(id_) / "director.json"
        self.C = json.loads((self.dir / "notes.json").read_text("utf8")) if (self.dir / "notes.json").is_file() else {}
        self.D = json.loads(self.file.read_text("utf8")) if self.file.is_file() else {}
        self.calls, self.limit = 0, self.C.get("rupiah_limit", 3000)

    def log(self, **k):
        with (self.dir / "agent.jsonl").open("a", encoding="utf8") as f:
            f.write(json.dumps({"at": round(time.time(), 1), **k}, ensure_ascii=False) + "\n")

    def save(self, **k):
        self.D.update(k)
        video.write(self.file, self.D)

    def ask(self, what: str, activity: str, messages: list, schema: dict, name: str = "", max: int = 30000) -> dict:
        from .agent import spending
        if spending(self.id) >= self.limit:
            raise Stop(f"batas biaya Rp{self.limit} tercapai")
        self.log(kind="think", activity=activity)
        answer, used = llm.ask(messages, schema, name, max=max)
        for u in used:
            self.calls += 1
            self.log(kind="cost", **{"for": what}, **u)
        return answer

    # ------------------------------------------------ what the story is
    def script(self) -> str:
        f = self.dir / "script.txt"
        return f.read_text("utf8") if f.is_file() else self.D.get("script", "")

    def write_story(self) -> bool:
        """Only when the owner gave an idea instead of a script. False: this is not a drama for the cards we have."""
        cards, sets = newest_cards(), {k: v for k, v in tools.search("set")["set"].items() if not k.startswith(("uji", "blank"))}
        known = tools.search("characters")["characters"]
        people = {n: known[c] for n, c in cards.items() if c in known}
        seconds = seconds_asked(self.C.get("request") or "")
        system = WRITE.format(props=", ".join(tools.search("props")["props"]), guides=tools.guide("writing") + "\n\n" + tools.guide("story"), cast="\n".join(f"- {n}: {json.dumps(v, ensure_ascii=False)}" for n, v in people.items()), places="\n".join(f"- {k}: {v['name']}; {v['purpose']}" for k, v in sets.items()))
        told = world.briefing(self.C.get("world")) or ""
        m = [{"role": "system", "content": system}, {"role": "user", "content": f"Kebutuhan pemilik: {self.C.get('request')}\n{told}\nPanjang sekitar {seconds} detik: {round(seconds * 1.9)} sampai {round(seconds * 2.4)} kata dialog, ditambah 3 sampai 6 baris \"note\"."}]
        schema, size = story_schema(people, sets), lambda S: sum(r["who"] != "note" for x in S["scenes"] for r in x["rows"])
        S = self.ask("story", "Menulis cerita", m, schema)
        if S["kind"] == "other" or size(S) < 2:
            return False
        heard = self.ask("listen", "Membaca ulang sebagai penonton", [{"role": "system", "content": LISTEN}, {"role": "user", "content": script_text(S)}], obj({"story": TEXT, "confusing": {"type": "array", "items": TEXT}}))
        if heard["confusing"]:
            m += [{"role": "assistant", "content": json.dumps(S, ensure_ascii=False)}, {"role": "user", "content": f"Penonton yang tidak tahu rencanamu menangkap: {heard['story']}\nYang membingungkan:\n- " + "\n- ".join(heard["confusing"][:5]) + "\nPerbaiki sebabnya, pertahankan kalimat yang sudah jelas, lalu kirim ulang lengkap."}]
            better = self.ask("story", "Memperbaiki cerita", m, schema)
            S = better if better["kind"] == "drama" and size(better) >= 4 else S
        self.save(title=S["title"], script=script_text(S) + "\n", written_by="director")
        return True

    def casting(self, scenes: list[dict]) -> None:
        """Places and cards come from the script's own words; the model is only asked about what those do not settle."""
        cards, sets = newest_cards(), [k for k in library()["set"] if not k.startswith(("uji", "blank"))]
        known = {n.replace("-", "_"): c for n, c in cards.items()}
        people = list(dict.fromkeys(r["who"] for s in scenes for r in s["rows"] if "text" in r))
        strangers = [n for n in people if n not in known]
        for s in scenes:
            base = s["set"].partition("@")[0].lower().replace(" ", "_")
            same = sorted((k for k in sets if k.partition("@")[0] == base), key=lambda k: int(k.partition("@")[2] or 1))
            s["set"] = s["set"] if s["set"] in sets else same[-1] if same else ""
            s["mood"] = s["mood"] if s["mood"] in ("morning", "evening", "night", "tense") else ""
        open_ = [i for i, s in enumerate(scenes) if not s["set"] or not s["mood"]]
        picked = {}
        if open_ or strangers:
            free = [c for n, c in cards.items() if n not in people] or list(cards.values())
            schema = obj({"scenes": obj({str(i): obj({"set": one_of(sets), "mood": one_of(("morning", "evening", "night", "tense"))}) for i in open_}), "cards": obj({n: one_of(free) for n in strangers})})
            told = json.dumps({"tempat": {k: v["purpose"] for k, v in tools.search("set")["set"].items()}, "kartu": tools.search("characters")["characters"]}, ensure_ascii=False)
            picked = self.ask("cast", "Memilih tokoh dan tempat", [{"role": "system", "content": f"{CAST}\n{told}"}, {"role": "user", "content": f"{self.C.get('request', '')}\n\n{self.script()}"}], schema)
            for i in open_:
                s, p = scenes[i], picked["scenes"][str(i)]
                s["set"], s["mood"] = s["set"] or p["set"], s["mood"] or p["mood"]
        cast = {n: known.get(n) or picked["cards"][n] for n in people}
        everyone = list(cast)
        for s in scenes:
            told = " ".join(r.get("note", "") + " " + (r.get("who") or "") for r in s["rows"]).lower().replace("_", " ")
            s["people"] = [n for n in everyone if n.replace("_", " ") in told]
            s["absent"] = {n: OUTSIDE for n in everyone if n not in s["people"]}
        self.save(cast=cast, scenes=scenes)

    # ------------------------------------------------ what happens, and how it feels
    def stage(self, S: dict) -> None:
        points, about = _set_points(S["set"]), tools.search("set")["set"].get(S["set"]) or {}
        names, spots = S["people"], blocking.spots(points)
        near = ", ".join(f"{a}-{b} {blocking.away(spots[a], spots[b]):.1f}" for i, a in enumerate(spots) for b in list(spots)[i + 1:])
        kind = {"stand": "berdiri", "sit": "duduk", "surface": "titik taruh", "look": "bagian ruangan"}
        system = STAGE.format(name=about.get("name", S["set"]), purpose=about.get("purpose", ""), points=", ".join(f"{n} ({kind[v['kind']]})" for n, v in points.items() if v["kind"] in kind), distances=near, deeds="; ".join(f"{k}: {v}" for k, v in blocking.DEEDS.items()))
        kinds = [k for k in library()["props"]]
        S["stage"] = self.ask("stage", "Menata perbuatan", [{"role": "system", "content": system}, {"role": "user", "content": f"Permintaan pemilik: {self.C.get('request') or '-'}\nKejadian: {S['event']}\nTokoh: {', '.join(names)}\n\n{numbered(S['rows'])}"}], stage_schema(S["rows"], names, points, kinds))
        if all(p == OUTSIDE for p in S["stage"]["start"].values()):
            S["stage"]["start"][names[0]] = next(iter(spots))
        self.save()

    def act(self, S: dict, only: dict | None = None) -> None:
        """Feelings, gestures, and what to look at. only: {row: complaint} asks again about those rows alone."""
        P, told = library(), {int(i): "; ".join(f"{d['who']} {d['do']} {d.get('prop') or ''} {d.get('to') or ''}".replace("  ", " ").strip() for d in L) for i, L in S["stage"]["rows"].items()}
        system = ACT.format(holds=HOLDS, emotions=", ".join(f"{k} ({v.get('purpose', '')})" for k, v in P["emotion"].items()), gestures=", ".join(f"{k} ({v})" for k, v in gestures().items()))
        user = f"Permintaan pemilik: {self.C.get('request') or '-'}\nMaksud adegan: {S['stage']['goal']}\n\n{numbered(S['rows'], told)}"
        if only is None:
            S["acting"] = self.ask("act", "Mengarahkan akting", [{"role": "system", "content": system}, {"role": "user", "content": user}], act_schema(S["rows"], S["people"]))
        else:
            was = {i: S["acting"]["rows"][str(i)] for i in only}
            user += "\n\nPenonton yang melihat gambarnya mengeluh. Isi ulang baris ini saja:\n" + "\n".join(f"- [{i}] {c}. Tadi: {json.dumps(was[i], ensure_ascii=False)}" for i, c in only.items())
            S["acting"]["rows"] |= self.ask("act", "Memperbaiki akting", [{"role": "system", "content": system}, {"role": "user", "content": user}], act_schema(S["rows"], S["people"], list(only)))["rows"]
        self.save()

    # ------------------------------------------------ what it looks like
    def keep(self, best: dict) -> None:
        video.save_direction(self.id, best["direction"])
        self.save(repairs=best["repairs"], weight=best["weight"], left=[{k: h.get(k) for k in ("line", "kind", "content")} for h in best["findings"]], direction_mark=self.mark())

    def mark(self) -> str:
        return hashlib.sha256((self.dir / "direction.json").read_bytes()).hexdigest()[:20]

    def untouched(self) -> bool:
        """Whether the direction on disk is still the one written here."""
        return not (self.dir / "direction.json").is_file() or self.D.get("direction_mark") == self.mark()

    def expected(self, shot: dict, feelings: bool) -> str:
        """What a panel should show. A feeling is only asked about once it has arrived: never in the middle of a handover, and never of the listener."""
        said = []
        for d, _, _ in shot["deeds"]:
            verb = d["do"] if isinstance(d["do"], str) else {"show_prop": "memperlihatkan", "use_prop": "memakai", "hide_prop": "menyembunyikan"}[d["do"]["name"]]
            said.append(f"{d['who']} {({'take': 'mengambil', 'give': 'menyerahkan', 'put': 'menaruh', 'walk': 'berjalan', 'eat': 'memakan'}.get(verb, verb))} {d.get('prop') or ''}".strip())
        names = re.findall("|".join(map(re.escape, sorted(shot["present"], key=len, reverse=True))) or "$^", shot["camera"])
        said += [f"wajah {n} terlihat" + (f", perasaannya {shot['feeling'][n]}" if feelings and n == shot["speaker"] and (shot.get("feeling") or {}).get(n) else "") for n in names]
        return "; ".join(said) or "suasana tempat dan orang-orangnya"

    def watch(self, best: dict, rows: set | None, name: str) -> dict:
        """Show the moments that matter and ask closed questions. Returns {shot index: problem}."""
        R, shots = video.load(self.id, "plan.json"), best["shots"]
        order = sorted((i for i, x in enumerate(shots) if rows is None or x["key"] in rows), key=lambda i: -(3 * bool([1 for d, _, _ in shots[i]["deeds"] if d.get("prop")]) + {"peak": 2, "strong": 1}.get(shots[i].get("weight"), 0) + (i in (0, len(shots) - 1))))
        picked = sorted(order[:12])
        if not picked:
            return {}
        times = []
        for i in picked:
            b, x = R["lines"][i], shots[i]
            prop = next(((begin, s) for d, begin, s in x["deeds"] if d.get("prop")), None)
            times.append(round(min(b["end"] - 0.05, b["start"] + prop[0] + 0.6 * prop[1]) if prop and x["silent"] else b["start"] + 0.75 * (b["end"] - b["start"]), 2))
        frames = video.preview(self.id, times, sheet=False)["frame"]
        content = [{"type": "text", "text": "Yang seharusnya terlihat:\n" + "\n".join(f"panel detik {t:.2f} (jawab di \"p{n}\"): {self.expected(shots[i], not (shots[i]['silent'] and any(d.get('prop') for d, _, _ in shots[i]['deeds'])))}" for n, (i, t) in enumerate(zip(picked, times)))}]
        content += [{"type": "image_url", "image_url": {"url": eyes._picture(frames[i:i + eyes.PER_SHEET], times[i:i + eyes.PER_SHEET])}} for i in range(0, len(frames), eyes.PER_SHEET)]
        answer = self.ask("look", "Melihat hasil gambarnya", [{"role": "system", "content": WATCH}, {"role": "user", "content": content}], obj({f"p{n}": obj({"seen": TEXT, "problem": one_of(PROBLEMS), "sure": {"type": "string", "enum": ["true", "false"]}}) for n in range(len(picked))}), name, 8000)
        found = {i: answer[f"p{n}"]["problem"] for n, i in enumerate(picked) if answer[f"p{n}"]["problem"] != "none" and answer[f"p{n}"]["sure"] == "true"}
        self.log(kind="seen", activity="Melihat hasil gambarnya", panels=[{"line": shots[i]["at"], "t": t, **answer[f"p{n}"]} for n, (i, t) in enumerate(zip(picked, times))])
        return found

    def look_and_fix(self, best: dict, penalty: dict) -> dict:
        """At most two looks. What was seen only changes that moment, and only when the measurements do not get worse."""
        name, rows = eyes.vision_model(), None
        from .voice import provider
        paid = provider(video.voice_lines(best["direction"])[0]).paid
        for _ in range(LOOKS):
            try:
                found = self.watch(best, rows, name)
            except (RuntimeError, ValueError) as e:
                self.log(kind="error", tool="look", content=f"penglihatan dilewati: {e}"[:500])
                return best
            if not found:
                return best
            old, complaints = json.loads(json.dumps(self.D["scenes"])), {}
            for i, problem in found.items():
                x = best["shots"][i]
                if problem != "wrong_feeling":
                    penalty[(x["key"], x["camera"])] = penalty.get((x["key"], x["camera"]), 0) + 2
                elif x["key"][2] == "main" and not paid:  # another feeling is another recording
                    complaints.setdefault(x["key"][0], {})[x["key"][1]] = f"wajahnya tidak terbaca sebagai {(x.get('feeling') or {}).get(x['speaker'])}"
            for k, C in complaints.items():
                self.act(self.D["scenes"][k], C)
            rows = {best["shots"][i]["key"] for i in found}
            new = search(self.id, self.D, penalty, 3, self.log)
            if new["weight"] > best["weight"]:
                self.log(kind="measure", activity="Perubahan dibatalkan", weight=new["weight"], before=best["weight"])
                self.save(scenes=old)
                return best
            best = new
            self.keep(best)
            video.prepare(self.id)
        return best

    def run(self) -> dict:
        """From wherever the files say we are to the next stop of the owner."""
        d, T = self.dir, review.read(self.id)
        if not self.D.get("scenes"):
            self.casting(read_script(self.script()))
        for S in self.D["scenes"]:
            if "stage" not in S:
                self.stage(S)
            if "acting" not in S:
                self.act(S)
        if not self.D.get("title"):
            self.save(title=self.D["scenes"][0]["event"][:60] or self.id)
        if not (d / "direction.json").is_file():
            A, _ = assemble(self.D, {})
            video.save_direction(self.id, A)
            self.save(direction_mark=self.mark())
        if "story" in review.order(T) and not review.was_approved(T, "story"):
            return self.hand_over("story")
        if not self.D.get("measured") and self.untouched():
            penalty = {}
            self.log(kind="tool", tool="voice", activity="Merekam suara")
            best = search(self.id, self.D, penalty, ROUNDS, self.log)
            self.keep(best)
            video.prepare(self.id)
            if T.get("eyes") == "model":
                self.look_and_fix(best, penalty)
            self.save(measured=True)
        return finish(self.id, self.log)

    def hand_over(self, stage: str) -> dict:
        return submit(self.id, stage, self.log)


def submit(id_: str, stage: str, log) -> dict:
    log(kind="tool", tool="submit", activity="Menyiapkan untuk ditinjau")
    return review.submit(id_, stage)


def finish(id_: str, log=lambda **k: None) -> dict:
    """Whatever is on disk becomes a video and reaches the owner. Findings that are left go along with it; they never hold it back."""
    d, T = video.folder(id_), review.read(id_)
    if review.waiting_stage(T):
        return {"submitted": review.waiting_stage(T)}
    if review.open_notes(T):
        raise Stop("catatan pemilik belum semuanya dijawab")
    needed, when = review.order(T), lambda n: (d / n).stat().st_mtime if (d / n).is_file() else 0
    if "story" in needed and not review.was_approved(T, "story"):
        return submit(id_, "story", log)
    if when("plan.json") < when("direction.json") or not when("audio.wav"):
        log(kind="tool", tool="voice", activity="Merekam suara")
        video.prepare(id_)
    if "board" in needed and not review.was_approved(T, "board"):
        return submit(id_, "board", log)
    final = "draft" not in needed or review.is_valid(id_, T)
    mode = "final" if final else "draft"
    if when(f"{mode}.mp4") < when("plan.json"):
        log(kind="tool", tool="render", activity="Merender video" if final else "Merender draf")
        h = tools.render(id_, mode, 7200)  # in its own process, so the app can show how far it is
        if h.get("status") != "selesai":
            raise RuntimeError(f"render gagal: {h.get('error') or h.get('status')}")
    found = quality.check(id_)
    log(kind="measure", activity="Memeriksa video", findings=[f"{h['line']} {h['kind']}" for h in found["findings"]])
    return {"rendered": mode, "findings": found["count"]} if final else submit(id_, "draft", log)


def takes(id_: str) -> bool:
    """A new drama starts here. Owner's notes, other forms, and directions written by someone else belong to the free agent."""
    d, T = video.folder(id_), review.read(id_)
    if review.open_notes(T) or review.waiting_stage(T):
        return False
    if (d / "director.json").is_file():
        return bool(json.loads((d / "director.json").read_text("utf8")).get("scenes")) or not (d / "direction.json").is_file()
    return not (d / "direction.json").is_file()


def direct(id_: str) -> dict | None:
    """Run the director. None: this video needs the free agent."""
    from .agent import spending
    W, before, error = Director(id_), spending(id_), ""
    if W.D.get("other"):
        return None
    W.log(kind="start", activity="Sutradara mulai bekerja", model=llm.model())
    try:
        if not W.script().strip():
            if not (W.C.get("request") or "").strip() or not W.write_story():
                W.save(other=True)
                return None
        h = W.run()
        result = "submitted" if h.get("submitted") else "selesai"
    except (Stop, RuntimeError, ValueError, OSError, KeyError, subprocess.SubprocessError) as e:
        result = error = f"{type(e).__name__}: {e}" if isinstance(e, KeyError) else str(e)
        h = {}
        W.log(kind="error", tool="director", content=error[:600])
    h = {"id": id_, "steps": W.calls, "rupiah": round(spending(id_) - before, 2), "result": result, **{k: v for k, v in h.items() if k in ("submitted", "rendered", "findings")}, **({"left": W.D["left"]} if W.D.get("left") else {})}
    W.log(kind="end", activity="Diserahkan kepadamu" if result == "submitted" else "Videonya selesai" if result == "selesai" else "Agen berhenti", **{k: v for k, v in h.items() if k not in ("id", "left")})
    return h
