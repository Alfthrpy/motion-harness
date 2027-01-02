"""Series studio (SPEC-019): one theme or story world that holds many videos.

The bible and the episode order live in series/<id>.json (tracked). Proposals, running jobs, and the queue live in out/series/<id>.json.
Model work and the queue itself are in series_work.py.
"""
import json
import os
import re
import time
from contextlib import contextmanager
from pathlib import Path

from . import look, review, video, world
from .environment import ROOT
from .suggest import choices

SERIES = ROOT / "series"
WORK = ROOT / "out/series"
ID = r"[a-z0-9][a-z0-9-]{0,60}"
CARD = r"[a-z][a-z0-9_]{0,60}@\d{1,4}"
RESERVED = ("library", "picture")  # words that are routes of their own
DEFAULTS = {"style": "utama@1", "music": "", "duration": 30, "voice": "dalang", "mode": "brief"}
SUMMARY = ("happened", "changed", "jokes")
MAX_EPISODES = 200


# ------------------------------------------------------------- files
@contextmanager
def _locked(f: Path):
    """One writer at a time, also across processes."""
    f.parent.mkdir(parents=True, exist_ok=True)
    for _ in range(300):
        try:
            os.close(os.open(f, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - f.stat().st_mtime > 20:  # left over from a dead process
                    f.unlink(missing_ok=True)
            except OSError:
                pass
            time.sleep(0.03)
    else:
        raise RuntimeError("seri sedang dipakai proses lain. Coba lagi")
    try:
        yield
    finally:
        f.unlink(missing_ok=True)


def file(id_: str) -> Path:
    if not re.fullmatch(ID, str(id_ or "")):
        raise ValueError(f'id seri "{str(id_)[:60]}" tidak sah. Pakai huruf kecil, angka, atau -')
    return SERIES / f"{id_}.json"


def exists(id_: str) -> bool:
    return file(id_).is_file()


def read(id_: str) -> dict:
    f = file(id_)
    if not f.is_file():
        raise LookupError(f'seri "{id_}" tidak ada')
    S = json.loads(f.read_text("utf8"))
    base = {"id": id_, "title": id_, "theme": "", "tone": "", "cast": [], "places": [], "rules": [], "running_jokes": [], "arcs": [], "episodes": [], "rev": 0}
    return {**base, **S, "defaults": {**DEFAULTS, **(S.get("defaults") or {})}}


@contextmanager
def edit(id_: str):
    """Read, change, save without colliding with another process."""
    with _locked(WORK / f"{file(id_).stem}.lock"):
        S = read(id_)
        yield S
        video.write(file(id_), S)


def read_work(id_: str) -> dict:
    f = WORK / f"{file(id_).stem}.json"
    try:
        return json.loads(f.read_text("utf8")) if f.is_file() else {}
    except ValueError:
        return {}


@contextmanager
def work(id_: str):
    """The same for proposals, jobs, and the queue."""
    f = WORK / f"{file(id_).stem}.json"
    with _locked(f.with_suffix(".work-lock")):
        W = read_work(id_)
        yield W
        video.write(f, W)


def ids() -> list[str]:
    return sorted(f.stem for f in SERIES.glob("*.json") if re.fullmatch(ID, f.stem)) if SERIES.is_dir() else []


def _slug(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:48].strip("-") or "seri"
    base = "seri-" + base if base in RESERVED else base
    id_, n = base, 2
    while file(id_).exists():
        id_, n = f"{base}-{n}", n + 1
    return id_


# ------------------------------------------------------------- checking what is written
def _text(value, limit: int, what: str) -> str:
    if value is not None and not isinstance(value, (str, int, float)):
        raise ValueError(f"{what}: harus berupa teks")
    t = re.sub(r"[\x00-\x08\x0b-\x1f\x7f]", "", str(value if value is not None else "")).strip()
    if len(t) > limit:
        raise ValueError(f"{what}: terlalu panjang ({len(t)} huruf). Batasnya {limit} huruf")
    return t


def cards() -> dict[str, dict]:
    """Every character card that may be cast: id -> name, role, traits."""
    D = {}
    for f in sorted((ROOT / "characters").glob("*@*.json")):
        if re.fullmatch(CARD, f.stem):
            k = json.loads(f.read_text("utf8"))
            D[f.stem] = {"name": k.get("name") or f.stem, "role": k.get("role", ""), "traits": k.get("traits", ""), "speaking_style": k.get("speaking_style", "")}
    return D


def sets() -> dict[str, dict]:
    D = {}
    for f in sorted((ROOT / "set").glob("*@*/set.json")):
        if re.fullmatch(CARD, f.parent.name) and f.parent.name != "uji@1":  # the test room
            s = json.loads(f.read_text("utf8"))
            D[f.parent.name] = {"name": s.get("name") or f.parent.name, "purpose": s.get("purpose", "")}
    return D


def check_bible(j: dict) -> dict:
    """Only the fields that were sent, cleaned. All mistakes are raised together."""
    clean, errors, C, P = {}, [], cards(), sets()

    def take(key, f):
        if key in j:
            try:
                clean[key] = f(j[key])
            except ValueError as e:
                errors.append(str(e))

    def rows(value, what, limit):
        if not isinstance(value, list) or len(value) > limit:
            raise ValueError(f"{what}: harus daftar berisi paling banyak {limit}")
        return value

    def cast(value):
        result = []
        for i, x in enumerate(rows(value, "cast", 10)):
            k = str(x.get("card", "")) if isinstance(x, dict) else str(x)
            if k not in C:
                errors.append(f'cast[{i}].card: tokoh "{k[:60]}" tidak ada. {choices(k, C)}')
            elif k in {r["card"] for r in result}:
                errors.append(f"cast[{i}].card: {k} ditulis dua kali")
            else:
                x = x if isinstance(x, dict) else {}
                result.append({"card": k, **{n: _text(x.get(n), 240, f"cast[{i}].{n}") for n in ("role", "want", "secret")}})
        return result

    def places(value):
        result = []
        for i, x in enumerate(rows(value, "places", 8)):
            k = str(x.get("set", "")) if isinstance(x, dict) else str(x)
            if k not in P:
                errors.append(f'places[{i}].set: tempat "{k[:60]}" tidak ada. {choices(k, P)}')
            elif k not in {r["set"] for r in result}:
                result.append({"set": k, "note": _text(x.get("note") if isinstance(x, dict) else "", 240, f"places[{i}].note")})
        return result

    def defaults(value):
        from .music import music_names
        from .voice import PROVIDERS
        if not isinstance(value, dict):
            raise ValueError("defaults: harus berupa objek")
        d = {**DEFAULTS, **{k: v for k, v in value.items() if k in DEFAULTS}}
        for k, options in (("style", [f.stem for f in (ROOT / "styles").glob("*@*.json")]), ("music", ["", *music_names()]), ("voice", list(PROVIDERS)), ("mode", list(review.MODE))):
            if d[k] not in options:
                raise ValueError(f'defaults.{k}: "{str(d[k])[:60]}" tidak ada. {choices(str(d[k]), [o for o in options if o])}')
        try:
            d["duration"] = max(10, min(120, int(d["duration"])))
        except (TypeError, ValueError):
            raise ValueError("defaults.duration: isi 10 sampai 120 detik") from None
        return d
    for key, limit in (("title", 80), ("theme", 900), ("tone", 240)):
        take(key, lambda v, k=key, n=limit: _text(v, n, k))
    if clean.get("title") == "":
        errors.append("title: judul seri tidak boleh kosong")
    take("cast", cast)
    take("places", places)
    for key in ("rules", "running_jokes"):
        take(key, lambda v, k=key: [t for i, x in enumerate(rows(v, k, 16)) if (t := _text(x, 240, f"{k}[{i}]"))])
    take("defaults", defaults)
    if errors:
        raise ValueError("\n".join(errors[:10]))
    return clean


# ------------------------------------------------------------- owner commands: the series itself
def create(j: dict) -> dict:
    theme, title = _text(j.get("theme"), 900, "theme"), _text(j.get("title"), 80, "title")
    if not theme and not title:
        raise ValueError("tulis dulu serinya tentang apa, satu kalimat cukup")
    title = title or " ".join(theme.split()[:5]).strip(".,!?")[:80]
    with _locked(WORK / "new.lock"):
        id_ = _slug(title)
        video.write(file(id_), {"id": id_, "title": title, "theme": theme, "tone": "", "cast": [], "places": [], "rules": [], "running_jokes": [], "defaults": {**DEFAULTS, "style": look.default()}, "world": world.active(), "arcs": [], "episodes": [], "created": round(time.time()), "rev": 1})
        (WORK / f"{id_}.json").unlink(missing_ok=True)  # leftovers of a deleted series with the same name
    return {"id": id_}


def save_bible(id_: str, j: dict, rev: int | None = None) -> dict:
    clean = check_bible(j)
    with edit(id_) as S:
        if rev is not None and rev != S["rev"]:
            raise ValueError("isi seri berubah di tempat lain sejak kamu membukanya. Salin dulu tulisanmu, lalu muat ulang halaman ini")
        S.update(clean)
        S["rev"] += 1
        return {"rev": S["rev"]}


def delete(id_: str) -> dict:
    """Take the series away; its videos stay. The file moves to out/ so a mistake can be undone by hand."""
    S = read(id_)
    from . import series_work
    if (read_work(id_).get("queue") or {}).get("status") in series_work.ACTIVE:
        raise ValueError("hentikan antreannya dulu")
    for kind in ("bible", "episodes"):
        series_work.cancel(id_, kind)
    with _locked(WORK / f"{id_}.lock"):
        d = WORK / "deleted"
        d.mkdir(parents=True, exist_ok=True)
        os.replace(file(id_), d / f"{id_}-{int(time.time())}.json")
    return {"deleted": S["title"]}


# ------------------------------------------------------------- episodes
def _flat(S: dict) -> list[dict]:
    """Arc headings and episodes as one list; moving an episode past a heading puts it in the next arc."""
    known = {a["id"] for a in S["arcs"]}
    of = lambda e: e.get("arc") if e.get("arc") in known else ""  # noqa: E731
    return [x for a in [{"id": "", "title": ""}, *S["arcs"]] for x in ([{"arc_heading": a}] if a["id"] else []) + [e for e in S["episodes"] if of(e) == a["id"]]]


def _unflat(S: dict, L: list[dict]) -> None:
    arc, S["arcs"], S["episodes"] = "", [], []
    for x in L:
        if "arc_heading" in x:
            arc = x["arc_heading"]["id"]
            S["arcs"].append(x["arc_heading"])
        else:
            S["episodes"].append({**x, "arc": arc})


def _find(S: dict, eid) -> dict:
    e = next((e for e in S["episodes"] if e["id"] == eid), None)
    if not e:
        raise LookupError("episode itu sudah tidak ada di seri ini")
    return e


def _new_id(prefix: str, L: list[dict]) -> str:
    return f"{prefix}{max((int(x['id'][1:]) for x in L if x['id'][1:].isdigit()), default=0) + 1}"


def _append(S: dict, **content) -> dict:
    if len(S["episodes"]) >= MAX_EPISODES:
        raise ValueError(f"satu seri paling banyak {MAX_EPISODES} episode")
    # never reuse the number of a removed episode: the queue and open pages may still point at it
    S["last_episode"] = max(S.get("last_episode", 0), *(int(x["id"][1:]) for x in S["episodes"]), 0) + 1
    e = {"id": f"e{S['last_episode']}", "title": "", "idea": "", "video": "", "arc": S["arcs"][-1]["id"] if S["arcs"] else "", **content}
    S["episodes"].append(e)
    _unflat(S, _flat(S))
    return e


def _short(idea: str) -> str:
    return " ".join(idea.split()[:6]).strip(".,!?;:")[:80]


def taken() -> dict[str, str]:
    """Which series every linked video belongs to."""
    return {e["video"]: i for i in ids() for e in read(i)["episodes"] if e.get("video")}


def of_video(id_: str) -> dict | None:
    """The series of a video, for the link on its page."""
    for i in ids():
        S = read(i)
        for n, e in enumerate(S["episodes"], 1):
            if e.get("video") == id_:
                return {"id": i, "title": S["title"], "no": n}
    return None


def edit_episode(id_: str, j: dict) -> dict:
    """One change to the episode list."""
    action, eid = j.get("action"), j.get("episode")
    if action == "make":
        return make_episode(id_, eid)
    if action == "add_video":
        v = str(j.get("video") or "")
        if not video.folder(v).is_dir():
            raise LookupError("video itu tidak ada")
        if v in taken():
            raise ValueError("video itu sudah masuk sebuah seri")
    with edit(id_) as S:
        if action == "add":
            idea = _text(j.get("idea"), 2000, "ide")
            title = _text(j.get("title"), 80, "judul")
            if not idea and not title:
                raise ValueError("tulis idenya dulu, satu kalimat cukup")
            return {"episode": _append(S, title=title or _short(idea), idea=idea)["id"]}
        if action == "add_video":
            from .app import summary
            return {"episode": _append(S, title=summary(v)["title"][:80], video=v)["id"]}
        if action == "edit":
            e = _find(S, eid)
            if "title" in j:
                e["title"] = _text(j["title"], 80, "judul") or _short(e["idea"]) or e["title"]
            if "idea" in j:
                e["idea"] = _text(j["idea"], 2000, "ide")
            if isinstance(j.get("summary"), dict):
                new = {k: _text(j["summary"].get(k), 700, "ringkasan") for k in SUMMARY}
                old = e.get("summary") or {}
                if not any(new.values()):
                    e.pop("summary", None)  # empty means: write it automatically again
                elif any(new[k] != old.get(k, "") for k in SUMMARY):
                    e["summary"] = {**new, "by": "owner"}
        elif action == "move":
            L = _flat(S)
            i = L.index(next(x for x in L if x.get("id") == _find(S, eid)["id"]))
            k = i + (-1 if j.get("to") == "up" else 1)
            if 0 <= k < len(L):
                L[i], L[k] = L[k], L[i]
            _unflat(S, L)
        elif action == "remove":
            S["episodes"].remove(_find(S, eid))
        elif action == "arc":  # a new arc starts at this episode
            title = _text(j.get("title"), 80, "nama babak")
            if not title:
                raise ValueError("beri nama babaknya")
            L = _flat(S)
            i = L.index(next(x for x in L if x.get("id") == _find(S, eid)["id"]))
            if i and "arc_heading" in L[i - 1]:
                L[i - 1]["arc_heading"]["title"] = title
            else:
                L.insert(i, {"arc_heading": {"id": _new_id("b", S["arcs"]), "title": title}})
            _unflat(S, L)
        elif action in ("arc_rename", "arc_remove"):
            a = next((a for a in S["arcs"] if a["id"] == j.get("arc")), None)
            if not a:
                raise LookupError("babak itu sudah tidak ada")
            if action == "arc_rename":
                a["title"] = _text(j.get("title"), 80, "nama babak") or a["title"]
            else:
                _unflat(S, [x for x in _flat(S) if x.get("arc_heading") is not a])
        else:
            raise ValueError("perintah episode tidak dikenal")
    return {"ok": True}


def make_episode(id_: str, eid: str, limit: int = 3000) -> dict:
    """Create the video of one episode with the series defaults, through the same path as the home page."""
    from . import app
    with edit(id_) as S:
        e = _find(S, eid)
        if e.get("video") and video.folder(e["video"]).is_dir():
            raise ValueError("episode ini sudah punya video")
        if not (e["idea"] or e["title"]):
            raise ValueError("tulis ide episodenya dulu")

        def link(v):  # before the agent starts, so its first start(id) already knows the series
            e["video"] = v
            video.write(file(id_), S)
        n = S["episodes"].index(e) + 1
        return app.create_video({**S["defaults"], "world": S.get("world", ""), "title": e["title"], "content": f'Episode {n} dari seri "{S["title"]}". {e["idea"] or e["title"]}'}, limit, link)


# ------------------------------------------------------------- continuity
def story_ready(id_: str) -> bool:
    """True once the owner has accepted the story, or when nobody was going to review it."""
    d = video.folder(id_)
    if not (d / "direction.json").is_file():
        return False
    T = review.read(id_)
    if T["mode"] == "free":
        return any((d / n).is_file() for n in ("draft.mp4", "final.mp4"))
    return not T["mode"] or review.was_approved(T, "story")


def derive_summary(id_: str) -> dict:
    """Without a model: what the scenes were meant to do."""
    A = video.load(id_)
    L = [str(s.get("intent") or "").strip().rstrip(".") for s in A["scenes"]]
    return {"happened": ". ".join(x for x in L if x)[:600] or str(A.get("title") or ""), "changed": "", "jokes": "", "by": "script"}


def summary_of(e: dict) -> dict | None:
    """The stored summary, or one derived on the spot when the story is ready."""
    if e.get("summary"):
        return e["summary"]
    try:
        return derive_summary(e["video"]) if e.get("video") and story_ready(e["video"]) else None
    except (ValueError, KeyError, TypeError, OSError):
        return None


def _cut(t: str, n: int) -> str:
    return t if len(t) <= n else t[: n - 1].rsplit(" ", 1)[0].rstrip(".,;") + "…"


def context(id_: str, budget: int = 3600) -> dict | None:
    """What the writing agent must know about the series of this video, never longer than the budget in characters."""
    w = of_video(id_)
    if not w:
        return None
    S, n = read(w["id"]), w["no"]
    C, P = cards(), sets()
    before, after = S["episodes"][: n - 1], S["episodes"][n:]
    told = [(i, e, summary_of(e)) for i, e in enumerate(before, 1)]
    head = {"title": S["title"], "episode": f"{n} dari {len(S['episodes'])}"}
    arc = next((a["title"] for a in S["arcs"] if a["id"] == S["episodes"][n - 1].get("arc")), "")
    how = "Pakai tokoh, tempat, dan aturan ini. Cerita harus tetap jelas bagi yang belum menonton episode lain. Hormati yang sudah berubah di previous_episodes, dan jangan mengulang masalah atau akhir ceritanya"
    for room, each, recent, later in ((900, 420, 99, 200), (400, 300, 12, 160), (300, 200, 8, 120), (240, 140, 5, 0), (240, 90, 3, 0), (160, 0, 0, 0), (100, 0, 0, 0), (60, 0, 0, 0)):  # old episodes shrink first, the bible last
        bible = {**({"arc": arc} if arc else {}), "theme": _cut(S["theme"], room), "tone": _cut(S["tone"], room),
                 "cast": [{"card": t["card"], "name": C.get(t["card"], {}).get("name", t["card"]), **{k: _cut(t[k], room) for k in ("role", "want", "secret") if t.get(k)}} for t in S["cast"]],
                 "places": [{"set": t["set"], "name": P.get(t["set"], {}).get("name", t["set"]), **({"note": _cut(t["note"], room)} if t.get("note") else {})} for t in S["places"]],
                 "rules": [_cut(x, room) for x in S["rules"]], "running_jokes": [_cut(x, room) for x in S["running_jokes"]]}
        previous = [{"no": i, "title": e["title"], **({k: _cut(s[k], each) for k in SUMMARY if s.get(k)} if s else {"idea": _cut(e["idea"], each)} if e["idea"] else {})} for i, e, s in told[-recent:]] if recent else []
        earlier = [e["title"] for _, e, _ in told[: len(told) - len(previous)]][-30:]
        result = {**head, **{k: v for k, v in bible.items() if v}, **({"previous_episodes": previous} if previous else {}), **({"earlier_titles": earlier} if earlier else {}),
                  **({"reserved_for_later_episodes": [_cut(f"{e['title']}: {e['idea']}", later) for e in after[:6] if not e.get("video")]} if after and later else {}), "how_to_use": how}
        if len(json.dumps(result, ensure_ascii=False)) <= budget:
            return result
    return {**head, "rules": [_cut(x, 80) for x in S["rules"][:4]]} if budget > 600 else head


def for_search(word: str) -> dict:
    """search("series") for an outside agent: the list, or one series in full."""
    if word not in ids():
        return {i: {"title": S["title"], "theme": _cut(S["theme"], 160), "episodes": len(S["episodes"])} for i in ids() if (S := read(i))}
    S = read(word)
    return {word: {**{k: S[k] for k in ("title", "theme", "tone", "cast", "places", "rules", "running_jokes")}, "episodes": [f"{i}. {e['title']}: {_cut(e['idea'] or (summary_of(e) or {}).get('happened', ''), 110)}" for i, e in enumerate(S["episodes"], 1)][-25:]}}


# ------------------------------------------------------------- state for the page
def _episodes(S: dict) -> list[dict]:
    from .app import summary
    L = []
    for n, e in enumerate(S["episodes"], 1):
        v = {"status": "rencana", "words": "Belum dibuat", "poster": False, "modified": 0}
        if e.get("video"):
            try:
                s = summary(e["video"]) if video.folder(e["video"]).is_dir() else None
            except (ValueError, OSError, KeyError, TypeError):
                s = None
            v = {k: s[k] for k in v} if s else {**v, "status": "hilang", "words": "Videonya sudah tidak ada"}
        L.append({"no": n, **{k: e.get(k) or "" for k in ("id", "title", "idea", "arc", "video")}, **v})
    return L


def _counts(L: list[dict]) -> dict:
    done, planned = sum(e["status"] == "jadi" for e in L), sum(e["status"] in ("rencana", "hilang") for e in L)
    return {"done": done, "planned": planned, "working": len(L) - done - planned, "waiting": sum(e["status"] == "menunggu" for e in L)}


def overview() -> list[dict]:
    from . import series_work
    result = []
    for i in ids():
        S = read(i)
        L = _episodes(S)
        result.append({"id": i, "title": S["title"], "theme": S["theme"], **_counts(L), "posters": [{"video": e["video"], "modified": e["modified"]} for e in L if e["poster"]][-3:], "place": S["places"][0]["set"] if S["places"] else "",
                       "queue": (read_work(i).get("queue") or {}).get("status") in series_work.ACTIVE, "modified": max([file(i).stat().st_mtime, *(e["modified"] for e in L)])})
    return sorted(result, key=lambda s: (not s["waiting"], -s["modified"]))


def details(id_: str) -> dict:
    from . import llm, series_work
    S, W = read(id_), read_work(id_)
    C, P, L = cards(), sets(), _episodes(S)
    for shown, e in zip(L, S["episodes"]):
        shown["summary"] = summary_of(e)
    return {**{k: S[k] for k in ("id", "title", "theme", "tone", "rules", "running_jokes", "defaults", "arcs", "rev")},
            "cast": [{**t, "name": C.get(t["card"], {}).get("name", t["card"]), "gone": t["card"] not in C} for t in S["cast"]], "places": [{**t, "name": P.get(t["set"], {}).get("name", t["set"]), "gone": t["set"] not in P} for t in S["places"]],
            "episodes": L, **_counts(L), "jobs": {k: series_work.job_view(W.get(k)) for k in ("bible", "episodes")}, "queue": series_work.queue_view(S, W, L), "spent": round(W.get("spent", 0), 2), "unpriced": bool(W.get("unpriced")),
            "llm": llm.is_ready(), "priced": series_work.priced(), "pictures": pictures(), "taken": sorted(taken()), "names": {k: v["name"] for k, v in {**C, **P}.items()}}


def library() -> dict:
    from .series_work import current_cards
    newest = current_cards()
    own = world.read(w) if (w := world.active()) else {"characters": [], "sets": []}  # the people and places of the world in use come first
    first = lambda L, mine: sorted(L, key=lambda x: x["id"] not in mine)  # noqa: E731
    return {"characters": first([{"id": k, **v, "current": k in newest} for k, v in cards().items()], own["characters"]), "sets": first([{"id": k, **v} for k, v in sets().items()], own["sets"]), "styles": sorted(f.stem for f in (ROOT / "styles").glob("*@*.json")), "pictures": pictures()}


def picture_file(name: str) -> Path:
    if not re.fullmatch(CARD, name):
        raise LookupError("gambar itu tidak ada")
    return WORK / "pictures" / f"{name}.{'jpg' if (ROOT / 'set' / name).is_dir() else 'png'}"


def pictures() -> dict[str, int]:
    """Pictures of characters and places that are ready; the missing ones are drawn in the background."""
    from . import series_work
    sources = {**{k: ROOT / "characters" / f"{k}.json" for k in cards()}, **{k: ROOT / "set" / k / "set.json" for k in sets()}}
    ready, missing = {}, []
    for k, s in sources.items():
        f = picture_file(k)
        if f.is_file() and f.stat().st_mtime >= s.stat().st_mtime:
            ready[k] = int(f.stat().st_mtime)
        else:
            missing.append(k)
    if missing:
        series_work.draw(missing)
    return ready


# ------------------------------------------------------------- routes
def get(path: str, query: dict):
    """Answer a GET under /api/series. A dict becomes JSON, a Path becomes a file, None means not found."""
    from . import llm
    if path in ("", "/"):
        return {"series": overview(), "llm": llm.is_ready(), "pictures": pictures()}
    if path == "/library":
        return library()
    if m := re.fullmatch(rf"/picture/({CARD})", path):
        return picture_file(m[1])
    if m := re.fullmatch(rf"/({ID})", path):
        return details(m[1])
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/series. None means not found."""
    from . import llm, series_work
    if path in ("", "/"):
        r = create(j)
        if j.get("propose") and llm.is_ready():
            series_work.launch(r["id"], "bible")
        return r
    m = re.fullmatch(rf"/({ID})/(bible|episode|propose|cancel|accept|discard|queue|delete)", path)
    if not m:
        return None
    id_, route = m[1], m[2]
    read(id_)
    if route == "bible":
        rev = j.get("rev")
        return save_bible(id_, j, rev if isinstance(rev, int) else -1)
    if route == "episode":
        return edit_episode(id_, j)
    if route == "delete":
        return delete(id_)
    if route == "queue":
        return series_work.control_queue(id_, j)
    kind = j.get("kind")
    if kind not in ("bible", "episodes"):
        raise ValueError("jenis usulan tidak dikenal")
    if route == "propose":
        return series_work.launch(id_, kind, count=j.get("count"), hint=j.get("hint"))
    if route == "accept":
        return series_work.accept(id_, kind, j.get("keep"))
    return series_work.cancel(id_, kind)
