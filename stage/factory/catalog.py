"""Catalogue of set props. Each prop is drawn through the abstract assembler `b`, without depending on Blender.

Units are metres, point (0, 0, 0) is the centre of the base, y up, front = +z. Materials are written "tekstur:#warna".
ukuran = [width, height, depth]; permukaan = height of the surface to put things on; dudukan = seat height;
tembus = other props may overlap it (rugs, curtains, pictures).
"""
import math
import random

CATALOG: dict[str, dict] = {}


def prop(name, size, **extra):
    def save(f):
        CATALOG[name] = {"size": size, "image": f, "purpose": (f.__doc__ or name.replace("_", " ")).strip(), **extra}
        return f
    return save


def _w(o, default, key="color"):
    return o.get(key, default)


def _legs(b, w, h, d, t, material, inset=0.05):
    for x in (-1, 1):
        for z in (-1, 1):
            b.box(t, h, t, x * (w / 2 - t / 2 - inset), h / 2, z * (d / 2 - t / 2 - inset), material, 0.008)


@prop("_orang", [0.5, 1.7, 0.4])
def _person(b, w, h, d, o, r):
    pass


# --- tables and seats
@prop("meja", [1.1, 0.74, 0.65])
def table(b, w, h, d, o, r):
    "meja kayu biasa"
    k = "kayu:" + _w(o, "#8a5230")
    b.box(w, 0.05, d, 0, h - 0.025, 0, k, 0.014)
    b.box(w - 0.16, 0.09, d - 0.14, 0, h - 0.1, 0, k, 0.006)
    _legs(b, w, h - 0.05, d, 0.065, k)


@prop("meja_panjang", [2.2, 0.76, 0.7])
def long_table(b, w, h, d, o, r):
    "meja warung panjang dengan taplak plastik"
    k = "kayu:" + _w(o, "#7a4630")
    b.box(w, 0.05, d, 0, h - 0.03, 0, k, 0.014)
    b.box(w - 0.06, 0.012, d + 0.01, 0, h + 0.002 - 0.006, 0, "kotak:" + _w(o, "#d9503f", "tablecloth"), 0.004)
    b.box(w - 0.06, 0.14, 0.008, 0, h - 0.07, d / 2 + 0.004, "kotak:" + _w(o, "#d9503f", "tablecloth"), 0.002)
    _legs(b, w, h - 0.05, d, 0.07, k)


@prop("meja_bulat", [0.8, 0.74, 0.8])
def round_table(b, w, h, d, o, r):
    "meja bundar kecil"
    k = "kayu:" + _w(o, "#a8683c")
    b.cylinder(w / 2, 0.045, 0, h - 0.022, 0, k, round=0.012)
    b.cylinder(0.045, h - 0.08, 0, (h - 0.05) / 2, 0, "logam:#3c3a40")
    b.cylinder(0.25, 0.03, 0, 0.015, 0, "logam:#3c3a40", round=0.01)


@prop("meja_kantor", [1.4, 0.74, 0.7])
def office_desk(b, w, h, d, o, r):
    "meja kerja dengan laci dan penutup depan"
    b.box(w, 0.04, d, 0, h - 0.02, 0, "kayu:#b97a48", 0.012)
    c = "cat:" + _w(o, "#1f7a6b")
    b.box(w - 0.06, h - 0.14, 0.03, 0, h / 2 + 0.03, d / 2 - 0.06, c, 0.006)
    b.box(0.38, h - 0.06, d - 0.1, w / 2 - 0.22, (h - 0.06) / 2 + 0.01, -0.02, c, 0.01)
    for i in range(3):
        b.box(0.33, 0.17, 0.02, w / 2 - 0.22, 0.14 + i * 0.2, -d / 2 + 0.03, c, 0.008)
    b.box(0.04, h - 0.05, d - 0.12, -w / 2 + 0.05, (h - 0.05) / 2, 0, "logam:#2e2c33", 0.006)


@prop("meja_rendah", [1.0, 0.36, 0.55])
def low_table(b, w, h, d, o, r):
    "meja tamu"
    k = "kayu:" + _w(o, "#93572f")
    b.box(w, 0.045, d, 0, h - 0.022, 0, k, 0.014)
    b.box(w - 0.15, 0.02, d - 0.12, 0, 0.13, 0, k, 0.006)
    _legs(b, w, h - 0.04, d, 0.055, k)


@prop("kursi", [0.44, 0.9, 0.46], seat=0.45)
def chair(b, w, h, d, o, r):
    "kursi kayu bersandaran"
    k = "kayu:" + _w(o, "#9a5b34")
    b.box(w, 0.04, d, 0, 0.43, 0, k, 0.012)
    _legs(b, w, 0.42, d, 0.045, k, 0.01)
    for x in (-1, 1):
        b.box(0.042, h - 0.42, 0.04, x * (w / 2 - 0.03), 0.42 + (h - 0.42) / 2, -d / 2 + 0.03, k, 0.01)
    for y in (0.62, 0.76, h - 0.05):
        b.box(w - 0.07, 0.06, 0.022, 0, y, -d / 2 + 0.03, k, 0.008)


@prop("kursi_plastik", [0.5, 0.82, 0.5], seat=0.44)
def plastic_chair(b, w, h, d, o, r):
    "kursi plastik warung"
    k = "plastik:" + _w(o, "#d9503f")
    b.box(w - 0.04, 0.035, d - 0.06, 0, 0.425, 0, k, 0.016)
    for x in (-1, 1):
        for z in (-1, 1):
            b.rod((x * 0.18, 0.42, z * 0.17), (x * 0.225, 0, z * 0.22), 0.022, k)
        b.rod((x * 0.215, 0.43, -0.2), (x * 0.2, h - 0.03, -0.24), 0.02, k)
        b.rod((x * 0.225, 0.64, -0.2), (x * 0.235, 0.63, 0.17), 0.018, k)
        b.rod((x * 0.235, 0.63, 0.17), (x * 0.2, 0.43, 0.2), 0.018, k)
    for i in range(5):
        b.box(0.045, 0.3, 0.016, -0.14 + i * 0.07, 0.62, -0.225, k, 0.006)
    b.box(w - 0.08, 0.05, 0.03, 0, h - 0.03, -0.24, k, 0.014)


@prop("bangku", [1.3, 0.44, 0.3], seat=0.44)
def bench(b, w, h, d, o, r):
    "bangku panjang tanpa sandaran"
    k = "kayu:" + _w(o, "#8a5230")
    b.box(w, 0.045, d, 0, h - 0.022, 0, k, 0.012)
    for x in (-1, 1):
        b.box(0.05, h - 0.04, d - 0.04, x * (w / 2 - 0.14), (h - 0.04) / 2, 0, k, 0.01)
    b.box(w - 0.3, 0.06, 0.03, 0, 0.18, 0, k, 0.006)


@prop("kursi_kantor", [0.56, 1.0, 0.56], seat=0.48)
def office_chair(b, w, h, d, o, r):
    "kursi kantor beroda"
    k = "kain:" + _w(o, "#d1642f")
    b.box(0.5, 0.09, 0.48, 0, 0.46, 0, k, 0.035)
    b.box(0.46, 0.46, 0.08, 0, 0.76, -0.23, k, 0.035)
    b.cylinder(0.03, 0.34, 0, 0.25, 0, "logam:#2e2c33")
    for i in range(5):
        a = i * math.tau / 5
        b.rod((0, 0.09, 0), (math.sin(a) * 0.24, 0.06, math.cos(a) * 0.24), 0.02, "logam:#2e2c33")
        b.ball(0.032, math.sin(a) * 0.25, 0.035, math.cos(a) * 0.25, "plastik:#1f1d22")


@prop("sofa", [1.7, 0.8, 0.8], seat=0.42)
def sofa(b, w, h, d, o, r):
    "sofa dua dudukan"
    k = "kain:" + _w(o, "#33658a")
    b.box(w, 0.24, d - 0.06, 0, 0.2, 0, k, 0.04)
    b.box(w - 0.1, 0.5, 0.2, 0, 0.54, -d / 2 + 0.12, k, 0.07)
    for x in (-1, 1):
        b.box(0.2, 0.42, d - 0.06, x * (w / 2 - 0.1), 0.38, 0, k, 0.07)
        b.box(w / 2 - 0.22, 0.14, d - 0.28, x * (w / 4 - 0.1), 0.37, 0.07, k, 0.05)
        b.cylinder(0.025, 0.08, x * (w / 2 - 0.12), 0.04, d / 2 - 0.12, "kayu:#5a3526")
    b.box(0.36, 0.34, 0.12, -w / 2 + 0.42, 0.6, -0.1, "kain:" + _w(o, "#f2a541", "bantal"), 0.05, rotate=(0.25, 0.2, 0.1))


@prop("kasur", [1.1, 0.95, 2.0], seat=0.48, lie="#7a3b5e")
def mattress(b, w, h, d, o, r):
    "tempat tidur tunggal; tokoh berbaring di titik berjenis lie, duduk di tepinya dengan sit"
    b.box(w, 0.16, d, 0, 0.2, 0, "kayu:#8a5230", 0.014)
    b.box(w, h, 0.06, 0, h / 2, -d / 2 + 0.03, "kayu:#8a5230", 0.02)
    b.box(w - 0.05, 0.2, d - 0.1, 0, 0.37, 0.02, "kain:#f4ead6", 0.06)
    b.box(w + 0.02, 0.1, d * 0.6, 0, 0.45, d * 0.18, "kotak:" + _w(o, "#7a3b5e"), 0.045)
    b.box(0.6, 0.13, 0.36, 0, 0.52, -d / 2 + 0.3, "kain:#fbf4e4", 0.055)


# --- storage
@prop("rak", [1.1, 1.7, 0.34], surface=1.7)
def shelf(b, w, h, d, o, r):
    "rak terbuka berisi barang warung"
    k = "kayu:" + _w(o, "#8a5230")
    for x in (-1, 1):
        b.box(0.04, h, d, x * (w / 2 - 0.02), h / 2, 0, k, 0.008)
    b.box(w, h, 0.015, 0, h / 2, -d / 2 + 0.01, k, 0.003)
    color = ["#e4572e", "#f2a541", "#1f7a6b", "#33658a", "#f4ead6", "#7a3b5e", "#c9d36b"]
    n = max(2, round(h / 0.38))
    for i in range(n + 1):
        y = 0.06 + i * (h - 0.09) / n
        b.box(w - 0.04, 0.028, d - 0.01, 0, y, 0, k, 0.005)
        x = -w / 2 + 0.1
        while i < n and x < w / 2 - 0.1:
            t, lb = r.uniform(0.12, min(0.25, (h - 0.09) / n - 0.08)), r.uniform(0.07, 0.13)
            c = r.choice(color)
            if r.random() < 0.55:
                b.cylinder(lb / 2, t, x + lb / 2, y + 0.014 + t / 2, r.uniform(-0.03, 0.05), "plastik:" + c, round=0.01)
                b.cylinder(lb / 2 * 0.8, 0.025, x + lb / 2, y + 0.02 + t, 0.02, "plastik:" + r.choice(color), round=0.006)
            else:
                b.box(lb, t, 0.14, x + lb / 2, y + 0.014 + t / 2, r.uniform(-0.02, 0.04), "kertas:" + c, 0.008)
            x += lb + r.uniform(0.01, 0.07)


@prop("rak_buku", [0.9, 1.8, 0.3], surface=1.8)
def bookshelf(b, w, h, d, o, r):
    "rak penuh buku"
    k = "kayu:" + _w(o, "#6f4028")
    for x in (-1, 1):
        b.box(0.035, h, d, x * (w / 2 - 0.018), h / 2, 0, k, 0.006)
    b.box(w, h, 0.012, 0, h / 2, -d / 2 + 0.008, k, 0.002)
    n = round(h / 0.34)
    for i in range(n + 1):
        y = 0.05 + i * (h - 0.07) / n
        b.box(w - 0.03, 0.025, d, 0, y, 0, k, 0.004)
        if i < n:
            _books(b, -w / 2 + 0.05, w / 2 - 0.06, y + 0.013, (h - 0.07) / n - 0.06, r)


def _books(b, x, until, y, height, r):
    while x < until:
        t, lb = height * r.uniform(0.68, 0.98), r.uniform(0.022, 0.05)
        if r.random() < 0.08:
            x += 0.07
            continue
        b.box(lb, t, 0.19, x + lb / 2, y + t / 2, 0.02, "kertas:" + r.choice(["#b8472f", "#e0a13c", "#27695d", "#2f5878", "#6b3452", "#efe0bd", "#4b4a55"]), 0.005, rotate=(0, 0, r.choice([0, 0, 0, 0, 0.09])))
        x += lb + 0.003


@prop("lemari", [1.0, 1.9, 0.5], surface=1.9)
def cupboard(b, w, h, d, o, r):
    "lemari dua pintu"
    k = "kayu:" + _w(o, "#9a5b34")
    b.box(w, h - 0.06, d, 0, h / 2 + 0.03, 0, k, 0.014)
    b.box(w + 0.05, 0.05, d + 0.04, 0, h - 0.02, 0, k, 0.012)
    for x in (-1, 1):
        b.box(w / 2 - 0.05, h - 0.22, 0.022, x * w / 4, h / 2, d / 2 + 0.008, k, 0.01)
        b.box(w / 2 - 0.2, h / 2 - 0.24, 0.012, x * w / 4, h * 0.73, d / 2 + 0.022, k, 0.008)
        b.box(w / 2 - 0.2, h / 2 - 0.24, 0.012, x * w / 4, h * 0.27, d / 2 + 0.022, k, 0.008)
        b.ball(0.02, x * 0.05, h * 0.5, d / 2 + 0.035, "logam:#d8a94a")


@prop("etalase", [1.3, 1.05, 0.5], surface=1.05)
def showcase(b, w, h, d, o, r):
    "lemari kaca berisi makanan"
    c = "cat:" + _w(o, "#1f7a6b")
    b.box(w, 0.45, d, 0, 0.225, 0, c, 0.012)
    b.box(w, 0.045, d, 0, h - 0.022, 0, "kayu:#8a5230", 0.01)
    for x in (-1, 1):
        for z in (-1, 1):
            b.box(0.035, h - 0.48, 0.035, x * (w / 2 - 0.02), 0.45 + (h - 0.48) / 2, z * (d / 2 - 0.02), c, 0.006)
    b.box(w - 0.06, 0.02, d - 0.06, 0, 0.72, 0, "kayu:#c08a55", 0.004)
    for y in (0.46, 0.735):
        for i in range(4):
            x = -w / 2 + 0.2 + i * (w - 0.4) / 3
            b.cylinder(0.11, 0.02, x, y + 0.012, 0.03, "keramik:#fbf4e4", round=0.008)
            for j in range(5):
                a = j * 1.3 + i
                b.ball(0.035, x + math.cos(a) * 0.05, y + 0.045 + (j % 2) * 0.02, 0.03 + math.sin(a) * 0.05, "makanan:" + ["#d98a3d", "#b85a2a", "#e6b84f", "#8f4a26"][(i + int(y * 10)) % 4], flatness=0.7)
    b.glass_pane(w - 0.04, h - 0.5, 0.012, 0, 0.45 + (h - 0.48) / 2, d / 2 - 0.012)


@prop("kulkas", [0.66, 1.7, 0.64], surface=1.7)
def fridge(b, w, h, d, o, r):
    "kulkas dua pintu dengan magnet"
    c = "cat:" + _w(o, "#e8e0cc")
    b.box(w, h - 0.05, d - 0.05, 0, h / 2 + 0.02, -0.02, c, 0.03)
    b.box(w - 0.01, h * 0.62, 0.05, 0, h * 0.33 + 0.05, d / 2 - 0.03, c, 0.022)
    b.box(w - 0.01, h * 0.3, 0.05, 0, h * 0.82 + 0.015, d / 2 - 0.03, c, 0.022)
    for y, t in ((h * 0.5, 0.3), (h * 0.76, 0.16)):
        b.box(0.025, t, 0.03, -w / 2 + 0.07, y, d / 2 + 0.015, "logam:#9a948c", 0.01)
    for i in range(4):
        b.box(0.05, 0.05, 0.01, r.uniform(-0.1, 0.22), h * r.uniform(0.35, 0.6), d / 2 + 0.002, "plastik:" + r.choice(["#e4572e", "#f2a541", "#33658a"]), 0.004, rotate=(0, 0, r.uniform(-0.3, 0.3)))


@prop("laci", [0.5, 0.6, 0.45], surface=0.6)
def drawer(b, w, h, d, o, r):
    "meja laci kecil"
    k = "kayu:" + _w(o, "#9a5b34")
    b.box(w, h, d, 0, h / 2, 0, k, 0.014)
    for i in range(3):
        y = h * (0.18 + i * 0.3)
        b.box(w - 0.06, h * 0.26, 0.02, 0, y, d / 2 + 0.006, k, 0.008)
        b.ball(0.016, 0, y, d / 2 + 0.025, "logam:#d8a94a")


# --- kitchen and food stall
@prop("kompor", [0.7, 0.22, 0.4], surface=0.2)
def stove(b, w, h, d, o, r):
    "kompor gas dua tungku"
    b.box(w, 0.12, d, 0, 0.07, 0, "logam:#8f8a84", 0.014)
    for x in (-0.17, 0.17):
        b.cylinder(0.1, 0.02, x, 0.14, 0, "logam:#2e2c33")
        for i in range(4):
            a = i * math.pi / 2 + 0.78
            b.rod((x + math.cos(a) * 0.05, 0.17, math.sin(a) * 0.05), (x + math.cos(a) * 0.13, 0.17, math.sin(a) * 0.13), 0.01, "logam:#2e2c33")
        b.cylinder(0.022, 0.03, x, 0.08, d / 2 + 0.01, "plastik:#1f1d22", rotate=(math.pi / 2, 0, 0))


@prop("wajan", [0.56, 0.16, 0.42])
def pan(b, w, h, d, o, r):
    "wajan bergagang"
    b.lathe([(0.02, 0.01), (0.12, 0.02), (0.19, 0.08), (0.205, 0.13), (0.195, 0.13), (0.17, 0.08), (0.02, 0.03)], 0, 0, 0, "logam:#34313a")
    b.rod((0.19, 0.12, 0), (0.36, 0.15, 0), 0.014, "kayu:#5a3526")
    b.cylinder(0.16, 0.01, 0, 0.085, 0, "makanan:#d98a3d")


@prop("panci", [0.36, 0.28, 0.3], surface=0.27)
def pot(b, w, h, d, o, r):
    "panci dengan tutup"
    c = "logam:" + _w(o, "#b9b3aa")
    b.cylinder(0.14, 0.19, 0, 0.1, 0, c, round=0.014)
    b.lathe([(0, 0.245), (0.06, 0.24), (0.145, 0.2), (0.145, 0.19), (0, 0.19)], 0, 0, 0, c)
    b.ball(0.02, 0, 0.262, 0, "plastik:#1f1d22")
    for x in (-1, 1):
        b.box(0.05, 0.02, 0.06, x * 0.16, 0.15, 0, "plastik:#1f1d22", 0.008)


@prop("teko", [0.34, 0.3, 0.22])
def teapot(b, w, h, d, o, r):
    "teko blirik"
    c = "keramik:" + _w(o, "#3d7f8c")
    b.lathe([(0.02, 0.01), (0.1, 0.01), (0.115, 0.07), (0.1, 0.15), (0.065, 0.2), (0.03, 0.215), (0, 0.22)], 0, 0, 0, c)
    b.ball(0.018, 0, 0.235, 0, "plastik:#1f1d22")
    b.rod((0.09, 0.09, 0), (0.17, 0.19, 0), 0.018, c)
    b.arc((-0.08, 0.17, 0), (0.06, 0.19, 0), 0.11, 0.01, "logam:#2e2c33")


@prop("termos", [0.18, 0.42, 0.18])
def thermos(b, w, h, d, o, r):
    "termos air panas bermotif"
    c = "bunga:" + _w(o, "#d9503f")
    b.cylinder(0.075, 0.3, 0, 0.155, 0, c, round=0.01)
    b.cylinder(0.078, 0.02, 0, 0.02, 0, "logam:#b9b3aa")
    b.lathe([(0.075, 0.305), (0.05, 0.345), (0.05, 0.4), (0, 0.405)], 0, 0, 0, "plastik:#f4ead6")
    b.arc((-0.075, 0.27, 0), (0.075, 0.27, 0), 0.12, 0.008, "logam:#b9b3aa")


@prop("toples", [0.46, 0.26, 0.18])
def jar(b, w, h, d, o, r):
    "tiga toples kerupuk dan permen"
    for i, c in enumerate(["#e6b84f", "#e4572e", "#c9d36b"]):
        x = -0.15 + i * 0.15
        b.cylinder(0.062, 0.17, x, 0.09, 0, "makanan:" + c, round=0.014)
        b.cylinder(0.056, 0.035, x, 0.195, 0, "plastik:" + ["#d9503f", "#33658a", "#1f7a6b"][i], round=0.008)


@prop("gelas_deret", [0.42, 0.13, 0.2])
def glass_row(b, w, h, d, o, r):
    "gelas bersih berjajar"
    for i in range(8):
        b.lathe([(0.022, 0.002), (0.03, 0.002), (0.037, 0.11), (0.032, 0.11), (0.024, 0.01), (0, 0.01)], -0.15 + (i % 4) * 0.1, 0, -0.05 + (i // 4) * 0.1, "keramik:#dfeee8")


@prop("piring_tumpuk", [0.26, 0.14, 0.26], surface=0.13)
def plate_stack(b, w, h, d, o, r):
    "tumpukan piring"
    for i in range(7):
        b.lathe([(0.02, 0), (0.06, 0), (0.12, 0.018), (0.12, 0.022), (0.05, 0.008), (0, 0.008)], r.uniform(-0.006, 0.006), i * 0.014, r.uniform(-0.006, 0.006), "keramik:" + ("#fbf4e4" if i % 3 else "#9cc4bd"))


@prop("galon", [0.3, 0.5, 0.3], surface=0.5)
def water_jug(b, w, h, d, o, r):
    "galon air"
    b.lathe([(0.02, 0.005), (0.13, 0.005), (0.138, 0.03), (0.138, 0.13), (0.128, 0.15), (0.138, 0.17), (0.138, 0.3), (0.12, 0.38), (0.04, 0.43), (0.04, 0.48), (0, 0.48)], 0, 0, 0, "plastik:#6fb3d2")
    b.cylinder(0.043, 0.03, 0, 0.485, 0, "plastik:#33658a", round=0.006)


@prop("krat", [0.44, 0.3, 0.34], surface=0.24)
def crate(b, w, h, d, o, r):
    "krat minuman botol"
    c = "plastik:" + _w(o, "#d9503f")
    for y in (0.03, 0.12, 0.21):
        for z in (-1, 1):
            b.box(w, 0.05, 0.02, 0, y, z * (d / 2 - 0.01), c, 0.006)
        for x in (-1, 1):
            b.box(0.02, 0.05, d, x * (w / 2 - 0.01), y, 0, c, 0.006)
    for x in (-1, 1):
        for z in (-1, 1):
            b.box(0.03, 0.24, 0.03, x * (w / 2 - 0.015), 0.12, z * (d / 2 - 0.015), c, 0.006)
    for i in range(12):
        b.lathe([(0.03, 0.01), (0.03, 0.15), (0.013, 0.2), (0.013, 0.27), (0, 0.27)], -0.15 + (i % 4) * 0.1, 0, -0.1 + (i // 4) * 0.1, "plastik:" + ["#3f7a4a", "#6b3a24"][i % 2], sides=10)


@prop("kardus", [0.42, 0.34, 0.34], surface=0.34)
def cardboard_box(b, w, h, d, o, r):
    "kardus berlakban"
    c = "kardus:" + _w(o, "#c4935a")
    b.box(w, h, d, 0, h / 2, 0, c, 0.008)
    b.box(0.06, 0.004, d + 0.006, 0, h, 0, "kertas:#e8d6ae", 0.001)
    b.box(0.06, 0.1, 0.004, 0, h - 0.05, d / 2 + 0.001, "kertas:#e8d6ae", 0.001)


@prop("ember", [0.32, 0.3, 0.32])
def ember(b, w, h, d, o, r):
    "ember"
    b.lathe([(0.02, 0.005), (0.1, 0.005), (0.145, 0.27), (0.155, 0.275), (0.155, 0.29), (0.135, 0.29), (0.095, 0.02), (0, 0.02)], 0, 0, 0, "plastik:" + _w(o, "#33658a"))
    b.arc((-0.145, 0.27, 0), (0.145, 0.27, 0), -0.09, 0.006, "logam:#9a948c")


@prop("tong_sampah", [0.34, 0.5, 0.34])
def trash_can(b, w, h, d, o, r):
    "tempat sampah"
    c = "plastik:" + _w(o, "#4f6b52")
    b.lathe([(0.02, 0.01), (0.12, 0.01), (0.155, 0.42), (0, 0.42)], 0, 0, 0, c)
    b.lathe([(0.165, 0.42), (0.165, 0.45), (0.1, 0.49), (0, 0.5)], 0, 0, 0, c)


@prop("gerobak", [1.5, 2.1, 0.8], surface=0.95)
def cart(b, w, h, d, o, r):
    "gerobak makanan beratap"
    c = "cat:" + _w(o, "#d9503f")
    b.box(w, 0.5, d - 0.1, 0, 0.68, 0, c, 0.014)
    b.box(w + 0.06, 0.05, d, 0, 0.93, 0, "kayu:#c08a55", 0.01)
    b.box(w - 0.1, 0.08, 0.02, 0, 0.76, d / 2 - 0.04, "cat:#f4ead6", 0.006)
    for x in (-1, 1):
        b.box(0.045, 1.0, 0.045, x * (w / 2 - 0.05), 1.43, d / 2 - 0.1, "kayu:#8a5230", 0.008)
        b.box(0.045, 1.0, 0.045, x * (w / 2 - 0.05), 1.43, -d / 2 + 0.1, "kayu:#8a5230", 0.008)
        b.cylinder(0.24, 0.05, x * (w / 2 - 0.3), 0.24, d / 2 - 0.06, "plastik:#2b2930", rotate=(math.pi / 2, 0, 0), round=0.012)
        b.cylinder(0.09, 0.07, x * (w / 2 - 0.3), 0.24, d / 2 - 0.06, "logam:#d8a94a", rotate=(math.pi / 2, 0, 0))
    n = 8
    for i in range(n):
        b.box((w + 0.24) / n, 0.04, d + 0.3, -(w + 0.24) / 2 + (i + 0.5) * (w + 0.24) / n, 1.98, 0, "kain:" + ("#f4ead6" if i % 2 else _w(o, "#d9503f")), 0.008, rotate=(0.1, 0, 0))
        b.box((w + 0.24) / n - 0.01, 0.16, 0.02, -(w + 0.24) / 2 + (i + 0.5) * (w + 0.24) / n, 1.84, d / 2 + 0.145, "kain:" + ("#f4ead6" if i % 2 else _w(o, "#d9503f")), 0.008)


@prop("kotak_sayur", [0.6, 0.34, 0.42], surface=0.3)
def vegetable_box(b, w, h, d, o, r):
    "peti kayu berisi sayur atau buah; isi: tomat, jeruk, kol, terong, cabai"
    k = "kayu:#b98250"
    for y in (0.05, 0.14):
        for z in (-1, 1):
            b.box(w, 0.07, 0.016, 0, y, z * (d / 2 - 0.01), k, 0.004)
        for x in (-1, 1):
            b.box(0.016, 0.07, d, x * (w / 2 - 0.01), y, 0, k, 0.004)
    b.box(w - 0.03, 0.1, d - 0.03, 0, 0.09, 0, "kayu:#6f4028", 0.003)
    c, j = {"tomat": ("#dd4a33", 0.05), "jeruk": ("#f0973a", 0.05), "kol": ("#a9c76a", 0.085), "terong": ("#6a3a72", 0.05), "cabai": ("#d63a2a", 0.032)}.get(o.get("content", "tomat"), ("#dd4a33", 0.05))
    for i in range(int(0.13 / (j * j * 2.1))):
        b.ball(j * r.uniform(0.88, 1.1), r.uniform(-w / 2 + j + 0.02, w / 2 - j - 0.02), 0.16 + r.uniform(0, 0.055), r.uniform(-d / 2 + j + 0.02, d / 2 - j - 0.02), "makanan:" + c, flatness=r.uniform(0.82, 1.0))


@prop("tenda", [2.4, 2.4, 1.6], see_through=True)
def tent(b, w, h, d, o, r):
    "atap tenda pasar bergaris dengan empat tiang"
    for x in (-1, 1):
        for z, t in ((-1, h - 0.1), (1, h - 0.45)):
            b.rod((x * (w / 2 - 0.06), 0, z * (d / 2 - 0.06)), (x * (w / 2 - 0.06), t, z * (d / 2 - 0.06)), 0.026, "kayu:#a8683c")
    n = 10
    tilt = math.atan2(0.35, d)
    for i in range(n):
        c = "kain:" + (_w(o, "#33658a") if i % 2 else "#f4ead6")
        x = -w / 2 + (i + 0.5) * w / n
        b.box(w / n, 0.025, math.hypot(d + 0.3, 0.4), x, h - 0.25, 0.05, c, 0.004, rotate=(tilt, 0, 0))
        b.box(w / n - 0.012, 0.18, 0.016, x, h - 0.53, d / 2 + 0.19, c, 0.006)


# --- walls and hanging things
@prop("jam", [0.42, 0.42, 0.06])
def clock(b, w, h, d, o, r):
    "jam dinding; pukul: [jam, menit]"
    j, m = o.get("clock", [5, 0])
    b.cylinder(w / 2, 0.045, 0, h / 2, 0, "kayu:" + _w(o, "#5a3526"), rotate=(math.pi / 2, 0, 0), round=0.012)
    b.cylinder(w / 2 - 0.035, 0.05, 0, h / 2, 0.004, "kertas:#fbf4e4", rotate=(math.pi / 2, 0, 0))
    for i in range(12):
        a = i * math.tau / 12
        b.box(0.008, 0.028 if i % 3 else 0.042, 0.006, math.sin(a) * (w / 2 - 0.065), h / 2 + math.cos(a) * (w / 2 - 0.065), 0.03, "kertas:#2b1f22", 0.001, rotate=(0, 0, -a))
    for p, t, a in ((w * 0.25, 0.016, (j % 12 + m / 60) * math.tau / 12), (w * 0.35, 0.011, m * math.tau / 60)):
        b.box(t, p, 0.006, math.sin(a) * p * 0.42, h / 2 + math.cos(a) * p * 0.42, 0.034, "kertas:#2b1f22", 0.001, rotate=(0, 0, -a))
    b.ball(0.014, 0, h / 2, 0.036, "plastik:#e4572e")


@prop("gambar", [0.6, 0.8, 0.03], see_through=True)
def picture(b, w, h, d, o, r):
    "poster atau papan bertulisan; teks: [baris, ...]; bingkai: true"
    if o.get("frame_style"):
        b.box(w, h, 0.025, 0, h / 2, 0, "kayu:#5a3526", 0.008)
    b.board(w - (0.07 if o.get("frame_style") else 0), h - (0.07 if o.get("frame_style") else 0), 0, h / 2, 0.016, o.get("text", []), _w(o, "#fbf4e4"), _w(o, "#2b1f22", "ink"), o.get("decor", ""))


@prop("papan_nama", [1.6, 0.42, 0.06], see_through=True)
def name_board(b, w, h, d, o, r):
    "papan nama toko; teks: [baris]"
    b.box(w, h, 0.045, 0, h / 2, 0, "kayu:#5a3526", 0.014)
    b.board(w - 0.07, h - 0.07, 0, h / 2, 0.026, o.get("text", ["WARUNG"]), _w(o, "#d9503f"), _w(o, "#fff4d8", "ink"), "papan")


@prop("papan_tulis", [1.8, 1.1, 0.06], see_through=True)
def whiteboard(b, w, h, d, o, r):
    "papan tulis hijau atau putih; teks: [baris, ...]"
    b.box(w, h, 0.035, 0, h / 2, 0, "kayu:#8a5230", 0.01)
    b.board(w - 0.08, h - 0.08, 0, h / 2, 0.02, o.get("text", []), _w(o, "#2f5d4c"), _w(o, "#f4f0e0", "ink"), "kapur")
    b.box(w - 0.3, 0.025, 0.07, 0, 0.0, 0.03, "kayu:#8a5230", 0.006)


@prop("layar", [2.0, 1.15, 0.07], see_through=True)
def screen(b, w, h, d, o, r):
    "televisi atau layar besar; isinya bisa dianimasikan modul kode"
    b.box(w, h, 0.05, 0, h / 2, 0, "plastik:#1f1d22", 0.014)
    b.screen(w - 0.07, h - 0.07, 0, h / 2, 0.027)


@prop("jendela", [1.3, 1.25, 0.14], see_through=True)
def window(b, w, h, d, o, r):
    "jendela kayu; dinding di belakangnya berlubang sehingga cahaya masuk"
    k = "kayu:" + _w(o, "#f0dfb8")
    t = 0.065
    for x in (-1, 1):
        b.box(t, h, d, x * (w / 2 - t / 2), h / 2, 0, k, 0.01)
    for y in (t / 2, h - t / 2):
        b.box(w - 0.012, t, d - 0.014, 0, y, 0, k, 0.01)
    b.box(0.04, h - 0.1, 0.05, 0, h / 2, 0, k, 0.006)
    b.box(w - 0.1, 0.04, 0.036, 0, h * 0.62, 0, k, 0.006)
    b.box(w + 0.1, 0.035, d + 0.08, 0, -0.005, 0.04, k, 0.01)


@prop("pintu", [0.95, 2.1, 0.12], see_through=True)
def door(b, w, h, d, o, r):
    "pintu kayu"
    k, c = "kayu:#7a4630", "kayu:" + _w(o, "#b06a3a")
    for x in (-1, 1):
        b.box(0.08, h, d, x * (w / 2 - 0.04), h / 2, 0, k, 0.01)
    b.box(w - 0.012, 0.08, d - 0.014, 0, h - 0.045, 0, k, 0.01)
    b.box(w - 0.15, h - 0.1, 0.05, 0, (h - 0.1) / 2, 0, c, 0.008)
    for y, t in ((0.5, 0.7), (1.42, 0.85)):
        b.box(w - 0.4, t, 0.02, 0, y, 0.03, c, 0.014)
    b.ball(0.03, w / 2 - 0.16, 0.98, 0.06, "logam:#d8a94a")


@prop("tirai", [1.5, 1.45, 0.1], see_through=True)
def curtain(b, w, h, d, o, r):
    "tirai terbuka di dua sisi"
    c = "kain:" + _w(o, "#e0913c")
    b.rod((-w / 2, h - 0.02, 0), (w / 2, h - 0.02, 0), 0.014, "logam:#5a3526")
    for s in (-1, 1):
        for i in range(5):
            b.box(0.055, h - 0.06, 0.05, s * (w / 2 - 0.05 - i * 0.05), (h - 0.06) / 2, 0.012 * (-1) ** i, c, 0.024)


@prop("rak_dinding", [0.9, 0.28, 0.22], surface=0.03)
def wall_shelf(b, w, h, d, o, r):
    "papan rak kecil di dinding"
    k = "kayu:" + _w(o, "#8a5230")
    b.box(w, 0.03, d, 0, 0.015, 0, k, 0.006)
    for x in (-1, 1):
        b.box(0.03, 0.12, d - 0.05, x * (w / 2 - 0.1), -0.05, -0.02, k, 0.006)


@prop("lampu_gantung", [0.36, 0.9, 0.36], see_through=True, lamps=(0.05, 1.0))
def hanging_lamp(b, w, h, d, o, r):
    "lampu gantung, menyala pada suasana malam"
    b.rod((0, 0.2, 0), (0, h, 0), 0.007, "plastik:#1f1d22")
    b.lathe([(0.02, 0.24), (0.05, 0.22), (0.17, 0.06), (0.175, 0.05), (0.16, 0.06), (0.04, 0.2), (0, 0.2)], 0, 0, 0, "logam:" + _w(o, "#1f7a6b"))
    b.ball(0.045, 0, 0.08, 0, "pancar:#ffe2a0")


@prop("lampu_neon", [1.2, 0.08, 0.14], see_through=True, lamps=(-0.05, 0.9))
def neon_lamp(b, w, h, d, o, r):
    "lampu neon panjang di langit-langit"
    b.box(w, 0.04, d, 0, 0.06, 0, "cat:#f4ead6", 0.008)
    b.box(w - 0.06, 0.035, 0.08, 0, 0.025, 0, "pancar:#fff6df", 0.014)


@prop("lampu_meja", [0.24, 0.42, 0.24], lamps=(0.24, 0.5))
def table_lamp(b, w, h, d, o, r):
    "lampu meja"
    b.cylinder(0.08, 0.02, 0, 0.01, 0, "logam:#d8a94a", round=0.006)
    b.rod((0, 0.02, 0), (0, 0.28, 0), 0.01, "logam:#d8a94a")
    b.lathe([(0.115, 0.24), (0.07, 0.4), (0.066, 0.4), (0.11, 0.24)], 0, 0, 0, "pancar:" + _w(o, "#ffd48a"))


@prop("kipas", [0.5, 1.2, 0.4])
def fan(b, w, h, d, o, r):
    "kipas angin berdiri"
    b.cylinder(0.18, 0.03, 0, 0.015, 0, "plastik:#f4ead6", round=0.01)
    b.rod((0, 0.03, 0), (0, 0.95, 0), 0.018, "logam:#9a948c")
    b.cylinder(0.06, 0.14, 0, 0.98, -0.05, "plastik:#1f7a6b", rotate=(math.pi / 2, 0, 0), round=0.014)
    for k in (0.21, 0.14, 0.07):
        b.ring(k, 0.006, 0, 0.98, 0.06, "logam:#9a948c")
    for i in range(3):
        a = i * math.tau / 3
        b.box(0.08, 0.17, 0.008, math.sin(a) * 0.1, 0.98 + math.cos(a) * 0.1, 0.03, "plastik:#8fc4cf", 0.003, rotate=(0.3, 0, -a))


@prop("ac", [0.9, 0.3, 0.22])
def ac(b, w, h, d, o, r):
    "pendingin ruangan"
    b.box(w, h, d, 0, h / 2, 0, "cat:#f2ead8", 0.03)
    b.box(w - 0.1, 0.025, 0.03, 0, 0.05, d / 2, "plastik:#8b8580", 0.005)


# --- office and school
@prop("monitor", [0.52, 0.44, 0.2])
def monitor(b, w, h, d, o, r):
    "monitor komputer, layar menghadap depan"
    b.box(w, 0.33, 0.035, 0, 0.27, 0, "plastik:#2b2930", 0.012)
    b.box(0.05, 0.12, 0.03, 0, 0.07, -0.03, "plastik:#2b2930", 0.006)
    b.box(0.2, 0.015, 0.16, 0, 0.008, -0.01, "plastik:#2b2930", 0.005)
    b.board(w - 0.035, 0.295, 0, 0.27, 0.0185, o.get("text", []), _w(o, "#e9f1ea"), _w(o, "#33658a", "ink"), "aplikasi", emissive=True)


@prop("laptop", [0.38, 0.27, 0.3])
def laptop(b, w, h, d, o, r):
    "laptop terbuka, layar menghadap depan"
    b.box(w - 0.02, 0.018, 0.24, 0, 0.009, 0.03, "logam:#c9c4bb", 0.005)
    b.box(w - 0.06, 0.003, 0.12, 0, 0.019, 0.0, "plastik:#3a3840", 0.001)
    b.box(w - 0.02, 0.23, 0.012, 0, 0.125, -0.115, "logam:#c9c4bb", 0.005, rotate=(-0.22, 0, 0))


@prop("papan_ketik", [0.44, 0.03, 0.15])
def keyboard(b, w, h, d, o, r):
    "keyboard"
    b.box(w, 0.018, d, 0, 0.009, 0, "plastik:#2b2930", 0.006)
    for z in range(4):
        b.box(w - 0.03, 0.01, 0.024, 0, 0.021, -0.05 + z * 0.033, "plastik:#e8e0cc", 0.004)


@prop("buku_tumpuk", [0.26, 0.2, 0.2], surface=0.19)
def book_stack(b, w, h, d, o, r):
    "tumpukan buku"
    y = 0
    for i in range(5):
        t = r.uniform(0.026, 0.045)
        b.box(r.uniform(0.19, 0.24), t, r.uniform(0.14, 0.18), r.uniform(-0.01, 0.01), y + t / 2, 0, "kertas:" + ["#b8472f", "#e0a13c", "#27695d", "#2f5878", "#6b3452"][i], 0.005, rotate=(0, r.uniform(-0.25, 0.25), 0))
        y += t


@prop("kertas_tumpuk", [0.24, 0.07, 0.3], surface=0.06)
def paper_stack(b, w, h, d, o, r):
    "tumpukan berkas"
    for i in range(5):
        b.box(0.2, 0.01, 0.27, 0, 0.006 + i * 0.011, 0, "kertas:#fbf4e4", 0.002, rotate=(0, r.uniform(-0.14, 0.14), 0))


@prop("alat_tulis", [0.1, 0.2, 0.1])
def stationery(b, w, h, d, o, r):
    "wadah pensil"
    b.cylinder(0.038, 0.1, 0, 0.05, 0, "plastik:" + _w(o, "#e4572e"), round=0.005)
    for i in range(5):
        a = i * 1.25
        b.rod((math.cos(a) * 0.015, 0.06, math.sin(a) * 0.015), (math.cos(a) * 0.034, r.uniform(0.15, 0.19), math.sin(a) * 0.034), 0.005, "kayu:" + ["#f2a541", "#33658a", "#1f7a6b", "#d9503f", "#2b1f22"][i])


@prop("dispenser", [0.34, 1.35, 0.34])
def dispenser(b, w, h, d, o, r):
    "dispenser air dengan galon"
    b.box(w, 0.92, d, 0, 0.46, 0, "cat:#f2ead8", 0.022)
    b.box(w - 0.08, 0.2, 0.02, 0, 0.68, d / 2, "plastik:#4b4a55", 0.008)
    for x, c in ((-0.05, "#d9503f"), (0.05, "#33658a")):
        b.box(0.03, 0.04, 0.04, x, 0.74, d / 2 + 0.02, "plastik:" + c, 0.006)
    b.lathe([(0.04, 0.9), (0.05, 0.95), (0.13, 1.0), (0.138, 1.05), (0.138, 1.32), (0.12, 1.345), (0, 1.345)], 0, 0, 0, "plastik:#6fb3d2")


# --- plants and outdoors
def _leaf(b, r, n, length, y0, c, width=0.05):
    for i in range(n):
        a, e, p = i * 2.4 + r.uniform(-0.2, 0.2), r.uniform(0.45, 1.25), length * r.uniform(0.75, 1.1)
        b.leaf((0, y0, 0), a, e, p, width * r.uniform(0.85, 1.25), "daun:" + r.choice(c))


@prop("tanaman", [0.5, 0.75, 0.5])
def plant(b, w, h, d, o, r):
    "tanaman hias dalam pot"
    b.lathe([(0.02, 0.005), (0.085, 0.005), (0.12, 0.2), (0.135, 0.205), (0.135, 0.235), (0.11, 0.235), (0.1, 0.2), (0, 0.2)], 0, 0, 0, "tanah:" + _w(o, "#c8693f"))
    _leaf(b, r, 15, h * 0.68, 0.2, ["#3f8a55", "#2f7048", "#5ba363"], 0.055)


@prop("tanaman_tinggi", [0.8, 1.6, 0.8])
def tall_plant(b, w, h, d, o, r):
    "tanaman besar untuk mengisi sudut"
    b.lathe([(0.02, 0.005), (0.14, 0.005), (0.18, 0.3), (0.195, 0.305), (0.195, 0.345), (0.16, 0.345), (0.15, 0.3), (0, 0.3)], 0, 0, 0, "tanah:" + _w(o, "#8f5a7a"))
    for i in range(3):
        a = i * 2.1
        x, z, y = math.cos(a) * 0.07, math.sin(a) * 0.07, h * (0.5 + i * 0.1)
        b.rod((x * 0.3, 0.3, z * 0.3), (x, y, z), 0.016, "kayu:#7a5a38")
        for j in range(7):
            b.leaf((x, y, z), j * 0.9 + i, r.uniform(0.3, 1.1), h * r.uniform(0.28, 0.4), 0.075, "daun:" + r.choice(["#3f8a55", "#2f7048", "#5ba363"]))


@prop("pohon", [2.2, 3.6, 2.2], footprint=[0.4, 0.4])
def tree(b, w, h, d, o, r):
    "pohon rindang"
    b.lathe([(0.17, 0), (0.12, 0.15), (0.095, h * 0.35), (0.06, h * 0.62), (0, h * 0.62)], 0, 0, 0, "kulit:#7a5138", sides=12)
    for i in range(9):
        a = i * 2.4
        q = w * 0.27 * math.sqrt(i / 8)
        b.ball(w * r.uniform(0.2, 0.28), math.cos(a) * q, h * r.uniform(0.62, 0.84), math.sin(a) * q, "semak:" + _w(o, r.choice(["#5d9a4c", "#4c8a46", "#77ab55"])), flatness=0.84)


@prop("semak", [0.9, 0.6, 0.6])
def bush(b, w, h, d, o, r):
    "semak"
    for i in range(6):
        b.ball(h * r.uniform(0.34, 0.48), r.uniform(-w / 3, w / 3), h * r.uniform(0.3, 0.5), r.uniform(-d / 5, d / 5), "semak:" + r.choice(["#5d9a4c", "#4c8a46", "#77ab55"]), flatness=0.9)


@prop("lampu_jalan", [0.5, 3.2, 0.4], lamps=(2.6, 1.2))
def street_lamp(b, w, h, d, o, r):
    "tiang lampu jalan"
    c = "logam:" + _w(o, "#3f5d57")
    b.lathe([(0.11, 0), (0.1, 0.12), (0.045, 0.18), (0.035, h - 0.5), (0, h - 0.5)], 0, 0, 0, c, sides=12)
    b.lathe([(0.05, h - 0.5), (0.13, h - 0.42), (0.16, h - 0.16), (0.03, h), (0, h)], 0, 0, 0, c, sides=6)
    b.ball(0.1, 0, h - 0.56, 0, "pancar:#ffe2a0")


@prop("pagar", [2.0, 0.9, 0.08])
def fence(b, w, h, d, o, r):
    "pagar kayu"
    c = "kayu:" + _w(o, "#f0e2c2")
    for y in (0.25, 0.65):
        b.box(w, 0.07, 0.03, 0, y, -0.02, c, 0.006)
    n = round(w / 0.17)
    for i in range(n):
        b.box(0.1, h * r.uniform(0.94, 1.0), 0.025, -w / 2 + (i + 0.5) * w / n, h / 2, 0.01, c, 0.01)


@prop("bangku_taman", [1.4, 0.85, 0.5], seat=0.45)
def park_bench(b, w, h, d, o, r):
    "bangku taman bersandaran"
    c = "kayu:" + _w(o, "#a8683c")
    for i in range(4):
        b.box(w, 0.03, 0.09, 0, 0.44, -0.14 + i * 0.105, c, 0.008)
    for y in (0.6, 0.72, 0.83):
        b.box(w, 0.085, 0.028, 0, y, -0.22, c, 0.008)
    for x in (-1, 1):
        b.box(0.05, 0.43, 0.4, x * (w / 2 - 0.12), 0.215, 0, "logam:#3f5d57", 0.01)
        b.box(0.05, 0.5, 0.04, x * (w / 2 - 0.12), 0.64, -0.24, "logam:#3f5d57", 0.008)


@prop("rumah", [3.0, 3.4, 1.2])
def house(b, w, h, d, o, r):
    "muka rumah untuk latar belakang"
    c = "plester:" + _w(o, "#e8b27a")
    t = h * 0.68
    b.box(w, t, d, 0, t / 2, 0, c, 0.014)
    b.roof(w + 0.4, h - t, d + 0.5, 0, t, 0, "genteng:" + _w(o, "#b5503a", "roof"))
    b.box(0.8, 1.65, 0.05, -w * 0.22, 0.83, d / 2 + 0.01, "kayu:" + _w(o, "#1f7a6b", "door"), 0.01)
    b.box(0.92, 1.75, 0.03, -w * 0.22, 0.87, d / 2 + 0.002, "kayu:#f0dfb8", 0.008)
    b.box(0.92, 0.9, 0.06, w * 0.22, 1.35, d / 2 + 0.01, "kayu:#f0dfb8", 0.01)
    b.box(0.78, 0.76, 0.03, w * 0.22, 1.35, d / 2 + 0.032, "pancar_malam:#8fb7c2", 0.004)
    for s in ("x", "y"):
        b.box(*((0.035, 0.78, 0.04) if s == "x" else (0.8, 0.035, 0.04)), w * 0.22, 1.35, d / 2 + 0.04, "kayu:#f0dfb8", 0.004)
    b.box(w + 0.04, 0.3, 0.05, 0, 0.15, d / 2 + 0.012, "plester:" + _w(o, "#a8683c", "bottom"), 0.008)


@prop("batu", [0.6, 0.4, 0.5], surface=0.34)
def stone(b, w, h, d, o, r):
    "batu besar"
    for i in range(4):
        b.ball(w * r.uniform(0.24, 0.36), r.uniform(-w / 6, w / 6), h * 0.36, r.uniform(-d / 7, d / 7), "batu:" + _w(o, "#9a9088"), flatness=h / w * r.uniform(0.95, 1.2), roughness=0.12)


@prop("karpet", [1.8, 0.015, 1.2], see_through=True)
def carpet(b, w, h, d, o, r):
    "karpet"
    b.box(w, 0.012, d, 0, 0.007, 0, "kain:" + _w(o, "#7a3b5e"), 0.004)
    b.box(w - 0.2, 0.004, d - 0.2, 0, 0.0145, 0, "kotak:" + _w(o, "#d08a4a", "pattern"), 0.001)


# --- science fiction
@prop("konsol", [1.5, 1.0, 0.6], surface=0.86)
def console(b, w, h, d, o, r):
    "meja kendali penuh tombol"
    c = "cat:" + _w(o, "#d8cdb6")
    b.box(w, 0.74, d - 0.14, 0, 0.37, -0.05, c, 0.03)
    b.box(w, 0.07, d, 0, 0.8, 0.02, c, 0.022, rotate=(0.22, 0, 0))
    for i in range(22):
        x, z = -w / 2 + 0.12 + (i % 11) * (w - 0.24) / 10, -0.08 + (i // 11) * 0.16
        b.cylinder(0.026, 0.025, x, 0.852 - z * 0.21, z + 0.03, "pancar:" + r.choice(["#ff7a4d", "#ffd05c", "#7fe0c0", "#8fd3ff"]), round=0.006)
    b.rod((0, 0.84, 0.05), (0.03, 1.0, 0.0), 0.014, "logam:#4b4a55")
    b.ball(0.035, 0.03, 1.0, 0.0, "plastik:#e4572e")


@prop("kursi_pilot", [0.62, 1.2, 0.64], seat=0.5)
def pilot_chair(b, w, h, d, o, r):
    "kursi pilot"
    k = "kain:" + _w(o, "#e4572e")
    b.cylinder(0.07, 0.36, 0, 0.18, 0, "logam:#4b4a55")
    b.cylinder(0.24, 0.04, 0, 0.02, 0, "logam:#4b4a55", round=0.012)
    b.box(0.54, 0.13, 0.52, 0, 0.44, 0.02, k, 0.05)
    b.box(0.5, 0.58, 0.13, 0, 0.78, -0.25, k, 0.055)
    b.box(0.3, 0.16, 0.11, 0, 1.13, -0.27, k, 0.045)
    for x in (-1, 1):
        b.box(0.08, 0.06, 0.4, x * 0.3, 0.64, 0, "cat:#d8cdb6", 0.022)


@prop("jendela_bulat", [1.2, 1.2, 0.16], see_through=True)
def round_window(b, w, h, d, o, r):
    "jendela bundar kapal, dinding di belakangnya berlubang"
    b.ring(w / 2 - 0.06, 0.07, 0, h / 2, 0.02, "logam:" + _w(o, "#c9b88f"))
    for i in range(12):
        a = i * math.tau / 12
        b.ball(0.022, math.cos(a) * (w / 2 - 0.05), h / 2 + math.sin(a) * (w / 2 - 0.05), 0.09, "logam:#8b7f68")


@prop("pipa", [0.3, 2.6, 0.2], see_through=True)
def pipe(b, w, h, d, o, r):
    "pipa di dinding"
    c = "logam:" + _w(o, "#b5765a")
    for x in (-0.08, 0.05):
        b.cylinder(0.04, h, x, h / 2, 0, c)
        for y in (0.4, 1.3, 2.2):
            b.cylinder(0.055, 0.05, x, y * h / 2.6, 0, "logam:#7a6a58", round=0.008)
    b.ring(0.07, 0.012, 0.05, h * 0.42, 0.09, "plastik:#e4572e")


@prop("tabung_kaca", [0.7, 2.2, 0.7])
def glass_tube(b, w, h, d, o, r):
    "tabung percobaan berisi cairan bercahaya"
    b.cylinder(w / 2, 0.24, 0, 0.12, 0, "logam:#6a6570", round=0.02)
    b.cylinder(w / 2, 0.2, 0, h - 0.1, 0, "logam:#6a6570", round=0.02)
    b.cylinder(w / 2 - 0.09, h - 0.46, 0, h / 2, 0, "pancar:" + _w(o, "#6fd6b4"))
    for i in range(4):
        a = i * math.pi / 2 + 0.78
        b.rod((math.cos(a) * 0.31, 0.2, math.sin(a) * 0.31), (math.cos(a) * 0.31, h - 0.2, math.sin(a) * 0.31), 0.018, "logam:#8b8580")


def random_for(name: str) -> random.Random:
    return random.Random("katalog/" + name)
