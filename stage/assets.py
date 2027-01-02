"""The asset library as the owner sees it: every asset, its status, where it is used, and how the owner sorts it (SPEC-018).

The owner's sorting is in assets/catalog.json. It is not in library/, because every file there is part of the
fingerprint of rendered frames: one click on a star would throw away all cached frames. Asset files and ids never change here.
"""
import json
import os
import re
import shutil
import threading
import time
from contextlib import contextmanager
from pathlib import Path

from . import characters, modules, music
from .environment import ROOT
from .labels import show
from .suggest import choices
from .video import write

KINDS = ("character", "set", "gesture", "module", "music", "prop", "furniture")
CREATED = ("character", "set", "gesture", "module")  # kinds that are files an agent or the studio can add
VERSIONED = re.compile(r"[a-z][a-z0-9_]*@\d+")
CATEGORY = re.compile(r"k[0-9a-z]{1,12}")
MAX_NAME, MAX_NOTE, MAX_CATEGORIES = 60, 600, 40
SEARCH_KINDS = {"characters": "character", "set": "set", "gestures": "gesture", "modules": "module", "props": "prop", "furniture": "furniture"}
_thread_lock = threading.RLock()


class AssetError(ValueError):
    pass


# ------------------------------------------------------------- the owner's sorting
def catalog_file() -> Path:
    return ROOT / "assets/catalog.json"


def read_catalog() -> dict:
    f = catalog_file()
    try:
        d = json.loads(f.read_text("utf8")) if f.is_file() else {}
    except ValueError:
        raise AssetError("assets/catalog.json rusak, jadi kategori tidak bisa dibaca. Kembalikan berkas itu dari Git, lalu muat ulang") from None
    return {"categories": d.get("categories") or [], "assets": d.get("assets") or {}}


@contextmanager
def _locked():
    """One writer at a time, also between the app and a generation job. A lock left by a dead process expires."""
    f = ROOT / "out/catalog.lock"
    f.parent.mkdir(parents=True, exist_ok=True)
    with _thread_lock:
        until = time.time() + 10
        while True:
            try:
                os.close(os.open(f, os.O_CREAT | os.O_EXCL | os.O_WRONLY))
                break
            except (FileExistsError, PermissionError):
                try:
                    if time.time() - f.stat().st_mtime > 15:
                        f.unlink()
                        continue
                except FileNotFoundError:
                    continue
                if time.time() > until:
                    raise AssetError("katalog sedang dipakai proses lain. Coba lagi sebentar") from None
                time.sleep(0.05)
        try:
            yield
        finally:
            f.unlink(missing_ok=True)


@contextmanager
def _edit():
    with _locked():
        C = read_catalog()
        yield C
        C["assets"] = {k: C["assets"][k] for k in sorted(C["assets"]) if C["assets"][k]}
        write(catalog_file(), C)


def _text(v, limit: int, what: str) -> str:
    v = " ".join(str(v or "").split()) if limit <= MAX_NAME else str(v or "").strip()
    if len(v) > limit:
        raise AssetError(f"{what} terlalu panjang. Paling banyak {limit} huruf")
    return v


def edit_category(action: str, id_: str = "", name: str = "") -> dict:
    with _edit() as C:
        L = C["categories"]
        k = next((x for x in L if x["id"] == id_), None)
        if action in ("create", "rename"):
            name = _text(name, MAX_NAME, "nama kategori")
            if not name:
                raise AssetError("tulis nama kategorinya dulu")
            if any(x["name"].lower() == name.lower() and x is not k for x in L):
                raise AssetError(f'kategori "{name}" sudah ada')
        if action != "create" and not k:
            raise LookupError("kategori itu sudah tidak ada")
        if action == "create":
            if len(L) >= MAX_CATEGORIES:
                raise AssetError(f"paling banyak {MAX_CATEGORIES} kategori. Hapus yang tidak dipakai")
            used, n = {x["id"] for x in L}, 1
            while f"k{n}" in used:
                n += 1
            k = {"id": f"k{n}", "name": name}
            L.append(k)
        elif action == "rename":
            k["name"] = name
        elif action == "delete":
            L.remove(k)
            for a in C["assets"].values():  # the assets stay, only the label goes
                if id_ in a.get("categories", []):
                    a["categories"].remove(id_)
                    if not a["categories"]:
                        del a["categories"]
        else:
            raise AssetError(f'perintah "{action}" tidak ada')
        return dict(k)


def organise(keys: list, change: dict) -> int:
    """Change what the owner sees about one or more assets: favorite, hidden, name, note, categories, add, remove."""
    if not isinstance(keys, list) or not keys or len(keys) > 500:
        raise AssetError("pilih asetnya dulu")
    known = set(all_keys())
    unknown = [k for k in keys if k not in known]
    if unknown:
        raise LookupError(f'aset "{str(unknown[0])[:80]}" tidak ada')
    extra = set(change) - {"favorite", "hidden", "name", "note", "categories", "add", "remove"}
    if extra:
        raise AssetError(f'"{extra.pop()}" tidak bisa diatur')
    if len(keys) > 1 and {"name", "note"} & set(change):
        raise AssetError("nama dan catatan diubah satu per satu")
    with _edit() as C:
        valid = {x["id"] for x in C["categories"]}
        for n in ("categories", "add", "remove"):
            if n in change and not (isinstance(change[n], list) and set(map(str, change[n])) <= valid):
                raise LookupError("kategori itu sudah tidak ada")
        for key in keys:
            a = C["assets"].setdefault(key, {})
            for n in ("favorite", "hidden"):
                if n in change:
                    a[n] = bool(change[n])
            if "name" in change:
                a["name"] = _text(change["name"], MAX_NAME, "nama")
            if "note" in change:
                a["note"] = _text(change["note"], MAX_NOTE, "catatan")
            L = change["categories"] if "categories" in change else a.get("categories", [])
            L = [x for x in dict.fromkeys([*L, *change.get("add", [])]) if x not in change.get("remove", [])]
            a["categories"] = L
            for n in ("favorite", "hidden", "name", "note", "categories"):
                if not a.get(n):
                    a.pop(n, None)
    return len(keys)


def offered(kind: str, D: dict) -> dict:
    """What agents may see in a search: without hidden assets, and without studio results the owner has not approved.
    Videos that already use them stay valid, because the direction checker does not ask this."""
    try:
        A = read_catalog()["assets"]
    except AssetError:
        return D
    from . import world
    D = world.limited(kind, D)  # the owner's own people and places, when there is a world
    if kind == "music":
        closed = {k.split("/", 1)[1] for k, a in A.items() if k.startswith("music/") and a.get("hidden")}
        D = {k: v for k, v in D.items() if k not in closed}
        if closed and "mood" in D:
            D["mood"] = {k: {**v, "songs": {n: x for n, x in v["songs"].items() if n not in closed}} for k, v in D["mood"].items()}
        return D
    if kind not in SEARCH_KINDS:
        return D
    k = SEARCH_KINDS[kind]
    closed = {n for n in D if (a := A.get(f"{k}/{n}")) and (a.get("hidden") or (a.get("origin") and status(k, n, a) == "waiting"))}
    return {n: v for n, v in D.items() if n not in closed}


# ------------------------------------------------------------- every asset
def _read(f: Path) -> dict:
    return json.loads(f.read_text("utf8"))


def source(kind: str, id_: str) -> Path | None:
    """The main file of an asset that is a file. The id is checked first, so a path can never leave its folder."""
    if kind in ("character", "set"):
        if not VERSIONED.fullmatch(id_):
            return None
        f = ROOT / "characters" / f"{id_}.json" if kind == "character" else ROOT / "set" / id_ / "set.json"
    elif kind in ("gesture", "module"):
        if not modules.NAME.fullmatch(id_):
            return None
        f = ROOT / ("library/gestures" if kind == "gesture" else "modules") / f"{id_}.json"
    else:
        return None
    return f if f.is_file() else None


def ids(kind: str) -> list[str]:
    if kind == "character":
        L = [f.stem for f in (ROOT / "characters").glob("*@*.json")]
    elif kind == "set":
        L = [f.parent.name for f in (ROOT / "set").glob("*@*/set.json")]
    elif kind in ("gesture", "module"):
        L = [f.stem for f in (ROOT / ("library/gestures" if kind == "gesture" else "modules")).glob("*.json")]
    elif kind == "music":
        from .songs import SONGS
        return [*SONGS, *music.owned()]
    elif kind == "prop":
        return re.findall(r"^  ([a-z_]+): \[", (ROOT / "engine/props.js").read_text("utf8"), re.M)
    elif kind == "furniture":
        from .factory.catalog import CATALOG
        return [k for k in CATALOG if not k.startswith("_")]
    else:
        raise LookupError(f'jenis "{kind}" tidak ada')
    return sorted(x for x in L if source(kind, x))


def all_keys() -> list[str]:
    return [f"{k}/{i}" for k in KINDS for i in ids(k)]


def status(kind: str, id_: str, a: dict | None = None, content: dict | None = None) -> str:
    """"approved" or "waiting" for the owner."""
    if kind not in CREATED:
        return "approved"
    if kind == "set":
        a = read_catalog()["assets"].get(f"set/{id_}", {}) if a is None else a
        return "approved" if a.get("approved") else "waiting"
    m = _read(source(kind, id_)) if content is None else content
    if kind == "character":  # cards from the first library carry "accessories" and are locked, like approved ones
        return "approved" if m.get("approved_at") or m.get("accessories") else "waiting"
    return "approved" if m.get("status") == "pustaka" else "waiting"


def _sentence(t) -> str:
    t = str(t or "").strip()
    return t[:1].upper() + t[1:]


def _describe(kind: str, id_: str) -> dict:
    """Name and short description from the asset itself, before the owner's own name."""
    tidy = _sentence(id_.split("/", 1)[-1].split("@")[0].replace("_", " "))
    tidy = {"Ac": "AC"}.get(tidy, tidy)
    if kind == "music":
        from .songs import SONGS
        L = SONGS.get(id_)
        return {"name": tidy, "about": _sentence(L["feeling"]) if L else "Musik milikmu dari folder music", "group": _sentence(show(L["mood"])) if L else "Milikmu"}
    if kind == "prop":
        return {"name": tidy, "about": "Bisa dipegang tokoh", "group": "Benda di tangan"}
    if kind == "furniture":
        from .factory.catalog import CATALOG
        return {"name": tidy, "about": _sentence(CATALOG[id_]["purpose"]), "group": "Perabot"}
    f = source(kind, id_)
    m = _read(f)
    d = {"name": tidy, "about": _sentence(m.get("purpose")), "modified": f.stat().st_mtime, "content": m}
    if kind == "character":
        d |= {"name": m.get("name") or tidy, "about": {"Extra": "Orang lewat"}.get(_sentence(m.get("role")), _sentence(m.get("role")))}
    if kind == "set":
        d |= {"name": m.get("name") or tidy}
    return d


def usage() -> dict[str, dict]:
    """asset key -> {video id: title}, from every direction. Furniture counts the sets it stands in."""
    U: dict[str, dict] = {}
    folder = ROOT / "video"
    for f in sorted(folder.glob("*/direction.json")) if folder.is_dir() else []:
        try:
            A = _read(f)
            title, add = A.get("title") or f.parent.name.replace("-", " "), lambda k, i: U.setdefault(f"{k}/{i}", {}).__setitem__(f.parent.name, title)
            for t in A.get("characters") or []:
                add("character", str(t.get("card", "")) if isinstance(t, dict) else str(t))
            music_ = [A.get("music")]
            for s in A.get("scenes") or []:
                add("set", s.get("set") or A.get("set"))
                music_.append(s.get("music"))
                for m in s.get("modules") or []:
                    add("module", m.get("name") if isinstance(m, dict) else m)
                for p in (s.get("props") or {}).values():
                    add("prop", p.get("kind") if isinstance(p, dict) else p)
                for b in s.get("lines") or []:
                    music_ += [x.get("song") if isinstance(x, dict) else x for x in (b.get("music") if isinstance(b.get("music"), list) else [b.get("music")])]
                    for a in b.get("actions") or []:
                        if isinstance(a.get("do"), str):
                            add("gesture", a["do"])
            for m in music_:
                if isinstance(m, str) and m not in ("", "none"):
                    add("music", music.pick_song(m, A.get("id") or f.parent.name))
        except (ValueError, AttributeError, TypeError):
            continue  # a half-written direction must not close the library
    for i in ids("set"):
        f = ROOT / "set" / i / "layout.json"
        if f.is_file():
            L = _read(f)
            for b in L.get("props") or []:
                U.setdefault(f"furniture/{b.get('kind')}", {})[f"set/{i}"] = L.get("name") or i
    return U


def entry(kind: str, id_: str, C: dict, U: dict, siblings: dict | None = None) -> dict:
    key = f"{kind}/{id_}"
    a, d = C["assets"].get(key, {}), _describe(kind, id_)
    content = d.pop("content", None)
    version = int(id_.split("@")[1]) if kind in ("character", "set") else 0
    return {"key": key, "kind": kind, "id": id_, "original_name": d["name"], **d, **({"name": a["name"]} if a.get("name") else {}), "version": version if (siblings or {}).get(f"{kind}/{id_.split('@')[0]}", 0) > 1 else 0,
            "status": status(kind, id_, a, content), "hidden": bool(a.get("hidden")), "favorite": bool(a.get("favorite")), "categories": a.get("categories", []), "note": a.get("note", ""), "used": len(U.get(key, {})), "studio": bool(a.get("origin"))}


def listing() -> list[dict]:
    C, U, L, count = read_catalog(), usage(), [], {}
    for k in ("character", "set"):
        for i in ids(k):
            b = f"{k}/{i.split('@')[0]}"
            count[b] = count.get(b, 0) + 1
    for k in KINDS:
        for i in ids(k):
            try:
                L.append(entry(k, i, C, U, count))
            except (ValueError, KeyError, AttributeError):
                continue  # one broken file must not hide the others
    return L


def find(kind: str, id_: str) -> str:
    """The checked key of an existing asset."""
    if kind not in KINDS or id_ not in ids(kind):
        raise LookupError("aset itu tidak ada, mungkin sudah dihapus")
    return f"{kind}/{id_}"


# ------------------------------------------------------------- approval, origin, and removal
def approve(kind: str, id_: str) -> dict:
    """The same approval as `stage approve`; not available to agents."""
    key = find(kind, id_)
    if kind == "character":
        characters.approve(id_)
    elif kind in ("gesture", "module"):
        modules.approve(id_)
    elif kind == "set":
        with _edit() as C:
            C["assets"].setdefault(key, {})["approved"] = True
    return {"key": key, "status": status(kind, id_)}


def approve_by_name(name: str) -> dict:
    """For the CLI: `name@1` is a character, or else a set; other names are gestures and modules."""
    if "@" not in name:
        return modules.approve(name)
    if source("character", name):
        return characters.approve(name)
    if source("set", name):
        return approve("set", name)
    raise AssetError(f'"{name}" tidak ada. {choices(name, [*ids("character"), *ids("set")])}')


def record_origin(key: str, origin: dict) -> None:
    with _edit() as C:
        C["assets"].setdefault(key, {})["origin"] = origin


def _mentions(kind: str, id_: str) -> list[str]:
    """Files outside the library that name this asset: videos in every state, series, and examples."""
    word = re.compile(rf'"{re.escape(id_)}"')
    result = []
    for pattern in ("video/*/*.json", "series/**/*.json", "examples/*.json"):
        for f in ROOT.glob(pattern):
            if word.search(f.read_text("utf8", "replace")):
                result.append(f.relative_to(ROOT).as_posix())
    return result


def removable(kind: str, id_: str, a: dict, used: dict) -> str:
    """Empty when the asset may be deleted, otherwise the reason."""
    if kind not in CREATED or not a.get("origin"):
        return "Hanya aset buatan studio yang bisa dihapus. Yang ini bisa disembunyikan."
    if used or _mentions(kind, id_):
        return "Aset ini dipakai video, jadi tidak bisa dihapus. Sembunyikan saja."
    if status(kind, id_, a) == "approved":
        return "Aset yang sudah disetujui tidak dihapus. Sembunyikan saja."
    return ""


def _files(kind: str, id_: str) -> list[Path]:
    f = source(kind, id_)
    return [f.parent] if kind == "set" else [x for x in (f, f.with_suffix(".js")) if x.is_file()] if kind == "module" else [f]


def trash_folder() -> Path:
    return ROOT / "out/trash"


def delete(kind: str, id_: str) -> dict:
    """Move an unused, unapproved studio asset to out/trash. Nothing is erased."""
    key = find(kind, id_)
    C = read_catalog()
    a = C["assets"].get(key, {})
    reason = removable(kind, id_, a, usage().get(key, {}))
    if reason:
        raise AssetError(reason)
    name = entry(kind, id_, C, {})["name"]
    n = 0
    while (d := trash_folder() / f"{time.strftime('%Y%m%d-%H%M%S')}-{n}").exists():
        n += 1
    L = _files(kind, id_)
    write(d / "item.json", {"key": key, "name": name, "at": time.time(), "catalog": a, "files": [f.relative_to(ROOT).as_posix() for f in L]})
    for f in L:
        shutil.move(str(f), str(d / f.name))
    with _edit() as C:
        C["assets"].pop(key, None)
    return {"trash": d.name, "name": name}


def trash() -> list[dict]:
    L = []
    for f in sorted(trash_folder().glob("*/item.json"), reverse=True) if trash_folder().is_dir() else []:
        try:
            m = _read(f)
            L.append({"id": f.parent.name, "key": m["key"], "kind": m["key"].split("/")[0], "name": m["name"], "at": m["at"]})
        except (ValueError, KeyError):
            continue
    return L


def restore(trash_id: str) -> dict:
    if not re.fullmatch(r"\d{8}-\d{6}-\d{1,3}", str(trash_id)) or not (trash_folder() / trash_id / "item.json").is_file():
        raise LookupError("barang itu sudah tidak ada di tempat sampah")
    d = trash_folder() / trash_id
    m = _read(d / "item.json")
    targets = [ROOT / p for p in m["files"]]
    if any(t.exists() for t in targets):
        raise AssetError("nama itu sudah dipakai aset baru, jadi yang lama tidak bisa dikembalikan")
    for t in targets:
        t.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(d / t.name), str(t))
    with _edit() as C:
        C["assets"][m["key"]] = m.get("catalog") or {}
    shutil.rmtree(d)
    return {"key": m["key"]}


# ------------------------------------------------------------- one asset
def detail(kind: str, id_: str) -> dict:
    key = find(kind, id_)
    C, U = read_catalog(), usage()
    count = {f"{kind}/{id_.split('@')[0]}": sum(x.split("@")[0] == id_.split("@")[0] for x in ids(kind))} if kind in ("character", "set") else {}
    d, a = entry(kind, id_, C, U, count), C["assets"].get(key, {})
    d["videos"] = [{"id": i, "title": t} for i, t in U.get(key, {}).items()]
    d["locked"] = removable(kind, id_, a, U.get(key, {}))
    d["origin"] = a.get("origin")
    d["variants"] = [x for x in ids(kind) if x != id_ and x.split("@")[0] == id_.split("@")[0]] if kind in ("character", "set") else []
    facts = []
    f = source(kind, id_)
    m = _read(f) if f else {}
    if kind == "character":
        facts = [("Sifat", m.get("traits")), ("Cara bicara", m.get("speaking_style")), ("Kata khas", ", ".join(map(str, m.get("catchphrases") or [])))]
        d["technical"] = [("Suara", ", ".join(f"{k} {v}" for k, v in (m.get("voice") or {}).items()) or "belum dipilih"), ("Berkas", f"characters/{id_}.json")]
    elif kind == "set":
        P = m.get("points") or {}
        b = m.get("bounds") or []
        layout = f.parent / "layout.json"
        n = len(_read(layout).get("props") or []) if layout.is_file() else 0
        c = lambda k: sum(v.get("kind") == k for v in P.values())
        facts = [("Isi", f"{n} benda" if n else ""), ("Untuk tokoh", f"{c('stand')} tempat berdiri, {c('sit')} tempat duduk")]
        d["technical"] = [("Titik", ", ".join(P)), ("Batas", " x ".join(f"{b[i + 1] - b[i]:.1f} m" for i in (0, 2)).replace(".", ",") if len(b) > 3 else ""), ("Gaya", m.get("style", "")), ("Berkas", f"set/{id_}/")]
        d["moods"] = [n for n in ("morning", "evening", "tense", "night") if (f.parent / f"light-{n}.webp").is_file()]
    elif kind in ("gesture", "module"):
        if kind == "gesture":
            facts = [("Lama", f"{sum(s.get('duration', 0.45) + s.get('after', 0) for s in m.get('steps') or []):.1f} detik".replace(".", ","))]
        d["technical"] = [("Langkah", str(len(m.get("steps") or []))) if kind == "gesture" else ("Masukan", json.dumps(m.get("content"), ensure_ascii=False)[:400]), ("Berkas", f.relative_to(ROOT).as_posix())]
    d["facts"] = [{"label": k, "text": _sentence(v)} for k, v in facts if v]
    d["technical"] = [{"label": "Nama di berkas", "text": id_}, *({"label": k, "text": v} for k, v in d.get("technical", []) if v)]
    return d
