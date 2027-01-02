"""Assemble a character card from a short description and a seed (SPEC-021).

A model decides who somebody is; this file decides how the card is drawn, so a cheap model cannot break it and two worlds never
start from the same people. The same description and seed always give the same card. `dna` holds what one world shares: body
proportions, kind of eyes and nose, and colours.
"""
import colorsys
import math
from random import Random

SPECIES = {
    "manusia": "orang biasa", "kucing": "", "anjing": "", "rubah": "", "serigala": "", "kelinci": "", "beruang": "", "panda": "", "monyet": "", "tikus": "", "sapi": "", "kambing": "", "babi": "",
    "bebek": "", "ayam": "", "burung": "", "katak": "", "buaya": "", "robot": "", "monster": "makhluk khayalan", "alien": "", "benda": "benda hidup berkepala kotak, misalnya ember atau lemari", "sayur": "sayur atau buah hidup",
}
BUILDS = {"biasa": {}, "kurus": {"width": 0.8, "limb": 0.85, "legs": 1.12}, "gempal": {"width": 1.3, "belly": 0.3, "limb": 1.15, "legs": 0.85}, "tinggi": {"legs": 1.3, "height": 1.08}, "mungil": {"legs": 0.68, "height": 0.85, "width": 0.9, "head": 1.06}, "kekar": {"width": 1.28, "box": 0.45, "limb": 1.3}}
OUTFITS = {
    "santai": [("kaus", "pendek"), ("hoodie", "panjang"), ("singlet", "pendek")], "kantor": [("kemeja", "panjang"), ("jas", "panjang"), ("kemeja", "pendek")], "kerja": [("overall", "pendek"), ("rompi", "pendek"), ("overall", "panjang")],
    "warung": [("kaus", "pendek"), ("kemeja", "pendek")], "tradisional": [("batik", "panjang"), ("batik", "pendek")], "rapi": [("jas", "panjang"), ("batik", "panjang")], "jalanan": [("jaket", "panjang"), ("hoodie", "panjang")], "gamis": [("gamis", "panjang")], "tanpa": [("tanpa", "panjang")],
}
HATS = ("caping", "bucket", "beanie", "helmet", "chef", "crown", "bow", "topi", "peci")
EXTRAS = ("kacamata", "kumis", "jenggot", "kerudung", "anting", "celemek", "dasi", "kartu", "botak")
AGES = ("anak", "muda", "dewasa", "tua")
LOOKS = ("perempuan", "laki-laki", "netral")
FIELDS = {"species": list(SPECIES), "build": list(BUILDS), "outfit": list(OUTFITS), "age": list(AGES), "gender": list(LOOKS), "hat": ["", *HATS], "extras": list(EXTRAS)}

def fields_text() -> str:
    """The choices of a brief, for a prompt."""
    return "; ".join(f"{k}: " + "/".join(x or "kosong" for x in v) for k, v in FIELDS.items())


SKIN = [("#f0c8a0", "#a4684a"), ("#e8b48a", "#9a5d40"), ("#dca06e", "#8a4f35"), ("#c58e66", "#7a4a32"), ("#b97a4e", "#6e3d27"), ("#9a6142", "#5c3322"), ("#7d4b33", "#452418")]
HAIR = ["#1e1a22", "#2f2430", "#3b2a26", "#4a3226", "#5a2e22", "#26303d"]
FUR = {
    "kucing": ["#e8964a", "#8d8f98", "#3a3540", "#efe3d0", "#a97850", "#d9b98c"], "anjing": ["#c98f58", "#e9d5b3", "#6f4b38", "#f1ece2", "#a8683c"], "rubah": ["#e0712f", "#d65a2a", "#b8693f"], "serigala": ["#77808c", "#5b6472", "#a59a90"],
    "kelinci": ["#f3ece6", "#cbb29a", "#9da3ad", "#e8c9c6"], "beruang": ["#8a5a3a", "#5d4030", "#c39a6b", "#eef0f2"], "panda": ["#f5f3ee"], "monyet": ["#7a4e33", "#5a3b2c", "#a6754a"], "tikus": ["#a3a3ad", "#8c7a70", "#d9d4d0"],
    "sapi": ["#f4efe6", "#b5764a", "#4b3a36"], "kambing": ["#efe6d6", "#9c7b5b", "#57504d"], "babi": ["#f2aab0", "#e8959c", "#d98f7c"], "bebek": ["#f7d64a", "#f6f3ea", "#7ea06a"], "ayam": ["#f4ede0", "#c9683a", "#7a3b2a"], "burung": ["#4a8fc2", "#d9534a", "#57a773", "#6c5a9a"],
    "katak": ["#7cb65c", "#4f9a6a", "#b3c257"], "buaya": ["#5f8f54", "#7c8f4a", "#3f7a68"],
}


# ------------------------------------------------------------- colour
def colour(h: float, s: float, v: float) -> str:
    return "#" + "".join(f"{round(255 * x):02x}" for x in colorsys.hsv_to_rgb(h % 1, max(0, min(1, s)), max(0, min(1, v))))


def _hsv(c: str) -> tuple:
    return colorsys.rgb_to_hsv(*(int(c[i:i + 2], 16) / 255 for i in (1, 3, 5)))


def darker(c: str, k: float = 0.55) -> str:
    h, s, v = _hsv(c)
    return colour(h, min(1, s * 1.1 + 0.05), v * k)


def lighter(c: str, k: float = 0.6) -> str:
    h, s, v = _hsv(c)
    return colour(h, s * (1 - k), v + (1 - v) * k)


def light(c: str) -> float:
    return sum(w * int(c[i:i + 2], 16) / 255 for w, i in ((0.2126, 1), (0.7152, 3), (0.0722, 5)))


# ------------------------------------------------------------- what one world shares
def dna(seed: str, colors=()) -> dict:
    """The house style of one world. Every part is drawn separately, so worlds differ in several ways at once."""
    r = Random(f"dna/{seed}")
    u = lambda a, b: round(r.uniform(a, b), 3)  # noqa: E731
    base, scheme = r.random(), r.choice([(0, 0.08, 0.5, 0.58), (0, 0.33, 0.67, 0.5), (0, 0.5, 0.05, 0.55), (0, 0.42, 0.58, 0.08), (0, 0.25, 0.5, 0.75)])
    sat, val = r.choice([(0.42, 0.82), (0.62, 0.78), (0.72, 0.9), (0.34, 0.66), (0.55, 0.6)])
    palette = [colour(base + d + u(-0.015, 0.015), sat * u(0.82, 1.15), val * u(0.8, 1.12)) for d in scheme]
    palette += [colour(base + 0.1, sat * 0.18, 0.95), colour(base + scheme[2], sat * 0.9, 0.3)]
    palette = list(colors) or palette  # the owner asked for a mood; the drawn colours step aside
    body = r.choice([  # proportions: head, legs, trunk, width, limb thickness
        {"head": 1.16, "legs": 0.58, "height": 0.84, "width": 1.0, "limb": 1.08}, {"head": 0.86, "legs": 1.3, "height": 1.02, "width": 0.8, "limb": 0.72}, {"head": 1.0, "legs": 1.0, "height": 1.0, "width": 1.0, "limb": 1.0},
        {"head": 0.94, "legs": 0.72, "height": 1.2, "width": 1.14, "limb": 1.25}, {"head": 1.1, "legs": 0.92, "height": 0.76, "width": 0.84, "limb": 0.68}])
    D = {
        "seed": seed, "palette": palette, "body": body, "eyes": r.choice(["dot", "dot", "white", "tall", "tall"]), "eye_size": u(0.85, 1.25), "eye_apart": u(0.85, 1.2), "nose": r.choice(["line", "button", "round", "none"]),
        "square": r.choice([0, 0, u(0.1, 0.3), u(0.35, 0.7)]), "mouth": u(0.8, 1.35), "brow": u(0.6, 1.5), "hands": r.choice(["", "", "mitten"]), "shine": r.random() < 0.5,
        "line": {"thickness": u(0.045, 0.145), "color": r.choice(["#2b1f22", "#111111", colour(base + 0.5, 0.6, 0.22), colour(base, 0.6, 0.24)])},
        "shade": r.choice(["rgba(96,34,70,0.20)", "rgba(20,30,70,0.18)", "rgba(0,0,0,0)", "rgba(70,40,10,0.24)", "rgba(20,20,20,0.34)"]),
        "finish": r.choice([{}, {}, {"print": u(0.25, 0.6)}, {"fiber": u(0.12, 0.3)}, {"grain": u(0.03, 0.07), "vignette": u(0.15, 0.35)}]),
        "grade": {"paint": u(0.35, 0.9), "paint_color": colour(base + r.choice([0, 0.5, 0.33]), u(0.05, 0.24), 0.93), "neutral": u(0.3, 1), "warmth": u(-0.18, 0.14), "saturation": u(0.78, 1.3), "contrast": u(0.94, 1.16)},
    }
    if colors:  # asked-for colours must arrive as they are: no tint, no print
        D |= {"finish": {"vignette": 0.15}, "grade": {"paint": 0.3, "paint_color": colors[-2], "neutral": 1, "warmth": 0, "saturation": 1, "contrast": 1.04}}
    return D


PLAIN = {"palette": ["#e4572e", "#f2a541", "#1f7a6b", "#33658a", "#f4efe4", "#3a3045"], "body": {"head": 1, "legs": 1, "height": 1, "width": 1, "limb": 1}, "eyes": "dot", "eye_size": 1, "eye_apart": 1, "nose": "line", "square": 0, "mouth": 1, "brow": 1, "hands": "", "shine": True}


# ------------------------------------------------------------- one card
def _hair(r: Random, age: str, gender: str) -> dict:
    """Hairline, fringe, and clumps; returns head.hair."""
    u = lambda a, b: round(r.uniform(a, b), 2)  # noqa: E731
    fringe = r.choice(["rata", "belah", "miring", "tinggi", "poni"] if age != "tua" else ["tinggi", "belah", "miring"])
    mid = {"rata": [(-45, 34), (0, 38), (45, 34)], "belah": [(-50, 26), (-22, 32), (0, 56), (22, 32), (50, 26)], "miring": [(-50, 24), (-10, 46), (16, 30), (46, 22)], "tinggi": [(-48, 50), (0, 62), (48, 50)], "poni": [(-52, 16), (-20, 20), (0, 18), (20, 21), (52, 16)]}[fringe]
    sides = u(-4, 14)
    line = [[-180, u(-46, -30)], [-112, -34], [-84, -14], [-68, sides], *([a, b + round(r.uniform(-3, 3))] for a, b in mid), [68, sides], [84, -14], [112, -34]]
    h = {"thickness": u(0.05, 0.16), "line": line}
    top = lambda n, **k: [{"longitude": round(-50 + 100 * i / max(1, n - 1) + r.uniform(-8, 8)), "latitude": round(r.uniform(68, 84)), **k} for i in range(n)]  # noqa: E731
    wear = r.choice(["panjang", "kuncir", "dua_kuncir", "sanggul", "bob", "keriting"] if gender == "perempuan" else ["polos", "duri", "jambul", "keriting", "duri", "polos", "gondrong"] if gender == "laki-laki" else ["polos", "bob", "duri", "keriting", "kuncir"])
    if wear == "panjang":
        h["length"] = {"length": u(1.2, 2.1), "width": u(0.86, 1.04)}
    elif wear in ("bob", "gondrong"):
        h["length"] = {"length": u(0.75, 1.05), "width": u(1.0, 1.16)}
    elif wear == "kuncir":
        h["clumps"] = [{"shape": "ekor", "longitude": 180, "latitude": round(r.uniform(25, 60)), "size": u(0.26, 0.4), "length": u(0.9, 1.5)}]
    elif wear == "dua_kuncir":
        h["clumps"] = [{"shape": "ekor", "longitude": s * 105, "latitude": 28, "size": u(0.22, 0.32), "length": u(0.7, 1.2)} for s in (-1, 1)]
    elif wear == "sanggul":
        h["clumps"] = [{"shape": "bulat", "longitude": 180, "latitude": round(r.uniform(30, 75)), "size": u(0.3, 0.48)}]
    elif wear == "keriting":
        h["thickness"] = 0.14
        h["clumps"] = [{"shape": "bulat", "longitude": a, "latitude": b, "size": u(0.24, 0.36)} for a, b in ((-150, 30), (150, 30), (-95, 38), (95, 38), (-60, 58), (60, 58), (0, 74), (180, 50))]
    elif wear == "duri":
        h["clumps"] = top(r.choice([3, 4, 5]), shape="duri", size=u(0.16, 0.3), lean=u(-1, 1))
    elif wear == "jambul":
        h["clumps"] = [{"shape": "duri", "longitude": 0, "latitude": 70, "size": u(0.3, 0.42), "lean": u(-1, 1)}, {"shape": "duri", "longitude": 25, "latitude": 76, "size": 0.26, "lean": u(-1, 1)}]
    return h


def grow(brief: dict, seed: str, D: dict | None = None) -> dict:
    """A complete card without id, name, or personality. Unknown words in the brief fall back to a plain choice."""
    D = {**PLAIN, **(D or {})}
    r = Random(f"cast/{seed}")
    u = lambda a, b: round(r.uniform(a, b), 3)  # noqa: E731
    pick = lambda k, options, other: brief.get(k) if brief.get(k) in options else other  # noqa: E731
    who, build, age, gender = pick("species", SPECIES, "manusia"), BUILDS[pick("build", BUILDS, r.choice(list(BUILDS)))], pick("age", AGES, "dewasa"), pick("gender", LOOKS, "netral")
    extras, hat = [x for x in brief.get("extras") or [] if x in EXTRAS], pick("hat", HATS, "")
    human, P, B = who == "manusia", D["palette"], D["body"]
    young = {"anak": {"legs": 0.66, "height": 0.8, "head": 1.02}, "tua": {"legs": 0.9, "height": 0.95}}.get(age, {})
    k = lambda n: B.get(n, 1) * build.get(n, 1) * young.get(n, 1)  # noqa: E731
    fit = lambda v, a, b: round(max(a, min(b, v)), 3)  # noqa: E731
    radius = fit(0.295 * k("head") * u(0.95, 1.05), 0.22, 0.36)
    body = {"legs": fit(0.58 * k("legs") * u(0.92, 1.08), 0.3, 0.9), "height": fit(0.5 * k("height") * u(0.94, 1.06), 0.3, 0.72), "width": fit(0.4 * k("width") * u(0.93, 1.07), 0.26, 0.74), "thickness": u(0.72, 0.92), "shoulder": fit((0.84 if gender == "perempuan" else 0.94) * u(0.94, 1.06), 0.6, 1.1),
            "hips": fit((1.1 if gender == "perempuan" else 0.94) * u(0.95, 1.06), 0.7, 1.4), "arm_thickness": fit(0.07 * k("limb"), 0.04, 0.13), "leg_thickness": fit(0.084 * k("limb"), 0.05, 0.14)}
    body["arm"] = fit(0.16 + body["height"] * 0.22 * u(0.95, 1.1), 0.18, 0.36)
    for n in ("belly", "box"):
        if build.get(n):
            body[n] = fit(build[n] * u(0.8, 1.2), 0, 1 if n == "box" else 0.5)
    if D["hands"]:
        body["hand"] = D["hands"]
    shape = {"square": fit(D["square"] * u(0.7, 1.3), 0, 1), **r.choice([{}, {"taper": u(-0.2, -0.08)}, {"taper": u(0.06, 0.18)}, {"chin": u(0.15, 0.45)}, {"point": u(0.1, 0.25)}])}
    skin, edge = r.choice(SKIN)
    hair_colour = r.choice(HAIR) if age != "tua" else r.choice(["#c9c5c3", "#9a9699", "#e6e1db"])
    head = {"radius": radius, "width": u(0.9, 1.12), "height": u(0.92, 1.1), "shape": shape, "ears": {"latitude": round(r.uniform(-12, 2))}}
    eye_kind = D["eyes"]
    eyes = {"distance_apart": fit(21 * D["eye_apart"] * u(0.92, 1.08), 13, 30), "latitude": round(r.uniform(-3, 7)), "size": fit({"dot": 0.09, "white": 0.115, "tall": 0.1, "line": 0.11}[eye_kind] * D["eye_size"] * u(0.92, 1.08), 0.05, 0.24), "kind": eye_kind}
    face = {"eyes": eyes, "brows": {"height": round(r.uniform(15, 20)) + (4 if eye_kind in ("white", "tall") else 0), "length": fit(0.14 * u(0.8, 1.2), 0.07, 0.24), "thickness": fit(0.05 * D["brow"] * (1.35 if gender == "laki-laki" else 0.85), 0.02, 0.12), "curve": u(-0.01, 0.06)}, "mouth": {"latitude": round(r.uniform(-32, -25)), "width": fit(0.16 * D["mouth"] * u(0.9, 1.1), 0.08, 0.28)}}
    nose = {"latitude": -9, "forward": u(0.05, 0.14), "width": u(0.04, 0.07)}
    if D["nose"] in ("button", "round"):
        nose |= {"kind": D["nose"], "width": u(0.05, 0.07) if D["nose"] == "button" else u(0.1, 0.16)}
    if D["nose"] != "none":
        face["nose"] = nose
    c = {"skin": skin, "skin_line": edge, "hair": hair_colour}
    fur = lambda: (lambda f: {"skin": f, "skin_line": darker(f), "hair": darker(f, 0.75)})(r.choice(FUR[who]))  # noqa: E731
    pale = lambda: lighter(c["skin"], 0.65)  # noqa: E731
    bald = {"thickness": 0, "botak": True}

    def snout(width, height, nose_colour="#22262b", tip=0.08, forward=0.14, colour_=None):
        face["nose"] = {"kind": "snout", "latitude": round(r.uniform(-16, -12)), "forward": forward, "width": tip, "snout_width": fit(width * u(0.9, 1.12), 0.15, 0.6), "snout_height": fit(height * u(0.9, 1.12), 0.1, 0.45), "snout_color": colour_ or pale(), "color": nose_colour}
        face["mouth"]["latitude"] = -27

    if human:
        head["hair"] = _hair(r, age, gender)
        if D["shine"]:
            head["hair"]["shine"] = [[-30, 0.05], [-18, 0.03], [100, 0.05], [170, 0.05]]
    elif who in FUR:
        c, head["hair"] = fur(), dict(bald)
        body["hand"] = "mitten"
    if who == "kucing":
        head |= {"top_ears": {"kind": "cat", "size": u(0.42, 0.62), "inner": "#f2b9ae"}}
        snout(0.32, 0.19, "#d46a6a", 0.06, 0.1)
        body["tail"] = {"kind": "thin", "length": u(0.45, 0.7)}
        if r.random() < 0.55:
            head["marks"] = [{"kind": "stripe", "longitude": x, "latitude": 58, "size": 0.15, "color": darker(c["skin"], 0.7)} for x in (-16, 0, 16)]
        if eye_kind == "white":
            eyes |= {"pupil": "slit", "color": r.choice(["#9ccc3c", "#f2c230", "#7cc6d9"])}
    elif who == "anjing":
        head["top_ears"] = {"kind": r.choice(["floppy", "floppy", "cat"]), "size": u(0.45, 0.65), "color": darker(c["skin"], 0.7)}
        snout(0.42, 0.28, tip=0.1, forward=0.22)
        body["tail"] = {"kind": "thin", "length": u(0.3, 0.45), "thickness": 0.08}
        if r.random() < 0.4:
            head["marks"] = [{"kind": "spot", "longitude": r.choice([-24, 24]), "latitude": 8, "size": 0.3, "color": darker(c["skin"], 0.72)}]
    elif who in ("rubah", "serigala"):
        head |= {"top_ears": {"kind": "cat", "size": u(0.55, 0.72), "inner": "#e9d3cf"}, "patch": {"latitude": -24, "width": 46, "height": 28, "color": "#f3ece4"}}
        shape["chin"] = u(0.3, 0.5)
        snout(0.28, 0.19, tip=0.08, forward=0.26, colour_="#f3ece4")
        body["tail"] = {"kind": "bushy", "length": u(0.5, 0.72), "tip": "#f3ece4"}
    elif who == "kelinci":
        head["top_ears"] = {"kind": "long", "size": u(0.5, 0.72), "inner": "#f2b9ae"}
        snout(0.26, 0.17, "#d98a8f", 0.05, 0.07)
        body["tail"] = {"kind": "short", "length": 0.45, "color": "#fbf6f0"}
    elif who in ("beruang", "panda"):
        head["top_ears"] = {"kind": "round", "size": u(0.4, 0.52), **({"color": "#2b2a30"} if who == "panda" else {"inner": pale()})}
        snout(0.36, 0.25, tip=0.1, forward=0.14)
        body["tail"] = {"kind": "short", "length": 0.4}
        if who == "panda":
            head["marks"] = [{"kind": "spot", "longitude": s * eyes["distance_apart"], "latitude": eyes["latitude"] - 2, "size": 0.2, "color": "#2b2a30"} for s in (-1, 1)]
            eyes |= {"kind": "white", "size": 0.11}
    elif who == "monyet":
        head |= {"top_ears": {"kind": "round", "size": 0.42, "inner": pale(), "spread": 78}, "patch": {"latitude": -12, "width": 40, "height": 36, "color": pale()}}
        snout(0.4, 0.24, tip=0.05, forward=0.12)
        body["tail"] = {"kind": "thin", "length": u(0.6, 0.8), "thickness": 0.05}
    elif who == "tikus":
        head["top_ears"] = {"kind": "round", "size": u(0.55, 0.75), "inner": "#eab4b4"}
        shape["chin"] = 0.35
        snout(0.24, 0.16, "#d98a8f", 0.07, 0.3)
        body["tail"] = {"kind": "thin", "length": 0.7, "thickness": 0.03, "color": "#e0a8a4"}
    elif who in ("sapi", "kambing"):
        head["top_ears"] = {"kind": "horn", "size": u(0.35, 0.55), "color": "#efe4cb"}
        snout(0.5 if who == "sapi" else 0.34, 0.28, "#8a5a58", 0.07, 0.18, "#eeb9ae" if who == "sapi" else None)
        body["tail"] = {"kind": "thin", "length": 0.5, "thickness": 0.035}
        if who == "kambing":
            face["beard"] = {"kind": "goatee", "size": 0.2, "color": lighter(c["skin"], 0.4)}
        elif r.random() < 0.7:
            head["marks"] = [{"kind": "spot", "longitude": 30, "latitude": 24, "size": 0.34, "color": "#4b3a36"}, {"kind": "spot", "longitude": 190, "latitude": 20, "size": 0.4, "color": "#4b3a36"}]
    elif who == "babi":
        head["top_ears"] = {"kind": "floppy" if r.random() < 0.4 else "cat", "size": 0.42}
        snout(0.34, 0.24, darker(c["skin"], 0.72), 0.14, 0.18, darker(c["skin"], 0.9))
        body["tail"] = {"kind": "thin", "length": 0.24, "thickness": 0.04}
    elif who in ("bebek", "ayam", "burung"):
        face["nose"] = {"kind": "beak", "latitude": -8, "forward": {"bebek": 0.34, "ayam": 0.22, "burung": 0.28}[who], "width": 0.05, "snout_width": {"bebek": 0.38, "ayam": 0.2, "burung": 0.24}[who], "snout_height": {"bebek": 0.17, "ayam": 0.19, "burung": 0.2}[who], "snout_color": r.choice(["#f0a030", "#f2c230", "#e8823a"])}
        eyes["latitude"] = 11
        body |= {"foot": 1.7, "leg_thickness": 0.05, "belly": max(body.get("belly", 0), 0.25), "tail": {"kind": "short" if who == "bebek" else "flat", "length": 0.45, "color": darker(c["skin"], 0.85)}}
        c["feet"] = face["nose"]["snout_color"]
        comb = "#d9403a" if who == "ayam" else c["hair"]
        head["hair"]["clumps"] = [{"shape": "bulat" if who == "ayam" else "duri", "longitude": 0, "latitude": a, "size": 0.16, "color": comb, "lean": 0.4} for a in ((66, 84, 102) if who == "ayam" else (78, 90))]
        head["hair"]["clumps"] = [x for x in head["hair"]["clumps"] if x["latitude"] <= 90]
    elif who in ("katak", "buaya"):
        shape.update({"square": 0.25, "taper": -0.18})
        eyes |= {"kind": "white", "latitude": 15, "size": 0.15, "distance_apart": 28, "color": "#f2c230", "pupil": "slit"}
        face["mouth"]["width"] = 0.28
        face.pop("nose", None)
        if who == "buaya":
            snout(0.58, 0.24, darker(c["skin"]), 0.06, 0.3, lighter(c["skin"], 0.2))
            body["tail"] = {"kind": "flat", "length": 0.75}
    elif who in ("robot", "benda"):
        metal = r.choice([P[0], P[2], "#9fb4c4", "#b9bdc4", "#d9a441", P[1]])
        c, head["hair"] = {"skin": metal, "skin_line": darker(metal), "hair": darker(metal, 0.7)}, dict(bald)
        shape.clear()
        shape.update({"square": u(0.75, 1), "taper": u(-0.05, 0.05) if who == "robot" else u(-0.25, 0.28)})
        head |= {"no_ears": True, "width": u(1.0, 1.25) if who == "robot" else u(0.85, 1.1), "height": u(0.8, 0.95) if who == "robot" else u(1.0, 1.22)}
        face.pop("nose", None)
        body |= {"box": u(0.6, 1), "hand": r.choice(["claw", "mitten"]) if who == "robot" else "mitten"}
        if who == "robot":
            eyes |= {"kind": r.choice(["square", "square", "white"]), "color": r.choice(["#7fe3ff", "#ffe27a", "#a8ff9a", "#ff8f7a"]), "size": 0.14, "distance_apart": 27}
            head["top_ears"] = {"kind": "antenna", "size": u(0.35, 0.6), "color": r.choice([P[0], "#ef5b4c"])}
    elif who in ("monster", "alien"):
        f = colour(r.random(), u(0.35, 0.6), u(0.6, 0.82))
        c, head["hair"] = {"skin": f, "skin_line": darker(f), "hair": darker(f, 0.7)}, dict(bald)
        head["top_ears"] = {"kind": r.choice(["horn", "round", "antenna", "floppy"]) if who == "monster" else "antenna", "size": u(0.35, 0.6), "color": r.choice(["#f0e6cc", darker(f, 0.75), P[1]])}
        shape.update({"point": u(0, 0.35)} if who == "monster" else {"chin": 0.45, "taper": 0.2})
        face.pop("nose", None)
        body["hand"] = "mitten"
        if r.random() < 0.5:
            eyes |= {"kind": "white", "count": 1, "size": u(0.17, 0.22), "latitude": 9, "color": r.choice(P[:4])}
            face["brows"] |= {"height": 26, "length": 0.22}
        else:
            eyes |= {"kind": "white", "size": u(0.12, 0.16), "color": r.choice(P[:4])}
    elif who == "sayur":
        f = r.choice(["#b56a8c", "#7fae4e", "#e5793a", "#d9503f", "#e9c64a", "#8a5aa0"])
        c, head["hair"] = {"skin": f, "skin_line": darker(f), "hair": "#4f8a45"}, {"thickness": 0, "botak": True, "clumps": [{"shape": "duri", "longitude": a, "latitude": b, "size": u(0.24, 0.36), "lean": u(-1, 1), "color": "#4f8a45"} for a, b in ((-30, 80), (20, 84), (150, 78))]}
        shape.clear()
        shape.update(r.choice([{"point": u(0.3, 0.55)}, {"chin": u(0.3, 0.5), "taper": 0.2}, {"taper": u(-0.3, -0.15)}, {"square": 0.3}]))
        head["no_ears"] = True
        face.pop("nose", None)
        body["hand"] = "mitten"

    # traits that read at a distance
    if gender == "perempuan":
        eyes["lashes"] = u(0.6, 1.1)
        if human:
            face["blush"] = u(0.15, 0.4)
            if r.random() < 0.5:
                face["mouth"]["color"] = r.choice(["#c4606a", "#b5535c", "#d0776f"])
    if "anting" in extras and not head.get("top_ears"):
        head["earrings"] = {"kind": r.choice(["butir", "cincin"]), "color": "#f0c860", "size": u(0.06, 0.1)}
    if "botak" in extras and human:
        head["hair"] = dict(bald)
    if "kerudung" in extras and human:
        head["hair"] = {"thickness": 0.12, "headscarf": {"width": 54, "height": 46, "latitude": -3}, "length": {"length": u(1.1, 1.5), "width": u(0.86, 0.98)}}
        c["hair"] = r.choice(P[:4])
        head.pop("earrings", None)
    if "kumis" in extras and face.get("nose", {}).get("kind") not in ("beak", "snout"):
        face["mustache"] = {"width": u(0.2, 0.38), "thickness": u(0.06, 0.12)}
    if "jenggot" in extras and face.get("nose", {}).get("kind") not in ("beak", "snout"):
        face["beard"] = {"kind": r.choice(["full", "full", "goatee"]), "size": u(0.1, 0.24)}
    if "kacamata" in extras:
        face["glasses"] = {"size": fit(max(0.17, eyes["size"] * 1.75), 0.14, 0.34), "color": r.choice(["#2b1f22", P[0], "#7a5a3a"]), "shape": r.choice(["bulat", "kotak"])}
    if who in ("kucing", "rubah", "serigala", "tikus") and hat in ("helmet", "chef", "peci"):
        hat = "bucket"  # a closed hat and tall ears cannot share the same place
    if hat:
        paint = r.choice(P[:4])
        head["hat"] = {"kind": hat, "latitude": 36, "height": {"bow": 0.34, "crown": 0.34, "peci": 0.42, "chef": 0.55, "bucket": 0.42}.get(hat, 0.5), "color": {"caping": "#d9b36a", "peci": "#23202a", "chef": "#f7f5ef", "crown": "#f2c230"}.get(hat, paint), "brim": darker(paint, 0.75)}
        if hat not in ("bow", "crown") and head.get("top_ears", {}).get("kind") not in ("floppy", None):
            head["top_ears"]["size"] = 0.35

    if not human and not head.get("top_ears"):
        head["no_ears"] = True
    if hat and hat not in ("bow", "crown") and head["hair"].get("clumps"):
        head["hair"]["clumps"] = [x for x in head["hair"]["clumps"] if x["latitude"] < 40]

    # clothes, from the colours of the world
    naked = not human and who in ("robot", "benda", "sayur", "monster", "alien") and brief.get("outfit") in (None, "tanpa")
    kind, arm = ("tanpa", "panjang") if naked else r.choice(OUTFITS[pick("outfit", OUTFITS, "santai")])
    if human and kind == "tanpa":
        kind, arm = "kaus", "pendek"
    clear = sorted(P[:5], key=lambda x: abs(light(x) - light(c["skin"])), reverse=True)  # the shirt must stand out from the skin
    main, second = clear[r.randrange(3)], ""
    second = r.choice([x for x in P if x != main and abs(light(x) - light(main)) > 0.12] or [P[4]])
    top = {"kind": kind, "color": c["skin"] if kind == "tanpa" else main, "arm": arm, "collar": lighter(main, 0.35), "inner": r.choice(["#f4efe4", P[4], second])}
    if kind == "batik":
        top |= {"pattern": "batik", "color2": lighter(second, 0.35), "color3": P[4]}
    elif kind == "jas" and "dasi" in extras:
        top["dasi"] = r.choice(P[:4])
    elif kind in ("kaus", "overall", "hoodie", "singlet", "kemeja") and r.random() < 0.45:
        top |= {"pattern": r.choice(["garis", "polkadot", "zigzag", "kotak"]), "color2": lighter(second, 0.3) if light(main) < 0.5 else darker(second, 0.8)}
    if kind in ("rompi", "overall"):
        top["color2"] = second
    dark = r.choice([P[5], darker(second, 0.6), "#35506b", "#4a4038"])
    bottom = {"kind": "celana", "color": dark}
    if kind == "tanpa":
        bottom = {"kind": "tanpa", "color": c["skin"]}
        if who in ("monster", "sayur") and r.random() < 0.5:
            body["patch"] = lighter(c["skin"], 0.45)
    elif kind == "gamis" or "kerudung" in extras:
        bottom = {"kind": "gamis", "color": main, "length": 0.12, "flare": 1.35, "waist": False} if kind == "gamis" else {"kind": "rok", "color": dark, "length": 0.14, "flare": 1.3}
    elif gender == "perempuan" and r.random() < 0.6:
        bottom = {"kind": "rok", "color": dark, "length": round(min(body["legs"] * u(0.25, 0.6), 0.45), 2), "flare": u(1.1, 1.5)}
    elif kind == "overall":
        bottom["color"] = second
    elif kind in ("kaus", "singlet") and r.random() < 0.55:
        bottom["kind"] = "celana_pendek"
    elif brief.get("outfit") in ("tradisional", "warung") and r.random() < 0.35:
        bottom = {"kind": "sarung", "color": dark, "pattern": "kotak", "color2": lighter(dark, 0.35), "length": 0.14, "flare": 1.1}
    clothes = {"top": top, "bottom": bottom, "shoes": r.choice(["#f4efe4", P[5], "#3a2f2c", P[0]]), "belt": darker(dark, 0.7), "decorations": []}
    if (who in FUR and who not in ("panda",)) or who in ("monster", "alien", "sayur"):
        clothes["feet"] = "bare"
    elif brief.get("outfit") == "kerja" or who == "robot":
        clothes["feet"] = "boot"
    if "celemek" in extras:
        clothes["decorations"].append({"kind": "celemek", "color": lighter(second, 0.4), "longitude": 0, "height": 0.5})
    if "kartu" in extras:
        clothes["decorations"].append({"kind": "kartu", "color": second, "longitude": 0, "height": 0.45})
    elif kind in ("kaus", "hoodie") and "pattern" not in top and r.random() < 0.4:
        clothes["decorations"].append({"kind": "gambar", "color": lighter(second, 0.3) if light(main) < 0.5 else second, "longitude": 0, "height": 0.55, "size": u(0.05, 0.09)})
    motion = {"speed": u(0.8, 1.3) * {"tua": 0.8, "anak": 1.15}.get(age, 1), "bounce": u(0.1, 0.6), "windup": u(0.05, 0.18), "weight": 0.85 if build.get("belly") else u(0.2, 0.7), "restless": u(0.1, 0.9), "stoop": 0.16 if age == "tua" else u(-0.02, 0.06)}
    motion = {n: fit(v, *b) for (n, v), b in zip(motion.items(), ((0.5, 1.7), (0, 0.7), (0, 0.2), (0, 1), (0, 1), (-0.05, 0.25)))}
    return {"color": c, "head": head, "face": face, "body": body, "clothes": clothes, "motion": motion}


# ------------------------------------------------------------- how alike two people look
def features(k: dict) -> tuple[list, list]:
    """What somebody sees from the other side of a room: numbers first, then kinds."""
    H, B, F, C = k["head"], k["body"], k["face"], k["clothes"]
    s, hair = H.get("shape") or {}, H["hair"]
    tall = B["legs"] + B["height"] + 2 * H["radius"] * H.get("height", 1)
    main = _hsv(C["top"]["color"])
    skin = _hsv(k["color"]["skin"])
    numbers = [tall / 0.6, H["radius"] / tall * 8, B["legs"] / tall * 4, B["width"] / tall * 4, B.get("belly", 0) * 2, s.get("square", 0) * 1.5, s.get("taper", 0) * 2, s.get("point", 0) * 2 - s.get("chin", 0) * 2, H.get("width", 1) / H.get("height", 1) * 1.5,
               math.cos(main[0] * 6.283) * main[1], math.sin(main[0] * 6.283) * main[1], light(C["top"]["color"]) * 1.2, math.cos(skin[0] * 6.283) * skin[1] * 2, math.sin(skin[0] * 6.283) * skin[1] * 2, light(k["color"]["skin"]) * 2.4]  # the head is most of what one sees
    clump = (hair.get("clumps") or [{}])[0].get("shape", "")
    kinds = [(H.get("top_ears") or {}).get("kind"), (H.get("hat") or {}).get("kind"), (F.get("nose") or {}).get("kind") if (F.get("nose") or {}).get("kind") in ("snout", "beak") else "", "kerudung" if hair.get("headscarf") else "botak" if hair.get("botak") else "panjang" if hair.get("length") else clump,
             (B.get("tail") or {}).get("kind"), C["bottom"]["kind"] in ("rok", "gamis", "sarung"), bool(F.get("beard")), bool(F.get("glasses")), C["top"]["kind"], C["top"].get("pattern"), F["eyes"].get("kind", "dot") + str(F["eyes"].get("count", 2))]
    return numbers, kinds


WEIGHT = (1, 1, 0.9, 1, 0.5, 0.5, 0.5, 0.4, 0.45, 0.3, 0.45)


def distance(a: dict, b: dict) -> float:
    """0 = the same person. Above about 1.2 two people are easy to tell apart."""
    (n, x), (m, y) = features(a), features(b)
    return round(math.sqrt(sum((p - q) ** 2 for p, q in zip(n, m))) * 0.55 + sum(w for w, p, q in zip(WEIGHT, x, y) if (p or "") != (q or "")) * 0.5, 3)


def choose(brief: dict, seed: str, D: dict | None, others: list[dict], tries: int = 24) -> dict:
    """Of many cards for one description, the one that looks least like anybody already there."""
    L = [grow(brief, f"{seed}/{i}", D) for i in range(tries)]
    return max(L, key=lambda k: min([distance(k, o) for o in others], default=0)) if others else L[0]
