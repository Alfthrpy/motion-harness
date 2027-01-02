"""Style studio (SPEC-020): list, edit, and choose the drawing style. A style is styles/<name>@<version>.json."""
import base64
import copy
import json
import os
import re
import threading
from pathlib import Path

from . import llm
from .environment import ROOT
from .suggest import choices

DIR = ROOT / "styles"
PICTURES = DIR / "pictures"
CHOICE = DIR / "default.json"  # the owner's own default; not tracked
DEFAULT = "jernih@1"
# Kept out of the files: a changed style file would void the drafts approved with it.
TITLES = {"jernih@1": "Jernih", "utama@1": "Hangat", "kertas@1": "Kertas", "cetak@1": "Cetak"}
NOTES = {"jernih@1": "Warna apa adanya, putih tetap putih", "utama@1": "Kuning sore, seperti lampu warung", "kertas@1": "Tokoh seperti guntingan kertas", "cetak@1": "Titik raster empat tinta, seperti komik cetak"}
ID = re.compile(r"[a-z0-9][a-z0-9_]{0,30}@\d{1,3}")
HEX = re.compile(r"#[0-9a-fA-F]{6}")
_lock = threading.Lock()

# What the owner may change: path in the style file -> how it is shown. "full" ones appear in Mode lengkap.
SLIDERS = [
    {"key": "grade.paint", "group": "Warna", "name": "Kurangi kuning di ruangan", "min": 0, "max": 1, "step": 0.05, "fallback": 0, "low": "cat asli", "high": "cat pilihanmu"},
    {"key": "grade.paint_color", "group": "Warna", "name": "Warna cat pengganti", "kind": "color", "fallback": "#f4f3ee", "presets": ["#f6f4ec", "#dfe9ee", "#a9cfe0", "#bfdcc4", "#f0c9c4", "#d3c8e6"]},
    {"key": "grade.neutral", "group": "Warna", "name": "Lampu lebih putih", "min": 0, "max": 1, "step": 0.05, "fallback": 0, "low": "kuning", "high": "putih"},
    {"key": "grade.warmth", "group": "Warna", "name": "Dingin atau hangat", "min": -0.6, "max": 0.6, "step": 0.02, "fallback": 0, "low": "dingin", "high": "hangat"},
    {"key": "grade.saturation", "group": "Warna", "name": "Kepekatan warna", "min": 0, "max": 1.6, "step": 0.05, "fallback": 1, "low": "pudar", "high": "pekat"},
    {"key": "grade.brightness", "group": "Warna", "name": "Terang", "min": -0.6, "max": 0.6, "step": 0.02, "fallback": 0, "low": "gelap", "high": "terang"},
    {"key": "grade.contrast", "group": "Warna", "name": "Kontras", "min": 0.75, "max": 1.35, "step": 0.01, "fallback": 1, "low": "lembut", "high": "tegas"},
    {"key": "line.thickness", "group": "Garis dan tokoh", "name": "Tebal garis", "min": 0.03, "max": 0.17, "step": 0.005, "fallback": 0.1, "low": "tipis", "high": "tebal"},
    {"key": "line.color", "group": "Garis dan tokoh", "name": "Warna garis", "kind": "color", "fallback": "#2b1f22", "presets": ["#2b1f22", "#111111", "#241c44", "#4a2c1d", "#1d3b36"]},
    {"key": "characters.cheeks", "group": "Garis dan tokoh", "name": "Warna pipi", "kind": "color", "fallback": "#e8705f", "full": True, "presets": ["#e8705f", "#f08aa0", "#d9603f"]},
    {"key": "finish.print", "group": "Kesan gambar", "name": "Titik cetak komik", "min": 0, "max": 1, "step": 0.05, "fallback": 0, "low": "tidak ada", "high": "jelas"},
    {"key": "finish.fiber", "group": "Kesan gambar", "name": "Serat kertas", "min": 0, "max": 0.4, "step": 0.02, "fallback": 0, "low": "tidak ada", "high": "jelas"},
    {"key": "finish.focus", "group": "Kesan gambar", "name": "Latar kabur", "min": 0, "max": 2, "step": 0.1, "fallback": 1, "low": "tajam", "high": "kabur"},
    {"key": "finish.vignette", "group": "Kesan gambar", "name": "Tepi gelap", "min": 0, "max": 0.6, "step": 0.02, "fallback": 0, "full": True, "low": "tidak ada", "high": "gelap"},
    {"key": "finish.grain", "group": "Kesan gambar", "name": "Bintik film", "min": 0, "max": 0.1, "step": 0.005, "fallback": 0, "full": True, "low": "bersih", "high": "berbintik"},
    {"key": "type.scale", "group": "Teks", "name": "Besar teks", "min": 0.7, "max": 1.4, "step": 0.05, "fallback": 1, "low": "kecil", "high": "besar"},
    {"key": "type.content", "group": "Teks", "name": "Warna teks", "kind": "color", "fallback": "#fffdf6", "presets": ["#ffffff", "#ffe14d", "#fffdf6"]},
    {"key": "type.line", "group": "Teks", "name": "Warna tepi teks", "kind": "color", "fallback": "#2b1f22", "presets": ["#2b1f22", "#111111", "#241c44"]},
]
BY_KEY = {k["key"]: k for k in SLIDERS}


def styles() -> dict:
    return {f.stem: json.loads(f.read_text("utf8")) for f in sorted(DIR.glob("*@*.json"))}


def _split(id_: str) -> tuple[str, int]:
    name, version = id_.split("@")
    return name, int(version)


def newest() -> list[str]:
    """One id per style: an edited style replaces its older version in the lists, while old videos keep theirs."""
    L = {}
    for k in styles():
        n, v = _split(k)
        L[n] = max(L.get(n, 0), v)
    return sorted((f"{n}@{v}" for n, v in L.items()), key=lambda k: (k not in TITLES, list(TITLES).index(k) if k in TITLES else 0, k))


def default() -> str:
    from . import world
    if k := world.style():
        return k
    try:
        k = json.loads(CHOICE.read_text("utf8"))["default"]
    except (OSError, ValueError, KeyError, TypeError):
        k = ""
    return k if isinstance(k, str) and ID.fullmatch(k) and (DIR / f"{k}.json").is_file() else DEFAULT


def title(k: str, D: dict | None = None) -> str:
    """The name the owner sees."""
    return TITLES.get(k) or (D or styles().get(k) or {}).get("title") or k.split("@")[0].replace("_", " ").capitalize()


def _load(k) -> dict:
    if not isinstance(k, str) or not ID.fullmatch(k) or not (DIR / f"{k}.json").is_file():
        raise LookupError("gaya itu tidak ada")
    return json.loads((DIR / f"{k}.json").read_text("utf8"))


def read_values(D: dict) -> dict:
    result = {}
    for k in SLIDERS:
        a, b = k["key"].split(".")
        result[k["key"]] = D.get(a, {}).get(b, k["fallback"])
    return result


def checked(values) -> dict:
    """Only known settings, inside their range."""
    if not isinstance(values, dict):
        raise ValueError("setelan gaya tidak terbaca")
    result = {}
    for key, v in values.items():
        k = BY_KEY.get(key)
        if not k:
            raise ValueError(f'setelan "{key}" tidak ada. {choices(str(key), BY_KEY)}')
        if k.get("kind") == "color":
            if not isinstance(v, str) or not HEX.fullmatch(v):
                raise ValueError(f'{k["name"]}: tulis warna seperti "#f4f3ee"')
            result[key] = v.lower()
        else:
            if isinstance(v, bool) or not isinstance(v, (int, float)) or v != v:
                raise ValueError(f'{k["name"]}: harus angka {k["min"]} sampai {k["max"]}')
            result[key] = round(min(k["max"], max(k["min"], v)), 4)
    return result


def apply_values(D: dict, values: dict) -> dict:
    D = copy.deepcopy(D)
    before = read_values(D)
    for key, v in values.items():
        if v != before[key]:  # untouched settings stay absent, so nothing changes by only opening the editor
            a, b = key.split(".")
            D.setdefault(a, {})[b] = v
    old = before["line.thickness"]
    if D["line"]["thickness"] != old:
        D["line"]["thin"] = round(D["line"]["thin"] * D["line"]["thickness"] / old, 4)  # thin lines follow the thick ones
    return D


def used_by(k: str) -> list[dict]:
    """Videos and series that name this style."""
    L = []
    for what, files in (("video", (ROOT / "video").glob("*/direction.json")), ("series", (ROOT / "series").glob("*.json"))):
        for f in files:
            try:
                D = json.loads(f.read_text("utf8"))
            except (OSError, ValueError):
                continue
            own = D.get("style", "utama@1") if what == "video" else (D.get("defaults") or D).get("style")
            if own == k:
                L.append({"kind": what, "id": f.parent.name if what == "video" else f.stem, "title": D.get("title") or f.stem})
    return L


def _picture(k: str) -> str:
    f = PICTURES / f"{k}.jpg"
    if f.is_file():
        return f"/api/styles/picture/{k}?{f.stat().st_mtime_ns // 1_000_000}"
    return f"/gambar/style-{_split(k)[0]}.jpg" if k in TITLES else "/gambar/cover-small.jpg"


def _row(k: str) -> dict:
    D = _load(k)
    return {"id": k, "name": title(k, D), "note": NOTES.get(k, ""), "own": k not in TITLES, "picture": _picture(k), "used": len(used_by(k))}


def _stages() -> list[dict]:
    """Places the live preview may show. Sets with their own code are left out: agent code never runs in the owner's page."""
    from .assets import offered
    D = {f.parent.name: json.loads(f.read_text("utf8")) for f in sorted((ROOT / "set").glob("*/set.json"))}
    D = offered("set", {k: v for k, v in D.items() if not v.get("code")})
    return [{"id": k, "name": v.get("name", k)} for k, v in D.items()]


def preview_plan(place: str, mood: str) -> dict:
    """Two people talking in one place: the picture the editor changes live."""
    if place not in {x["id"] for x in _stages()}:
        raise LookupError("tempat itu tidak bisa dipakai untuk contoh")
    P = json.loads((ROOT / "set" / place / "set.json").read_text("utf8"))["points"]
    x, _, z = (P.get("middle") or next(iter(P.values())))["pos"]
    cards = [f.stem for f in sorted((ROOT / "characters").glob("*@*.json"))]
    two = [next((c for c in cards if c.startswith(n)), cards[i]) for i, n in enumerate(("raka@", "nina@"))]
    people = [{"name": n, "card": c, "at": [x + s * 0.5, z], "facing": -s * 50, "emotion": e, "events": [{"t": 0.01, "do": "look", "to": o}]} for n, c, s, e, o in (("a", two[0], -1, "nervous", "b"), ("b", two[1], 1, "proud", "a"))]
    return {"id": "contoh", "seed": "contoh", "start": 0, "until": 3, "total_duration": 3, "style": default(), "set": place, "mood": mood, "fps": 30, "size": [1080, 1920], "characters": people, "props": [], "modules": [], "card": [],
            "camera": [{"t": 0, "shot": "two", "who": ["a", "b"]}], "subtitle": [{"t": 0, "until": 3, "text": "Serius, ini warnanya?"}]}


def get(path: str, query: dict):
    """Answer a GET under /api/styles."""
    if path in ("", "/"):
        return {"default": default(), "styles": [_row(k) for k in newest()], "llm": llm.is_ready()}
    if path == "/preview":
        mood = query.get("mood", "evening")
        if mood not in ("morning", "evening", "tense", "night"):
            raise ValueError("suasana itu tidak ada")
        return preview_plan(query.get("place") or "warkop@1", mood)
    if m := re.fullmatch(rf"/picture/({ID.pattern})", path):
        return PICTURES / f"{m[1]}.jpg"
    if m := re.fullmatch(rf"/one/({ID.pattern})", path):
        D = _load(m[1])
        return {**_row(m[1]), "values": read_values(D), "sheet": D, "settings": SLIDERS, "places": _stages(), "used_by": used_by(m[1]), "llm": llm.is_ready()}
    return None


def _slug(name: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", name.lower()).strip("_")[:28] or "gaya"


def save(j: dict) -> dict:
    """Keep the edit. A built-in style is never overwritten; an own style that videos use gets a new version."""
    source, name, values = j.get("from"), " ".join(str(j.get("name") or "").split())[:40], checked(j.get("values") or {})
    D = _load(source)
    if not name:
        raise ValueError("beri nama gayanya dulu")
    picture = str(j.get("picture") or "")
    image = b""
    if picture:
        head, _, data = picture.partition(",")
        try:
            image = base64.b64decode(data, validate=True) if head == "data:image/jpeg;base64" else b""
        except ValueError:
            image = b""
        if image[:3] != b"\xff\xd8\xff":
            raise ValueError("gambar contohnya tidak terbaca")
    with _lock:
        taken = {_split(k)[0] for k in styles()}
        if j.get("replace") and source not in TITLES:
            n, v = _split(source)
            id_ = f"{n}@{max(_split(k)[1] for k in styles() if _split(k)[0] == n) + 1}" if used_by(source) else source
        else:
            slug, i = _slug(name), 2
            base = slug
            while slug in taken:
                slug, i = f"{base}_{i}", i + 1
            id_ = f"{slug}@1"
        D = {**apply_values(D, values), "id": id_, "title": name, "name": name}
        _write(DIR / f"{id_}.json", (json.dumps(D, ensure_ascii=False, indent=1) + "\n").encode())
        if image:
            PICTURES.mkdir(exist_ok=True)
            _write(PICTURES / f"{id_}.jpg", image)
        if default() == source and id_ != source and j.get("replace"):
            _choose(id_)
    return {"id": id_, "name": name, "new_version": id_ != source and bool(j.get("replace"))}


def _choose(k: str) -> None:
    """The style for new videos. Inside a world it is the style of that world."""
    from . import world
    if w := world.active():
        with world.edit(w) as W:
            W["style"] = k
    else:
        _write(CHOICE, json.dumps({"default": k}).encode())


def _write(f: Path, content: bytes) -> None:
    t = f.with_name(f.name + ".part")
    t.write_bytes(content)
    os.replace(t, f)


def delete(k) -> dict:
    _load(k)
    if k in TITLES:
        raise ValueError("gaya bawaan tidak bisa dihapus")
    if L := used_by(k):
        raise ValueError(f'gaya ini masih dipakai {L[0]["title"]}' + (f" dan {len(L) - 1} lainnya" if len(L) > 1 else ""))
    with _lock:
        if default() == k:
            CHOICE.unlink(missing_ok=True)
        (DIR / f"{k}.json").unlink()
        (PICTURES / f"{k}.jpg").unlink(missing_ok=True)
    return {"ok": True}


def suggest(j: dict) -> dict:
    """The owner describes the look in words; the model answers with settings only, which are checked like any edit."""
    words, now = " ".join(str(j.get("words") or "").split())[:300], {**read_values(_load(j.get("id"))), **checked(j.get("values") or {})}
    if not words:
        raise ValueError("tulis dulu maunya seperti apa")
    if not llm.is_ready():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan")
    guide = "\n".join(f'{k["key"]}: {k["name"]}, ' + ("warna #rrggbb" if k.get("kind") == "color" else f'{k["min"]} ({k["low"]}) sampai {k["max"]} ({k["high"]})') for k in SLIDERS)
    system = ("Kamu mengatur gaya gambar kartun (tokoh 2D bergaris di ruang 3D). Ubah setelan yang perlu saja supaya cocok dengan permintaan; warna kulit tokoh harus tetap wajar dan teks tetap terbaca. "
              f'Jawab satu objek JSON {{"values": {{setelan: nilai}}, "why": "satu kalimat Indonesia"}} tanpa teks lain.\n\n{guide}')
    m, u = llm.call([{"role": "system", "content": system}, {"role": "user", "content": f"Sekarang: {json.dumps(now)}\nPermintaan: {words}"}], max=4000)
    try:
        answer = json.loads(re.search(r"\{.*\}", m.get("content") or "", re.S)[0])
        values = checked({k: v for k, v in answer["values"].items() if k in BY_KEY})
    except (TypeError, ValueError, KeyError, AttributeError):
        raise ValueError("jawaban modelnya tidak terbaca. Coba sekali lagi") from None
    return {"values": values, "why": str(answer.get("why") or "")[:200], "cost": u.get("rupiah")}


def post(path: str, j: dict) -> dict | None:
    """Answer a POST under /api/styles."""
    if path == "/save":
        return save(j)
    if path == "/delete":
        return delete(j.get("id"))
    if path == "/default":
        _load(j.get("id"))
        _choose(j["id"])
        return {"default": j["id"]}
    if path == "/suggest":
        return suggest(j)
    return None
