"""Photos of the standard points and a top view of one set, for the agent to look at once the set is done (SPEC-006)."""
import json
import math

from PIL import Image, ImageDraw

from ..environment import ROOT
from .textures import font


def top_view(S: dict, width=900) -> Image.Image:
    b = S["batas"]
    x0, x1, z0, z1 = b[0] - 0.3, b[1] + 0.3, b[2] - 0.3, min(b[3], S["depan"] + 1.5 if S["depan"] < 50 else b[3]) + 0.3
    s = width / (x1 - x0)
    im = Image.new("RGB", (width, round((z1 - z0) * s)), "#f6ead2")
    d, project = ImageDraw.Draw(im), lambda x, z: ((x - x0) * s, (z - z0) * s)
    for x, z, h, w, t, y0, y1 in S["halang"]:
        a = math.radians(h)
        d.polygon([project(x + u * math.cos(a) + v * math.sin(a), z - u * math.sin(a) + v * math.cos(a)) for u, v in ((-w / 2, -t / 2), (w / 2, -t / 2), (w / 2, t / 2), (-w / 2, t / 2))], fill="#c9a97a" if y0 < 0.1 else "#e4cfa6", outline="#2b1f22")
    for n, v in S["titik"].items():
        if v["jenis"] not in ("berdiri", "duduk", "taruh"):
            continue
        x, y = project(v["pos"][0], v["pos"][2])
        d.ellipse([x - 7, y - 7, x + 7, y + 7], fill={"berdiri": "#1f7a6b", "duduk": "#33658a", "taruh": "#e4572e"}[v["jenis"]])
        if "hadap" in v:
            a = math.radians(v["hadap"])
            d.line([x, y, x + math.sin(a) * 24, y + math.cos(a) * 24], fill="#2b1f22", width=3)
        d.text((min(x + 9, width - 150), y - 9), n, font=font(17), fill="#2b1f22", stroke_width=3, stroke_fill="#f6ead2")
    return im


def photo(id_: str, mood=("sore", "malam")) -> dict:
    from ..video import node, write
    S = json.loads((ROOT / "set" / id_ / "set.json").read_text("utf8"))
    T = [n for n, v in S["titik"].items() if v["jenis"] in ("berdiri", "duduk")]
    a, b = T[0], max(T, key=lambda n: math.dist(S["titik"][T[0]]["pos"], S["titik"][n]["pos"]))
    d, G = ROOT / "out/photos" / id_, []
    for su in mood:
        room = {"id": "foto", "seed": "foto", "mulai": 0, "sampai": 3, "gaya": S.get("gaya", "utama@1"), "set": id_, "suasana": su, "fps": 30, "ukuran": [1080, 1920], "subtitle": [],
                 "kamera": [{"t": 0, "bidik": "lebar"}, {"t": 1, "bidik": "sedang", "siapa": "a"}, {"t": 2, "bidik": "sedang", "siapa": "b"}],
                 "tokoh": [{"nama": "a", "kartu": "raka@1", "di": a, "kejadian": []}, *([{"nama": "b", "kartu": "nina@1", "di": b, "kejadian": []}] if b != a else [])]}
        write(d / su / "rencana.json", {"id": "foto", "fps": 30, "durasi": 3, "ukuran": [1080, 1920], "ruang": [room]})
        G += [Image.open(f).convert("RGB").resize((270, 480)) for f in node(d / su, "--stills", "0.5,1.5" + (",2.5" if b != a else ""))["frame"]]
    P = top_view(S)
    P.thumbnail((900, 480))
    L = Image.new("RGB", (sum(g.width + 6 for g in G) + P.width, 480), "#1d1a22")
    x = 0
    for g in [*G, P]:
        L.paste(g, (x, 0))
        x += g.width + 6
    L.save(d / "foto.jpg", quality=90)
    return {"foto": str(d / "foto.jpg"), "isi": f"{', '.join(mood)}: lebar, {a}, {b}; kanan: denah atas (hijau berdiri, biru duduk, merah taruh, garis = arah hadap)"}
