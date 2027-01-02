"""Worlds (SPEC-022): everything one channel calls its own. People, places, style, and a way of telling stories.

A world lives in worlds/<id>.json. The one in use is named in worlds/active.json (not tracked). While a world is in use, agents
only find its people and places, so two owners who type the same request do not get the same cast. Model work is in world_work.py.
"""
import json
import os
import re
import time
from contextlib import contextmanager
from pathlib import Path

from . import cast, characters, look, video
from .environment import ROOT
from .suggest import choices

DIR = ROOT / "worlds"
WORK = ROOT / "out/worlds"
ACTIVE = DIR / "active.json"
ID = r"[a-z0-9][a-z0-9-]{0,60}"
CARD = r"[a-z][a-z0-9_]{0,60}@\d{1,4}"
SCOPE = "PANGGUNG_WORLD"  # set for a process that works on one video or series; "-" means the shared examples
MAX_CAST, MAX_PLACES = 12, 12


# ------------------------------------------------------------- files
def file(id_: str) -> Path:
    if not re.fullmatch(ID, str(id_ or "")) or id_ == "active":
        raise LookupError("dunia itu tidak ada")
    return DIR / f"{id_}.json"


def read(id_: str) -> dict:
    f = file(id_)
    if not f.is_file():
        raise LookupError("dunia itu tidak ada")
    base = {"id": id_, "title": id_, "about": "", "tone": "", "angle": "", "rules": [], "avoid": [], "seed": id_, "form": "", "cast": "", "colors": [], "style": "", "characters": [], "sets": [], "people": {}, "place_ideas": [], "rev": 0}
    return {**base, **json.loads(f.read_text("utf8"))}


@contextmanager
def _locked(name: str):
    from .series import _locked as lock  # the same lock file mechanism as series
    with lock(WORK / f"{name}.lock"):
        yield


@contextmanager
def edit(id_: str):
    with _locked(file(id_).stem):
        W = read(id_)
        yield W
        W["rev"] += 1
        video.write(file(id_), W)


def ids() -> list[str]:
    return sorted(f.stem for f in DIR.glob("*.json") if re.fullmatch(ID, f.stem) and f.stem != "active") if DIR.is_dir() else []


def new_id(title: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:40].strip("-") or "dunia"
    base = "dunia-" + base if base in ("active", "ideas") else base
    id_, n = base, 2
    while (DIR / f"{id_}.json").exists():
        id_, n = f"{base}-{n}", n + 1
    return id_


# ------------------------------------------------------------- which world applies now
def active() -> str:
    """The world the owner works in, or "" for the shared examples."""
    try:
        k = json.loads(ACTIVE.read_text("utf8"))["world"]
    except (OSError, ValueError, KeyError, TypeError):
        return ""
    return k if isinstance(k, str) and k in ids() else ""


def scope() -> str:
    """The world of the work at hand. A video keeps the world it was started in, whatever the owner opens later."""
    k = os.environ.get(SCOPE)
    if k is None:
        return active()
    return k if k in ids() else ""


def scoped(id_: str | None) -> dict:
    """Environment for a process that must stay in one world."""
    return {SCOPE: id_ or "-"}


def limited(kind: str, D: dict) -> dict:
    """Only what belongs to the world. A world without places yet still gets the shared ones, so it can be used at once."""
    if kind not in ("characters", "set") or not (k := scope()):
        return D
    own = set(read(k)["characters" if kind == "characters" else "sets"])
    mine = {n: v for n, v in D.items() if n in own}
    return {**mine, **{n: v for n, v in D.items() if n == "blank@1"}} if mine or (kind == "characters" and read(k)["cast"] == "tanpa tokoh") else D


def style() -> str:
    """The style of the world in use, or ""."""
    k = scope()
    s = read(k)["style"] if k else ""
    return s if s and look.ID.fullmatch(s) and (look.DIR / f"{s}.json").is_file() else ""


def add_asset(id_: str, kind: str, asset: str) -> None:
    """Called when a studio job finishes; the owner still approves the asset."""
    if id_ not in ids():
        return
    with edit(id_) as W:
        L = W["characters" if kind == "character" else "sets"]
        if asset not in L:
            L.append(asset)


def titles(id_: str, n: int = 12) -> list[str]:
    """What this world already told, newest first."""
    L = []
    for f in (ROOT / "video").glob("*/notes.json"):
        try:
            C = json.loads(f.read_text("utf8"))
        except (OSError, ValueError):
            continue
        if C.get("world") == id_ and C.get("title"):
            L.append((f.stat().st_mtime, str(C["title"])))
    return [t for _, t in sorted(L, reverse=True)[:n]]


def briefing(id_: str | None, already: bool = True) -> str:
    """The voice of the world for whoever writes a story in it."""
    if not id_ or id_ not in ids():
        return ""
    W = read(id_)
    L = [f'Dunia kanal ini: {W["title"]}. {W["about"]}'.strip()]
    L += [f"{n}: {W[k]}" for n, k in (("Bentuk video yang biasa", "form"), ("Nada", "tone"), ("Cara bercerita", "angle")) if W[k]]
    L += [f"{n}: " + "; ".join(W[k]) for n, k in (("Kebiasaan, pakai yang cocok saja", "rules"), ("Hindari", "avoid")) if W[k]]
    L.append("Permintaan pemilik untuk video ini lebih kuat daripada semua kebiasaan di atas. Tokoh dan tempat baru boleh dibuat bila ceritanya butuh.")
    if already and (T := titles(id_)):
        L.append("Sudah pernah dibuat, jangan diulang: " + "; ".join(T))
    return "\n".join(L)


# ------------------------------------------------------------- owner commands
def _text(v, limit: int, what: str) -> str:
    from .series import _text as clean
    return clean(v, limit, what)


def _rows(v, what: str) -> list[str]:
    if not isinstance(v, list) or len(v) > 10:
        raise ValueError(f"{what}: harus daftar berisi paling banyak 10")
    return [t for x in v if (t := _text(x, 200, what))]


def save(id_: str, j: dict) -> dict:
    clean = {k: _text(j[k], n, what) for k, n, what in (("title", 60, "nama"), ("about", 600, "tentang"), ("tone", 160, "nada"), ("form", 120, "bentuk"), ("angle", 300, "cara bercerita")) if k in j}
    clean |= {k: _rows(j[k], what) for k, what in (("rules", "selalu"), ("avoid", "jangan")) if k in j}
    if clean.get("title") == "":
        raise ValueError("nama dunianya tidak boleh kosong")
    with edit(id_) as W:
        W.update(clean)
    return {"ok": True}


def use(id_: str) -> dict:
    """Work in this world from now on. Its people count as approved: the owner has just seen them all."""
    from . import assets
    DIR.mkdir(exist_ok=True)
    if id_:
        W = read(id_)
        if not W["style"]:
            raise ValueError("dunia ini belum selesai dibangun")
        for k in W["characters"]:
            if assets.source("character", k) and assets.status("character", k) == "waiting":
                characters.approve(k)
    video.write(ACTIVE, {"world": id_})
    return {"active": id_}


def members(id_: str, j: dict) -> dict:
    """Bring in something from the library, or take it out. Nothing is deleted."""
    from . import assets
    kind, asset, action = str(j.get("kind") or ""), str(j.get("asset") or ""), j.get("action")
    if kind not in ("character", "set") or action not in ("add", "remove"):
        raise ValueError("perintah itu tidak ada")
    assets.find(kind, asset)
    with edit(id_) as W:
        L = W["characters" if kind == "character" else "sets"]
        if action == "add" and asset not in L:
            if len(L) >= (MAX_CAST if kind == "character" else MAX_PLACES):
                raise ValueError("sudah penuh. Keluarkan satu dulu")
            L.append(asset)
        if action == "remove" and asset in L:
            L.remove(asset)
            W["people"].pop(asset, None)
    return {"ok": True}


def _others(W: dict, but: str) -> list[dict]:
    from . import assets
    return [assets._read(f) for k in W["characters"] if k != but and (f := assets.source("character", k))]


def _in_series(who: str) -> bool:
    return any(f'"{who}"' in f.read_text("utf8") for f in (ROOT / "series").glob("*.json"))


def reshape(id_: str, j: dict) -> dict:
    """Another look for the same person, free of charge. A person that is already in a video or series gets a new version instead."""
    from . import assets
    who = str(j.get("card") or "")
    W = read(id_)
    if who not in W["characters"] or not (f := assets.source("character", who)):
        raise LookupError("tokoh itu tidak ada di dunia ini")
    old = assets._read(f)
    P = W["people"].get(who) or {"brief": {}, "turn": 0}
    brief = {**P["brief"], **{k: v for k, v in (j.get("brief") or {}).items() if k in cast.FIELDS}} if isinstance(j.get("brief"), dict) else P["brief"]
    for k, v in brief.items():
        options = cast.FIELDS.get(k, [])
        for x in v if isinstance(v, list) else [v]:
            if x not in options:
                raise ValueError(f'{k}: "{str(x)[:40]}" tidak ada. {choices(str(x), [o for o in options if o])}')
    person = _persona(j["persona"]) if isinstance(j.get("persona"), dict) else {}
    base = {k: v for k, v in old.items() if k not in ("approved_at", "accessories")} | {k: v for k, v in person.items() if k != "voice"}
    if person.get("voice"):
        base["voice"] = {**(old.get("voice") or {}), "dalang": person["voice"]}
    redraw = not person or brief != P["brief"]
    if not redraw and all(base.get(k) == old.get(k) for k in (*person,)):
        return {"card": who}
    turn = P["turn"] + redraw
    new = {**base, **(cast.choose(brief, f"{W['seed']}/{who}/{turn}", dna(W), [*_others(W, who), old], 8) if redraw else {})}
    locked, approved = bool(old.get("accessories") or assets.usage().get(f"character/{who}") or _in_series(who)), bool(old.get("approved_at"))
    if locked:
        from .asset_jobs import _next_version
        new["id"] = f'{who.split("@")[0]}@{_next_version("character", who)}'
    write_card(new)
    with edit(id_) as W:
        W["characters"] = [new["id"] if x == who else x for x in W["characters"]]
        W["people"].pop(who, None)
        W["people"][new["id"]] = {"brief": brief, "turn": turn}
    if approved:
        characters.approve(new["id"])
    return {"card": new["id"]}


def _persona(p: dict) -> dict:
    """Who somebody is, as typed by the owner."""
    from .asset_jobs import _voices
    out = {}
    for k, n, what in (("name", 30, "nama"), ("role", 60, "peran"), ("traits", 120, "sifat"), ("speaking_style", 160, "cara bicara")):
        if k in p:
            out[k] = _text(p[k], n, what)
            if not out[k]:
                raise ValueError(f"{what}nya tidak boleh kosong")
    if p.get("voice"):
        if p["voice"] not in _voices():
            raise ValueError(f'suara: {choices(str(p["voice"]), list(_voices()))}')
        out["voice"] = p["voice"]
    return out


def dna(W: dict) -> dict:
    return cast.dna(W["seed"], W["colors"])


def write_card(k: dict) -> None:
    """Check and store a card without drawing the big sheet; the library draws its pictures by itself."""
    if g := characters.check(k):
        raise characters.CharacterError("Kartu belum bisa dipakai:\n- " + "\n- ".join(g[:10]))
    video.write(ROOT / "characters" / f"{k['id']}.json", k)


def make_style(title: str, seed: str, colors=()) -> str:
    """The drawing style of a world, built from its seed: line, shade, paint, and finish."""
    D, S = cast.dna(seed, colors), look._load(look.DEFAULT)
    values = look.checked({**{f"grade.{k}": v for k, v in D["grade"].items()}, **{f"line.{k}": v for k, v in D["line"].items()}, "type.line": D["line"]["color"], **{f"finish.{k}": v for k, v in D["finish"].items()}})
    with look._lock:
        taken, base = {look._split(k)[0] for k in look.styles()}, look._slug(title)
        slug, i = base, 2
        while slug in taken:
            slug, i = f"{base}_{i}", i + 1
        S = {**look.apply_values(S, values), "id": f"{slug}@1", "title": title, "name": title}
        S["characters"]["shade"], S["color"]["accent"], S["color"]["ink"] = D["shade"], D["palette"][:5], D["line"]["color"]
        look._write(look.DIR / f"{slug}@1.json", (json.dumps(S, ensure_ascii=False, indent=1) + "\n").encode())
    return f"{slug}@1"


def delete(id_: str) -> dict:
    """Forget the world. Its people, places, and videos stay in the library; the file moves to out/ so a mistake can be undone."""
    from . import world_work
    W = read(id_)
    world_work.cancel(id_)
    with _locked(id_):
        (WORK / "deleted").mkdir(parents=True, exist_ok=True)
        if active() == id_:
            video.write(ACTIVE, {"world": ""})
        os.replace(file(id_), WORK / "deleted" / f"{id_}-{int(time.time())}.json")
    return {"deleted": W["title"]}


# ------------------------------------------------------------- pages
def _person(W: dict, k: str) -> dict | None:
    from . import asset_pictures, assets
    f = assets.source("character", k)
    if not f:
        return None
    c = assets._read(f)
    return {"id": k, "name": c.get("name", k), "role": c.get("role", ""), "traits": c.get("traits", ""), "speaking_style": c.get("speaking_style", ""), "voice": (c.get("voice") or {}).get("dalang", ""), "picture": asset_pictures.ready("character", k), "approved": assets.status("character", k, content=c) == "approved", "brief": (W["people"].get(k) or {}).get("brief")}


def _place(k: str) -> dict | None:
    from . import asset_pictures, assets
    f = assets.source("set", k)
    if not f:
        return None
    c = assets._read(f)
    return {"id": k, "name": c.get("name") or k, "purpose": c.get("purpose", ""), "picture": asset_pictures.ready("set", k), "approved": assets.status("set", k) == "approved"}


def row(id_: str) -> dict:
    W = read(id_)
    return {"id": id_, "title": W["title"], "about": W["about"], "palette": dna(W)["palette"], "people": [p for k in W["characters"][:5] if (p := _person(W, k))], "ready": bool(W["style"]), "count": [len(W["characters"]), len(W["sets"])]}


def details(id_: str) -> dict:
    from . import asset_jobs, asset_pictures, llm, world_work
    W, live = read(id_), world_work.state(id_)
    jobs = [{k: J.get(k) for k in ("id", "status", "stage", "sentence", "error", "result")} for J in asset_jobs.listing() if J.get("world") == id_ and J["kind"] == "set" and J["status"] != "done"]
    return {**{k: W[k] for k in ("id", "title", "about", "tone", "form", "cast", "angle", "rules", "avoid", "style", "rev", "place_ideas")}, "palette": dna(W)["palette"], "characters": [p for k in W["characters"] if (p := _person(W, k))], "sets": [p for k in W["sets"] if (p := _place(k))],
            "style_name": look.title(W["style"]) if W["style"] else "", "active": active() == id_, "job": live, "place_jobs": jobs, "drawing": asset_pictures.start() if not (live and live["status"] == "running") else True, "llm": llm.is_ready(), "fields": cast.FIELDS, "voices": asset_jobs._voices(), "blender": world_work.has_blender()}


def get(path: str, query: dict):
    """Answer a GET under /api/worlds."""
    from . import asset_pictures, llm, world_work
    if path in ("", "/"):
        return {"worlds": [row(k) for k in ids()], "active": active(), "llm": llm.is_ready(), "drawing": asset_pictures.start() if ids() else False, "tones": world_work.TONES, "casts": world_work.CASTS, "forms": world_work.FORMS}
    if path == "/now":
        k = active()
        return {"world": {"id": k, "title": read(k)["title"]} if k else None, "any": bool(ids())}
    if m := re.fullmatch(rf"/({ID})", path):
        return details(m[1])
    return None


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/worlds."""
    from . import world_work
    if path == "/ideas":
        return world_work.ideas(j)
    if path in ("", "/"):
        return world_work.create(j)
    if path == "/use":
        return use(str(j.get("id") or ""))
    m = re.fullmatch(rf"/({ID})/(save|use|members|reshape|place|build|delete)", path)
    if not m:
        return None
    id_, route = m[1], m[2]
    read(id_)
    return {"save": lambda: save(id_, j), "use": lambda: use(id_), "members": lambda: members(id_, j), "reshape": lambda: reshape(id_, j), "place": lambda: world_work.make_place(id_, str(j.get("sentence") or "")), "build": lambda: world_work.launch(id_), "delete": lambda: delete(id_)}[route]()
