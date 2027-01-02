"""Pictures for the asset library (SPEC-018): small WebP files in out/asset-pictures, drawn by the same engine as the videos.

A file name carries a fingerprint of the asset, so a changed asset gets a new picture. The page never waits:
`start()` fills what is missing in the background, run as `python -m stage.asset_pictures`.
"""
import functools
import hashlib
import json
import os
import re
import subprocess
import sys
import threading
import time
from pathlib import Path

from . import assets
from .environment import ROOT, require
from .labels import EMOTIONS, show

LOOK = 2  # raise when the drawing of the pictures themselves changes
SETS = ("morning", "evening", "tense", "night")
MODEL_CHARACTER = "raka@1"  # shows the gestures
GESTURE_FPS, STALE = 15, 30
_start_lock = threading.Lock()


def folder() -> Path:
    return ROOT / "out/asset-pictures"


@functools.lru_cache(4096)
def _digest(path: str, mtime: int, size: int) -> str:
    return hashlib.sha256(Path(path).read_bytes()).hexdigest()


def _fingerprint(kind: str, id_: str) -> str:
    f = assets.source(kind, id_)
    if not f and kind == "prop":
        f = ROOT / "engine/props.js"
    elif not f and kind == "furniture":
        f = ROOT / "stage/factory/catalog.py"
    files = [f, f.with_suffix(".js")] if kind == "module" else [f] if f else []
    s = [str(LOOK), *(_digest(str(x), x.stat().st_mtime_ns, x.stat().st_size) for x in files if x.is_file())]
    return hashlib.sha256("/".join(s).encode()).hexdigest()[:10]


def views(kind: str, id_: str) -> list[str]:
    if kind == "character":
        return ["card", "sheet"]
    if kind == "set":
        f = ROOT / "set" / id_
        return ["card", *(n for n in SETS if (f / f"light-{n}.webp").is_file()), "layout"]
    return ["card", "motion"] if kind in ("gesture", "module") else ["card"]


def path(kind: str, id_: str, view: str) -> Path:
    """Where a picture is, or will be. Any id is safe: unusual names become a hash."""
    place = id_ if re.fullmatch(r"[a-z0-9_@]{1,80}", id_) else hashlib.sha256(id_.encode()).hexdigest()[:20]
    return folder() / kind / place / f"{view}-{_fingerprint(kind, id_)}.webp"


def ready(kind: str, id_: str, view: str = "card") -> str:
    """The version of a picture for its address, or "" while it is not there."""
    f = path(kind, id_, view)
    return f.stem.rsplit("-", 1)[1] if f.is_file() else ""


def _failures() -> dict:
    f = folder() / "failed.json"
    try:
        return json.loads(f.read_text("utf8")) if f.is_file() else {}
    except ValueError:
        return {}


def missing(kinds=assets.KINDS) -> list[tuple[str, str, str]]:
    """Library cards first, then the large pictures."""
    bad = _failures()
    L = [(k, i, v) for k in kinds for i in assets.ids(k) for v in views(k, i)]
    L = [x for x in L if not (f := path(*x)).is_file() and f.relative_to(folder()).as_posix() not in bad]
    order = {k: n for n, k in enumerate(("character", "set", "gesture", "module", "music", "prop", "furniture"))}
    return sorted(L, key=lambda x: (x[2] not in ("card", "motion"), order[x[0]]))


# ------------------------------------------------------------- drawing
def _save(im, f: Path, **options) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.with_suffix(".tmp")
    im.save(t, "WEBP", **{"quality": 86, "method": 4, **options})
    os.replace(t, f)
    for old in f.parent.glob(f"{f.stem.rsplit('-', 1)[0]}-*.webp"):  # pictures of an earlier version
        if old != f:
            old.unlink(missing_ok=True)


def _song(id_: str):
    """The melody as notes on a staff: a picture of what is really played."""
    from PIL import Image, ImageDraw

    from .music import melody, _play_owned
    from .songs import SONGS
    w, h, ink = 640, 480, "#2a1c2b"
    L = SONGS.get(id_)
    colour = {"funny": "#ffbe3d", "relaxed": "#8cc7a1", "cheerful": "#f6a860", "tense": "#d2302a", "sad": "#6f93b5", "touching": "#e79a93", "mystery": "#7d6a9c"}.get(L["mood"] if L else "", "#ffe3b8")
    im = Image.new("RGB", (w * 2, h * 2), colour)
    d = ImageDraw.Draw(im)
    left, right, top, bottom = 70, w * 2 - 70, 190, h * 2 - 190
    for i in range(5):
        y = top + (bottom - top) * i / 4
        d.line([left, y, right, y], fill=ink, width=4)
    if L:
        notes, t = [], 0.0
        for bar in melody(L["sections"]["A"][1])[:2]:
            notes += [(t + a, p, n) for a, p, n in bar if p is not None]
            t += 4 if not L.get("beats") else L["beats"]
        low, high, end = min(p for _, p, _ in notes), max(p for _, p, _ in notes), max(t, 1)
        for a, p, n in notes:
            x, y = left + 46 + (right - left - 92) * a / end, bottom - (bottom - top) * (p - low) / max(1, high - low)
            up = y > (top + bottom) / 2
            stem = x + 21 if up else x - 21
            d.line([stem, y, stem, y + (-130 if up else 130)], fill=ink, width=8)
            d.ellipse([x - 27, y - 20, x + 27, y + 20], fill="#fff" if n >= 2 else ink, outline=ink, width=8)
    else:
        import numpy as np
        x = np.abs(_play_owned(id_, 20, False)[0]).max(1)
        x = np.array([s.max() for s in np.array_split(x, 60)])
        x = x / (x.max() + 1e-9)
        for i, v in enumerate(x):
            a, r = left + (right - left) * (i + 0.5) / len(x), 12 + v * (bottom - top) * 0.7
            d.line([a, h - r, a, h + r], fill=ink, width=10)
    return im.resize((w, h), Image.LANCZOS)


def _layout(id_: str):
    from .factory.photo import top_view
    S = json.loads((ROOT / "set" / id_ / "set.json").read_text("utf8"))
    S.setdefault("obstacles", [])
    S.setdefault("front", 99)
    S["points"] = {show(n): v for n, v in S["points"].items()}
    return top_view(S, 760)


def _furniture_glb(id_: str, work: Path) -> Path:
    """One prop from the set factory, without baking."""
    from .factory import textures
    from .factory.catalog import CATALOG, random_for
    from .factory.set import _glb
    from .factory.shapes import Assembler
    K, b = CATALOG[id_], Assembler()
    b.place(0, 0, 0, 0, 1, id_, random_for(id_))
    K["image"](b, *K["size"], {"kind": id_, "name": id_, "position": {}}, b.r)
    J = b.mesh(256)
    for n in J["material"]:
        if n == "!kaca":
            continue
        name = n.split(":")[-1].lstrip("!") if n[0] == "!" else textures.file_name(n)
        if not (work / name).is_file():
            (textures.board(b.boards[name]) if n[0] == "!" else textures.create(n)).save(work / name)
    f = work / f"{id_}.glb"
    f.write_bytes(_glb(J, work))
    return f


def _seconds(id_: str) -> float:
    m = json.loads((ROOT / "library/gestures" / f"{id_}.json").read_text("utf8"))
    return min(8.0, 0.3 + sum(s.get("duration", 0.45) + s.get("after", 0) for s in m["steps"]) * 1.15 + 0.9)


def _task(kind: str, id_: str, view: str, work: Path) -> dict:
    """What tools/asset_pictures.mjs has to draw."""
    x = {"key": f"{kind}/{id_}/{view}", "id": id_, "output": str(path(kind, id_, view))}
    if kind == "character":
        return {**x, "page": "character", "view": view, **({"width": 1600, "height": 1240, "words": EMOTIONS} if view == "sheet" else {"width": 720, "height": 960})}
    if kind == "set":
        has = [n for n in SETS if (ROOT / "set" / id_ / f"light-{n}.webp").is_file()]
        mood = view if view in SETS else "evening" if "evening" in has or not has else has[0]
        return {**x, "page": "set", "mood": mood, **({"width": 720, "height": 540} if view == "card" else {"width": 1200, "height": 900})}
    if kind == "prop":
        return {**x, "page": "prop", "width": 480, "height": 480}
    if kind == "furniture":
        return {**x, "page": "furniture", "width": 480, "height": 480, "glb": "/" + _furniture_glb(id_, work).relative_to(ROOT).as_posix()}
    frames = str(work / f"{kind}-{id_}-{view}-%.webp")
    if kind == "gesture":
        s = _seconds(id_)
        return {**x, "page": "gesture", "card": MODEL_CHARACTER, "output": frames, "width": 480, "height": 640, "seconds": s, "frames": round(s * GESTURE_FPS)}
    m = json.loads((ROOT / "modules" / f"{id_}.json").read_text("utf8"))
    return {**x, "page": "set", "id": "uji@1", "mood": "evening", "output": frames, "width": 480, "height": 640, "modules": [{"name": id_, "content": m.get("example") or {}}], "times": [round(0.4 + i / 10, 2) for i in range(30)]}


def _animate(kind: str, id_: str, work: Path) -> None:
    """Frames become one moving picture, and its most telling frame becomes the card."""
    import numpy as np
    from PIL import Image
    L = [Image.open(f).convert("RGB") for f in sorted(work.glob(f"{kind}-{id_}-motion-*.webp"))]
    small = [np.asarray(x.resize((48, 64)), float) for x in L]
    far = [np.abs(s - small[0]).mean() for s in small]
    _save(L[int(np.argmax(far))], path(kind, id_, "card"))
    _save(L[0], path(kind, id_, "motion"), save_all=True, append_images=L[1:], duration=round(1000 / (GESTURE_FPS if kind == "gesture" else 10)), loop=0, quality=80, method=2)


def draw(items: list[tuple[str, str, str]], on_progress=lambda key, error: None) -> dict[str, str]:
    """Draw these pictures now. Returns the errors by relative file name."""
    import tempfile
    errors, tasks, place = {}, [], {}

    def finished(kind, id_, view, error=""):
        if error:
            errors[path(kind, id_, view).relative_to(folder()).as_posix()] = error
        on_progress(f"{kind}/{id_}/{view}", error)

    folder().mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=folder(), prefix="work-") as t:
        work = Path(t)
        items = list(dict.fromkeys((k, i, "motion") if k in ("gesture", "module") else (k, i, v) for k, i, v in items))  # a moving picture also makes its card
        for kind, id_, view in items:
            try:
                if kind == "music":
                    _save(_song(id_), path(kind, id_, view))
                elif view == "layout":
                    _save(_layout(id_), path(kind, id_, view))
                else:
                    tasks.append(_task(kind, id_, view, work))
                    place[tasks[-1]["key"]] = (kind, id_, view)
                    continue
                finished(kind, id_, view)
            except Exception as e:  # noqa: BLE001  one odd asset must not stop the others
                finished(kind, id_, view, f"{type(e).__name__}: {e}"[:300])
        if tasks:
            (work / "tasks.json").write_text(json.dumps(tasks), "utf8")
            with subprocess.Popen([require("node"), str(ROOT / "tools/asset_pictures.mjs"), str(work / "tasks.json")], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True, encoding="utf8", cwd=ROOT) as p:
                for line in p.stdout:
                    h = json.loads(line)
                    kind, id_, view = place.pop(h["key"])
                    error = h.get("error", "")
                    if not error and kind in ("gesture", "module"):
                        try:
                            _animate(kind, id_, work)
                        except (OSError, ValueError) as e:
                            error = str(e)[:300]
                    elif not error:
                        f = path(kind, id_, view)
                        for old in f.parent.glob(f"{view}-*.webp"):
                            if old != f:
                                old.unlink(missing_ok=True)
                    finished(kind, id_, view, error)
            for x in place.values():
                finished(*x, "penggambar berhenti sebelum selesai")
    return errors


# ------------------------------------------------------------- background
def _beat() -> Path:
    return folder() / "working"


def is_running() -> bool:
    f = _beat()
    return f.is_file() and time.time() - f.stat().st_mtime < STALE


def start(retry: bool = False) -> bool:
    """Fill in what is missing, in one background process at a time. True while pictures are still coming."""
    with _start_lock:
        if retry:
            (folder() / "failed.json").unlink(missing_ok=True)
        if is_running():
            return True
        if not missing():
            return False
        folder().mkdir(parents=True, exist_ok=True)
        _beat().touch()
        from . import tools
        with (folder() / "log.txt").open("w", encoding="utf8") as f:
            p = subprocess.Popen([sys.executable, "-m", "stage.asset_pictures"], stdout=f, stderr=subprocess.STDOUT, cwd=ROOT, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8"})
        tools._CHILDREN[p.pid] = p
        return True


def main() -> None:
    if hasattr(os, "nice"):
        os.nice(10)  # a render or a bake goes first
    done = threading.Event()

    def beat():
        while not done.wait(5):
            _beat().touch()
    threading.Thread(target=beat, daemon=True).start()
    try:
        while L := missing():
            errors = draw(L[:40], lambda key, error: print(key, error or "ok", flush=True))
            still = {path(*x).relative_to(folder()).as_posix(): "tidak jadi" for x in L[:40] if not path(*x).is_file()}
            if errors or still:
                (folder() / "failed.json").write_text(json.dumps({**_failures(), **still, **errors}, ensure_ascii=False, indent=1), "utf8")
    finally:
        done.set()
        _beat().unlink(missing_ok=True)


if __name__ == "__main__":
    main()
