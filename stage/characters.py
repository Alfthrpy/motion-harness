"""Character cards: checker, writer, and the sheet of angles and expressions (SPEC-004)."""
import json
import re
import subprocess

from .environment import ROOT, require
from .suggest import choices

HEX = re.compile(r"#[0-9a-fA-F]{6}")
# part -> (required, {field: (min, max) | list | "warna" | "teks"})
SCHEMA = {
    "": (True, {"name": "text", "role": "text", "traits": "text", "speaking_style": "text"}),
    "color": (True, {"skin": "color", "skin_line": "color", "hair": "color"}),
    "head": (True, {"radius": (0.22, 0.36), "width": (0.8, 1.25), "height": (0.8, 1.25)}),
    "head.hair": (True, {"thickness": (0, 0.3)}),
    "face.eyes": (True, {"distance_apart": (13, 30), "latitude": (-12, 16), "size": (0.05, 0.24)}),
    "face.brows": (True, {"height": (9, 26), "length": (0.07, 0.24), "thickness": (0.02, 0.12), "curve": (-0.04, 0.12)}),
    "face.nose": (False, {"latitude": (-20, 4), "forward": (0.02, 0.4), "width": (0.02, 0.2)}),
    "face.mouth": (True, {"latitude": (-42, -16), "width": (0.08, 0.28)}),
    "face.mustache": (False, {"width": (0.1, 0.5), "thickness": (0.03, 0.16)}),
    "face.glasses": (False, {"size": (0.14, 0.34), "color": "color", "shape": ["bulat", "kotak"]}),
    "body": (True, {"legs": (0.3, 0.9), "height": (0.3, 0.72), "width": (0.26, 0.74), "thickness": (0.5, 1.1), "shoulder": (0.6, 1.1), "hips": (0.7, 1.4), "arm": (0.18, 0.36), "arm_thickness": (0.04, 0.13), "leg_thickness": (0.05, 0.14)}),
    "clothes.top": (True, {"kind": ["kaus", "kemeja", "batik", "jaket", "jas", "gamis", "hoodie", "rompi", "singlet", "overall", "tanpa"], "color": "color", "arm": ["pendek", "panjang"]}),
    "clothes.bottom": (True, {"kind": ["celana", "celana_pendek", "rok", "sarung", "gamis", "tanpa"], "color": "color"}),
    "motion": (True, {"speed": (0.5, 1.7), "bounce": (0, 0.7), "windup": (0, 0.2), "weight": (0, 1), "restless": (0, 1), "stoop": (-0.05, 0.25)}),
}
# optional traits: may be absent, but must be right when present
CHOICES = {
    "face.eyes.lashes": (0.4, 1.6), "face.blush": (0, 1), "face.mouth.color": "color",
    "head.earrings.kind": ["butir", "cincin"], "head.earrings.color": "color", "head.earrings.size": (0.05, 0.16),
    # shapes that make one person look unlike another (SPEC-021); a card without them is a plain oval head
    "head.shape.square": (0, 1), "head.shape.taper": (-0.35, 0.35), "head.shape.point": (0, 0.6), "head.shape.chin": (0, 0.5),
    "head.top_ears.kind": ["cat", "round", "long", "floppy", "horn", "antenna"], "head.top_ears.size": (0.2, 0.8), "head.top_ears.color": "color", "head.top_ears.inner": "color",
    "head.patch.latitude": (-50, 30), "head.patch.width": (15, 80), "head.patch.height": (10, 60), "head.patch.color": "color",
    "head.hat.kind": ["topi", "peci", "caping", "bucket", "beanie", "helmet", "chef", "crown", "bow"], "head.hat.color": "color", "head.hat.brim": "color", "head.hat.latitude": (20, 60), "head.hat.height": (0.15, 0.8),
    "face.eyes.kind": ["dot", "white", "tall", "line", "square"], "face.eyes.color": "color", "face.eyes.pupil": ["slit"], "face.eyes.count": (1, 2),
    "face.nose.kind": ["button", "round", "snout", "beak"], "face.nose.color": "color", "face.nose.snout_color": "color", "face.nose.snout_width": (0.15, 0.6), "face.nose.snout_height": (0.1, 0.45),
    "face.beard.kind": ["full", "goatee"], "face.beard.size": (0.05, 0.4), "face.beard.color": "color",
    "body.belly": (0, 0.5), "body.box": (0, 1), "body.hand": ["mitten", "claw"], "body.foot": (0.7, 2), "body.patch": "color",
    "body.tail.kind": ["thin", "bushy", "short", "flat"], "body.tail.length": (0.2, 0.8), "body.tail.thickness": (0.03, 0.12), "body.tail.color": "color", "body.tail.tip": "color",
    "clothes.top.pattern": ["garis", "batik", "kotak", "polkadot", "zigzag"], "clothes.top.color2": "color", "clothes.top.color3": "color", "clothes.top.inner": "color", "clothes.feet": ["boot", "bare"], "color.feet": "color",
}
TOGETHER = {"head.top_ears": "kind", "head.patch": "color", "head.hat": "color", "face.beard": "kind", "body.tail": "kind", "face.nose.snout_color": "", "clothes.top.pattern": ""}  # a part that is present needs this field
MARKS = ("stripe", "freckles", "spot")
SHAPES = ("duri", "ekor", "bulat")


class CharacterError(ValueError):
    pass


def _get(k, path):
    for b in filter(None, path.split(".")):
        k = k.get(b) if isinstance(k, dict) else None
    return k


def _score(where, v, b):
    if isinstance(b, tuple) and (isinstance(v, bool) or not isinstance(v, (int, float)) or not b[0] <= v <= b[1]):
        return f"{where}: {v} di luar batas {b[0]} sampai {b[1]}"
    if isinstance(b, list) and v not in b:
        return f'{where}: "{v}" tidak ada. {choices(v, b)}'
    if b == "color" and not HEX.fullmatch(str(v)):
        return f'{where}: "{v}" bukan warna. Tulis seperti "#dca06e"'


def check(k: dict) -> list[str]:
    g = [x for where, b in CHOICES.items() if (v := _get(k, where)) is not None and (x := _score(where, v, b))]
    if _get(k, "head.earrings") and not _get(k, "head.earrings.color"):
        g.append("head.earrings.color: belum diisi")
    for where, field in TOGETHER.items():
        part = _get(k, where)
        if field and part is not None and not (isinstance(part, dict) and part.get(field) is not None):
            g.append(f"{where}.{field}: belum diisi")
    if (hat := _get(k, "head.hat")) and isinstance(hat, dict):
        g += [f"head.hat.{n}: belum diisi" for n in ("kind", "latitude", "height") if hat.get(n) is None]
    if (patch := _get(k, "head.patch")) and isinstance(patch, dict):
        g += [f"head.patch.{n}: belum diisi" for n in ("latitude", "width", "height") if patch.get(n) is None]
    if _get(k, "clothes.top.pattern") and not _get(k, "clothes.top.color2"):
        g.append("clothes.top.color2: belum diisi, padahal ada pattern")
    for i, m in enumerate(_get(k, "head.marks") or []):
        if not isinstance(m, dict) or m.get("kind") not in MARKS or not HEX.fullmatch(str(m.get("color", ""))) or not all(isinstance(m.get(n), (int, float)) for n in ("longitude", "latitude", "size")) or not 0.02 <= m["size"] <= 0.5:
            g.append(f'head.marks[{i}]: tulis {{"kind": {"/".join(MARKS)}, "longitude", "latitude", "size": 0.02..0.5, "color": "#rrggbb"}}')
    if not re.fullmatch(r"[a-z][a-z0-9_]*@\d+", str(k.get("id", ""))):
        g.append(f'id: "{k.get("id")}" harus seperti "pak_budi@1"')
    for path, (required, fields) in SCHEMA.items():
        d = _get(k, path) if path else k
        if d is None:
            if required:
                g.append(f"{path}: belum ada. Isi: {', '.join(fields)}")
            continue
        if not isinstance(d, dict):
            g.append(f"{path}: harus berupa objek")
            continue
        for n, b in fields.items():
            where, v = f"{path}.{n}".lstrip("."), d.get(n)
            if v is None:
                g.append(f"{where}: belum diisi" + (f" ({b[0]} sampai {b[1]})" if isinstance(b, tuple) else f". Pilih: {', '.join(b)}" if isinstance(b, list) else ""))
            elif x := _score(where, v, b):
                g.append(x)
    r = _get(k, "head.hair") or {}
    if not (r.get("line") or r.get("headscarf") or r.get("botak")):
        g.append('head.hair: isi "line" ([[bujur, lintang], ...]; lintang 30 = dahi, -40 = tengkuk), "headscarf", atau "botak": true')
    for i, q in enumerate(r.get("line") or []):
        if not (isinstance(q, list) and len(q) == 2 and -180 <= q[0] <= 180 and -80 <= q[1] <= 89):
            g.append(f"head.hair.line[{i}]: tulis [bujur -180..180, lintang -80..89]")
    for i, q in enumerate(r.get("clumps") or []):
        if q.get("shape", "bulat") not in SHAPES:
            g.append(f'head.hair.clumps[{i}].shape: "{q.get("shape")}" tidak ada. {choices(q.get("shape"), SHAPES)}')
        if not 0.05 <= q.get("size", 0) <= 0.7:
            g.append(f"head.hair.clumps[{i}].size: isi 0.05 sampai 0.7")
    return g


def save(k: dict) -> dict:
    g = check(k)
    f = ROOT / "characters" / f"{k.get('id')}.json"
    if not g and f.is_file() and (json.loads(f.read_text("utf8")).get("approved_at") or json.loads(f.read_text("utf8")).get("accessories")):
        n, v = k["id"].split("@")
        g.append(f"{k['id']} adalah tokoh bersama dan dipakai video lain. Simpan perubahan sebagai {n}@{int(v) + 1}")
    if g:
        raise CharacterError("Kartu belum bisa dipakai:\n- " + "\n- ".join(g[:10]))
    k.pop("approved_at", None)  # only the owner approves
    f.write_text(json.dumps(k, ensure_ascii=False, indent=1), "utf8")
    return {"character": k["id"], "sheet": sheet(k["id"])}


def approve(id_: str) -> dict:
    f = ROOT / "characters" / f"{id_}.json"
    k = json.loads(f.read_text("utf8"))
    k["approved_at"] = True
    f.write_text(json.dumps(k, ensure_ascii=False, indent=1), "utf8")
    return {"character": id_, "approved_at": True}


def sheet(*ids: str) -> str:
    """One image: eight angles and every expression. Several ids = a silhouette comparison row."""
    output = ROOT / "out/characters" / f"{'_'.join(ids)[:80]}.png"
    output.parent.mkdir(parents=True, exist_ok=True)
    h = 1220 if len(ids) == 1 else 850
    p = subprocess.run([require("node"), str(ROOT / "tools/snapshot.mjs"), f"engine/sheet.html?id={','.join(ids)}", str(output), "1600", str(h)], capture_output=True, text=True, cwd=ROOT, timeout=90)
    if "GALAT" in p.stdout or p.returncode:
        raise CharacterError((p.stdout or p.stderr).strip().splitlines()[0])
    return str(output)


def extra_character(number: int) -> dict:
    """A consistent background person: the same number always gives the same person, plainer than the main characters."""
    from random import Random
    r = Random(f"figuran/{number}")
    u = lambda a, b: round(r.uniform(a, b), 3)
    skin, edge = r.choice([("#dca06e", "#8a4f35"), ("#c58e66", "#7a4a32"), ("#b97a4e", "#6e3d27"), ("#e8b48a", "#9a5d40"), ("#9a6142", "#5c3322")])
    d = u(18, 48)
    hair = {"thickness": u(0.04, 0.12), "line": [[-180, -36], [-112, -32], [-84, -8], [-68, 14], [-46, d], [0, u(26, 50)], [46, d], [68, 14], [84, -8], [112, -32]]}
    style = r.choice(["biasa", "kerudung", "kuncir", "sanggul", "peci"])
    cloth = ["#7d8a72", "#a8745c", "#5f7488", "#b59a6a", "#8a6a7c", "#6f8f8a"]
    head = {"radius": u(0.27, 0.31), "width": u(0.9, 1.1), "height": u(0.92, 1.08), "hair": hair}
    if style == "kerudung":
        head["hair"] = {"thickness": 0.12, "headscarf": {"width": 56, "height": 46, "latitude": -3}, "length": {"length": 1.3, "width": 0.9}, "clumps": []}
    elif style in ("kuncir", "sanggul"):
        hair["clumps"] = [{"shape": "ekor" if style == "kuncir" else "bulat", "longitude": 180, "latitude": 40, "size": 0.34, "length": 1.0}]
    elif style == "peci":
        head["hat"] = {"kind": "peci", "latitude": 36, "height": 0.4, "color": "#2b2326"}
    t = u(0.82, 1.1)
    k = {"id": f"figuran{number}@1", "name": f"Figuran {number}", "role": "extra", "traits": "biasa", "speaking_style": "singkat",
         "color": {"skin": skin, "skin_line": edge, "hair": r.choice(cloth) if style == "kerudung" else r.choice(["#2f2430", "#43291f", "#6b6460"])}, "head": head,
         "face": {"eyes": {"distance_apart": u(17, 23), "latitude": u(-3, 5), "size": u(0.065, 0.09)}, "brows": {"height": u(13, 18), "length": u(0.1, 0.15), "thickness": u(0.035, 0.07), "curve": u(0, 0.06)}, "nose": {"latitude": -9, "forward": u(0.04, 0.12), "width": u(0.04, 0.09)}, "mouth": {"latitude": u(-31, -26), "width": u(0.12, 0.17)}},
         "body": {"legs": round(0.58 * t, 3), "height": round(0.5 * t, 3), "width": u(0.36, 0.56), "thickness": u(0.74, 0.96), "shoulder": u(0.84, 0.95), "hips": u(0.92, 1.12), "arm": round(0.27 * t, 3), "arm_thickness": u(0.066, 0.088), "leg_thickness": u(0.075, 0.095)},
         "clothes": {"top": {"kind": r.choice(["kaus", "kemeja", "jaket"]), "color": r.choice(cloth), "inner": "#e9e2cf", "arm": "panjang" if style == "kerudung" else r.choice(["pendek", "panjang"])}, "bottom": {"kind": "celana", "color": r.choice(["#4c5563", "#5a4a42", "#3f4a44"])}, "shoes": "#4a3b36"},
         "motion": {"speed": u(0.8, 1.15), "bounce": u(0.1, 0.35), "windup": 0.06, "weight": u(0.3, 0.8), "restless": u(0.1, 0.5), "stoop": u(0, 0.06)}, "voice": {"dalang": r.choice(["M3", "M5", "F4", "F5"])}}
    g = check(k)
    if g:
        raise CharacterError("; ".join(g))
    return k
