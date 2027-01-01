"""Character cards: checker, writer, and the sheet of angles and expressions (SPEC-004)."""
import json
import re
import subprocess

from .environment import ROOT, require
from .suggest import choices

HEX = re.compile(r"#[0-9a-fA-F]{6}")
# part -> (required, {field: (min, max) | list | "warna" | "teks"})
SCHEMA = {
    "": (True, {"nama": "teks", "peran": "teks", "sifat": "teks", "cara_bicara": "teks"}),
    "warna": (True, {"kulit": "warna", "garisKulit": "warna", "rambut": "warna"}),
    "kepala": (True, {"jari": (0.22, 0.36), "lebar": (0.8, 1.25), "tinggi": (0.8, 1.25)}),
    "kepala.rambut": (True, {"tebal": (0, 0.3)}),
    "wajah.mata": (True, {"jarak": (13, 30), "lintang": (-12, 16), "ukuran": (0.05, 0.16)}),
    "wajah.alis": (True, {"tinggi": (9, 26), "panjang": (0.07, 0.24), "tebal": (0.02, 0.12), "lengkung": (-0.04, 0.12)}),
    "wajah.hidung": (False, {"lintang": (-20, 4), "maju": (0.02, 0.24), "lebar": (0.02, 0.14)}),
    "wajah.mulut": (True, {"lintang": (-42, -16), "lebar": (0.08, 0.28)}),
    "wajah.kumis": (False, {"lebar": (0.1, 0.5), "tebal": (0.03, 0.16)}),
    "wajah.kacamata": (False, {"ukuran": (0.14, 0.34), "warna": "warna", "bentuk": ["bulat", "kotak"]}),
    "badan": (True, {"kaki": (0.3, 0.9), "tinggi": (0.3, 0.72), "lebar": (0.26, 0.74), "tebal": (0.5, 1.1), "bahu": (0.6, 1.1), "pinggul": (0.7, 1.4), "lengan": (0.18, 0.36), "tebalLengan": (0.04, 0.13), "tebalKaki": (0.05, 0.14)}),
    "pakaian.atas": (True, {"jenis": ["kaus", "kemeja", "batik", "jaket", "jas", "gamis"], "warna": "warna", "lengan": ["pendek", "panjang"]}),
    "pakaian.bawah": (True, {"jenis": ["celana", "rok", "sarung", "gamis"], "warna": "warna"}),
    "gerak": (True, {"cepat": (0.5, 1.7), "lentur": (0, 0.7), "ancang": (0, 0.2), "berat": (0, 1), "gelisah": (0, 1), "bungkuk": (-0.05, 0.25)}),
}
# optional traits: may be absent, but must be right when present
CHOICES = {
    "wajah.mata.bulu": (0.4, 1.6), "wajah.rona": (0, 1), "wajah.mulut.warna": "warna",
    "kepala.anting.jenis": ["butir", "cincin"], "kepala.anting.warna": "warna", "kepala.anting.ukuran": (0.05, 0.16),
}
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
    if b == "warna" and not HEX.fullmatch(str(v)):
        return f'{where}: "{v}" bukan warna. Tulis seperti "#dca06e"'


def check(k: dict) -> list[str]:
    g = [x for where, b in CHOICES.items() if (v := _get(k, where)) is not None and (x := _score(where, v, b))]
    if _get(k, "kepala.anting") and not _get(k, "kepala.anting.warna"):
        g.append("kepala.anting.warna: belum diisi")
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
    r = _get(k, "kepala.rambut") or {}
    if not (r.get("garis") or r.get("kerudung") or r.get("botak")):
        g.append('kepala.rambut: isi "garis" ([[bujur, lintang], ...]; lintang 30 = dahi, -40 = tengkuk), "kerudung", atau "botak": true')
    for i, q in enumerate(r.get("garis") or []):
        if not (isinstance(q, list) and len(q) == 2 and -180 <= q[0] <= 180 and -80 <= q[1] <= 89):
            g.append(f"kepala.rambut.garis[{i}]: tulis [bujur -180..180, lintang -80..89]")
    for i, q in enumerate(r.get("gumpal") or []):
        if q.get("bentuk", "bulat") not in SHAPES:
            g.append(f'kepala.rambut.gumpal[{i}].bentuk: "{q.get("bentuk")}" tidak ada. {choices(q.get("bentuk"), SHAPES)}')
        if not 0.05 <= q.get("ukuran", 0) <= 0.7:
            g.append(f"kepala.rambut.gumpal[{i}].ukuran: isi 0.05 sampai 0.7")
    return g


def save(k: dict) -> dict:
    g = check(k)
    f = ROOT / "characters" / f"{k.get('id')}.json"
    if not g and f.is_file() and (json.loads(f.read_text("utf8")).get("disetujui") or json.loads(f.read_text("utf8")).get("bawaan")):
        n, v = k["id"].split("@")
        g.append(f"{k['id']} adalah tokoh bersama dan dipakai video lain. Simpan perubahan sebagai {n}@{int(v) + 1}")
    if g:
        raise CharacterError("Kartu belum bisa dipakai:\n- " + "\n- ".join(g[:10]))
    k.pop("disetujui", None)  # only the owner approves
    f.write_text(json.dumps(k, ensure_ascii=False, indent=1), "utf8")
    return {"tokoh": k["id"], "lembar": sheet(k["id"])}


def approve(id_: str) -> dict:
    f = ROOT / "characters" / f"{id_}.json"
    k = json.loads(f.read_text("utf8"))
    k["disetujui"] = True
    f.write_text(json.dumps(k, ensure_ascii=False, indent=1), "utf8")
    return {"tokoh": id_, "disetujui": True}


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
    hair = {"tebal": u(0.04, 0.12), "garis": [[-180, -36], [-112, -32], [-84, -8], [-68, 14], [-46, d], [0, u(26, 50)], [46, d], [68, 14], [84, -8], [112, -32]]}
    style = r.choice(["biasa", "kerudung", "kuncir", "sanggul", "peci"])
    cloth = ["#7d8a72", "#a8745c", "#5f7488", "#b59a6a", "#8a6a7c", "#6f8f8a"]
    head = {"jari": u(0.27, 0.31), "lebar": u(0.9, 1.1), "tinggi": u(0.92, 1.08), "rambut": hair}
    if style == "kerudung":
        head["rambut"] = {"tebal": 0.12, "kerudung": {"lebar": 56, "tinggi": 46, "lintang": -3}, "panjang": {"panjang": 1.3, "lebar": 0.9}, "gumpal": []}
    elif style in ("kuncir", "sanggul"):
        hair["gumpal"] = [{"bentuk": "ekor" if style == "kuncir" else "bulat", "bujur": 180, "lintang": 40, "ukuran": 0.34, "panjang": 1.0}]
    elif style == "peci":
        head["topi"] = {"jenis": "peci", "lintang": 36, "tinggi": 0.4, "warna": "#2b2326"}
    t = u(0.82, 1.1)
    k = {"id": f"figuran{number}@1", "nama": f"Figuran {number}", "peran": "figuran", "sifat": "biasa", "cara_bicara": "singkat",
         "warna": {"kulit": skin, "garisKulit": edge, "rambut": r.choice(cloth) if style == "kerudung" else r.choice(["#2f2430", "#43291f", "#6b6460"])}, "kepala": head,
         "wajah": {"mata": {"jarak": u(17, 23), "lintang": u(-3, 5), "ukuran": u(0.065, 0.09)}, "alis": {"tinggi": u(13, 18), "panjang": u(0.1, 0.15), "tebal": u(0.035, 0.07), "lengkung": u(0, 0.06)}, "hidung": {"lintang": -9, "maju": u(0.04, 0.12), "lebar": u(0.04, 0.09)}, "mulut": {"lintang": u(-31, -26), "lebar": u(0.12, 0.17)}},
         "badan": {"kaki": round(0.58 * t, 3), "tinggi": round(0.5 * t, 3), "lebar": u(0.36, 0.56), "tebal": u(0.74, 0.96), "bahu": u(0.84, 0.95), "pinggul": u(0.92, 1.12), "lengan": round(0.27 * t, 3), "tebalLengan": u(0.066, 0.088), "tebalKaki": u(0.075, 0.095)},
         "pakaian": {"atas": {"jenis": r.choice(["kaus", "kemeja", "jaket"]), "warna": r.choice(cloth), "dalam": "#e9e2cf", "lengan": "panjang" if style == "kerudung" else r.choice(["pendek", "panjang"])}, "bawah": {"jenis": "celana", "warna": r.choice(["#4c5563", "#5a4a42", "#3f4a44"])}, "sepatu": "#4a3b36"},
         "gerak": {"cepat": u(0.8, 1.15), "lentur": u(0.1, 0.35), "ancang": 0.06, "berat": u(0.3, 0.8), "gelisah": u(0.1, 0.5), "bungkuk": u(0, 0.06)}, "suara": {"dalang": r.choice(["M3", "M5", "F4", "F5"])}}
    g = check(k)
    if g:
        raise CharacterError("; ".join(g))
    return k
