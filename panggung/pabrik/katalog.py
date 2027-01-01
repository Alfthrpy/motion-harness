"""Katalog benda set. Tiap benda digambar lewat perakit abstrak `b`, tanpa bergantung pada Blender.

Satuan meter, titik (0, 0, 0) di tengah alas, y ke atas, depan = +z. Bahan ditulis "tekstur:#warna".
ukuran = [lebar, tinggi, dalam]; permukaan = tinggi bidang untuk menaruh; dudukan = tinggi duduk;
tembus = boleh ditindih benda lain (karpet, tirai, gambar).
"""
import math
import random

KATALOG: dict[str, dict] = {}


def benda(nama, ukuran, **lain):
    def simpan(f):
        KATALOG[nama] = {"ukuran": ukuran, "gambar": f, "guna": (f.__doc__ or nama.replace("_", " ")).strip(), **lain}
        return f
    return simpan


def _w(o, bawaan, kunci="warna"):
    return o.get(kunci, bawaan)


def _kaki(b, w, h, d, t, bahan, masuk=0.05):
    for x in (-1, 1):
        for z in (-1, 1):
            b.kotak(t, h, t, x * (w / 2 - t / 2 - masuk), h / 2, z * (d / 2 - t / 2 - masuk), bahan, 0.008)


@benda("_orang", [0.5, 1.7, 0.4])
def _orang(b, w, h, d, o, r):
    pass


# --- meja dan dudukan
@benda("meja", [1.1, 0.74, 0.65])
def meja(b, w, h, d, o, r):
    "meja kayu biasa"
    k = "kayu:" + _w(o, "#8a5230")
    b.kotak(w, 0.05, d, 0, h - 0.025, 0, k, 0.014)
    b.kotak(w - 0.16, 0.09, d - 0.14, 0, h - 0.1, 0, k, 0.006)
    _kaki(b, w, h - 0.05, d, 0.065, k)


@benda("meja_panjang", [2.2, 0.76, 0.7])
def meja_panjang(b, w, h, d, o, r):
    "meja warung panjang dengan taplak plastik"
    k = "kayu:" + _w(o, "#7a4630")
    b.kotak(w, 0.05, d, 0, h - 0.03, 0, k, 0.014)
    b.kotak(w - 0.06, 0.012, d + 0.01, 0, h + 0.002 - 0.006, 0, "kotak:" + _w(o, "#d9503f", "taplak"), 0.004)
    b.kotak(w - 0.06, 0.14, 0.008, 0, h - 0.07, d / 2 + 0.004, "kotak:" + _w(o, "#d9503f", "taplak"), 0.002)
    _kaki(b, w, h - 0.05, d, 0.07, k)


@benda("meja_bulat", [0.8, 0.74, 0.8])
def meja_bulat(b, w, h, d, o, r):
    "meja bundar kecil"
    k = "kayu:" + _w(o, "#a8683c")
    b.tabung(w / 2, 0.045, 0, h - 0.022, 0, k, bulat=0.012)
    b.tabung(0.045, h - 0.08, 0, (h - 0.05) / 2, 0, "logam:#3c3a40")
    b.tabung(0.25, 0.03, 0, 0.015, 0, "logam:#3c3a40", bulat=0.01)


@benda("meja_kantor", [1.4, 0.74, 0.7])
def meja_kantor(b, w, h, d, o, r):
    "meja kerja dengan laci dan penutup depan"
    b.kotak(w, 0.04, d, 0, h - 0.02, 0, "kayu:#b97a48", 0.012)
    c = "cat:" + _w(o, "#1f7a6b")
    b.kotak(w - 0.06, h - 0.14, 0.03, 0, h / 2 + 0.03, d / 2 - 0.06, c, 0.006)
    b.kotak(0.38, h - 0.06, d - 0.1, w / 2 - 0.22, (h - 0.06) / 2 + 0.01, -0.02, c, 0.01)
    for i in range(3):
        b.kotak(0.33, 0.17, 0.02, w / 2 - 0.22, 0.14 + i * 0.2, -d / 2 + 0.03, c, 0.008)
    b.kotak(0.04, h - 0.05, d - 0.12, -w / 2 + 0.05, (h - 0.05) / 2, 0, "logam:#2e2c33", 0.006)


@benda("meja_rendah", [1.0, 0.36, 0.55])
def meja_rendah(b, w, h, d, o, r):
    "meja tamu"
    k = "kayu:" + _w(o, "#93572f")
    b.kotak(w, 0.045, d, 0, h - 0.022, 0, k, 0.014)
    b.kotak(w - 0.15, 0.02, d - 0.12, 0, 0.13, 0, k, 0.006)
    _kaki(b, w, h - 0.04, d, 0.055, k)


@benda("kursi", [0.44, 0.9, 0.46], dudukan=0.45)
def kursi(b, w, h, d, o, r):
    "kursi kayu bersandaran"
    k = "kayu:" + _w(o, "#9a5b34")
    b.kotak(w, 0.04, d, 0, 0.43, 0, k, 0.012)
    _kaki(b, w, 0.42, d, 0.045, k, 0.01)
    for x in (-1, 1):
        b.kotak(0.042, h - 0.42, 0.04, x * (w / 2 - 0.03), 0.42 + (h - 0.42) / 2, -d / 2 + 0.03, k, 0.01)
    for y in (0.62, 0.76, h - 0.05):
        b.kotak(w - 0.07, 0.06, 0.022, 0, y, -d / 2 + 0.03, k, 0.008)


@benda("kursi_plastik", [0.5, 0.82, 0.5], dudukan=0.44)
def kursi_plastik(b, w, h, d, o, r):
    "kursi plastik warung"
    k = "plastik:" + _w(o, "#d9503f")
    b.kotak(w - 0.04, 0.035, d - 0.06, 0, 0.425, 0, k, 0.016)
    for x in (-1, 1):
        for z in (-1, 1):
            b.batang((x * 0.18, 0.42, z * 0.17), (x * 0.225, 0, z * 0.22), 0.022, k)
        b.batang((x * 0.215, 0.43, -0.2), (x * 0.2, h - 0.03, -0.24), 0.02, k)
        b.batang((x * 0.225, 0.64, -0.2), (x * 0.235, 0.63, 0.17), 0.018, k)
        b.batang((x * 0.235, 0.63, 0.17), (x * 0.2, 0.43, 0.2), 0.018, k)
    for i in range(5):
        b.kotak(0.045, 0.3, 0.016, -0.14 + i * 0.07, 0.62, -0.225, k, 0.006)
    b.kotak(w - 0.08, 0.05, 0.03, 0, h - 0.03, -0.24, k, 0.014)


@benda("bangku", [1.3, 0.44, 0.3], dudukan=0.44)
def bangku(b, w, h, d, o, r):
    "bangku panjang tanpa sandaran"
    k = "kayu:" + _w(o, "#8a5230")
    b.kotak(w, 0.045, d, 0, h - 0.022, 0, k, 0.012)
    for x in (-1, 1):
        b.kotak(0.05, h - 0.04, d - 0.04, x * (w / 2 - 0.14), (h - 0.04) / 2, 0, k, 0.01)
    b.kotak(w - 0.3, 0.06, 0.03, 0, 0.18, 0, k, 0.006)


@benda("kursi_kantor", [0.56, 1.0, 0.56], dudukan=0.48)
def kursi_kantor(b, w, h, d, o, r):
    "kursi kantor beroda"
    k = "kain:" + _w(o, "#d1642f")
    b.kotak(0.5, 0.09, 0.48, 0, 0.46, 0, k, 0.035)
    b.kotak(0.46, 0.46, 0.08, 0, 0.76, -0.23, k, 0.035)
    b.tabung(0.03, 0.34, 0, 0.25, 0, "logam:#2e2c33")
    for i in range(5):
        a = i * math.tau / 5
        b.batang((0, 0.09, 0), (math.sin(a) * 0.24, 0.06, math.cos(a) * 0.24), 0.02, "logam:#2e2c33")
        b.bola(0.032, math.sin(a) * 0.25, 0.035, math.cos(a) * 0.25, "plastik:#1f1d22")


@benda("sofa", [1.7, 0.8, 0.8], dudukan=0.42)
def sofa(b, w, h, d, o, r):
    "sofa dua dudukan"
    k = "kain:" + _w(o, "#33658a")
    b.kotak(w, 0.24, d - 0.06, 0, 0.2, 0, k, 0.04)
    b.kotak(w - 0.1, 0.5, 0.2, 0, 0.54, -d / 2 + 0.12, k, 0.07)
    for x in (-1, 1):
        b.kotak(0.2, 0.42, d - 0.06, x * (w / 2 - 0.1), 0.38, 0, k, 0.07)
        b.kotak(w / 2 - 0.22, 0.14, d - 0.28, x * (w / 4 - 0.1), 0.37, 0.07, k, 0.05)
        b.tabung(0.025, 0.08, x * (w / 2 - 0.12), 0.04, d / 2 - 0.12, "kayu:#5a3526")
    b.kotak(0.36, 0.34, 0.12, -w / 2 + 0.42, 0.6, -0.1, "kain:" + _w(o, "#f2a541", "bantal"), 0.05, putar=(0.25, 0.2, 0.1))


@benda("kasur", [1.1, 0.95, 2.0], dudukan=0.48)
def kasur(b, w, h, d, o, r):
    "tempat tidur tunggal"
    b.kotak(w, 0.16, d, 0, 0.2, 0, "kayu:#8a5230", 0.014)
    b.kotak(w, h, 0.06, 0, h / 2, -d / 2 + 0.03, "kayu:#8a5230", 0.02)
    b.kotak(w - 0.05, 0.2, d - 0.1, 0, 0.37, 0.02, "kain:#f4ead6", 0.06)
    b.kotak(w + 0.02, 0.1, d * 0.6, 0, 0.45, d * 0.18, "kotak:" + _w(o, "#7a3b5e"), 0.045)
    b.kotak(0.6, 0.13, 0.36, 0, 0.52, -d / 2 + 0.3, "kain:#fbf4e4", 0.055)


# --- penyimpanan
@benda("rak", [1.1, 1.7, 0.34], permukaan=1.7)
def rak(b, w, h, d, o, r):
    "rak terbuka berisi barang warung"
    k = "kayu:" + _w(o, "#8a5230")
    for x in (-1, 1):
        b.kotak(0.04, h, d, x * (w / 2 - 0.02), h / 2, 0, k, 0.008)
    b.kotak(w, h, 0.015, 0, h / 2, -d / 2 + 0.01, k, 0.003)
    warna = ["#e4572e", "#f2a541", "#1f7a6b", "#33658a", "#f4ead6", "#7a3b5e", "#c9d36b"]
    n = max(2, round(h / 0.38))
    for i in range(n + 1):
        y = 0.06 + i * (h - 0.09) / n
        b.kotak(w - 0.04, 0.028, d - 0.01, 0, y, 0, k, 0.005)
        x = -w / 2 + 0.1
        while i < n and x < w / 2 - 0.1:
            t, lb = r.uniform(0.12, min(0.25, (h - 0.09) / n - 0.08)), r.uniform(0.07, 0.13)
            c = r.choice(warna)
            if r.random() < 0.55:
                b.tabung(lb / 2, t, x + lb / 2, y + 0.014 + t / 2, r.uniform(-0.03, 0.05), "plastik:" + c, bulat=0.01)
                b.tabung(lb / 2 * 0.8, 0.025, x + lb / 2, y + 0.02 + t, 0.02, "plastik:" + r.choice(warna), bulat=0.006)
            else:
                b.kotak(lb, t, 0.14, x + lb / 2, y + 0.014 + t / 2, r.uniform(-0.02, 0.04), "kertas:" + c, 0.008)
            x += lb + r.uniform(0.01, 0.07)


@benda("rak_buku", [0.9, 1.8, 0.3], permukaan=1.8)
def rak_buku(b, w, h, d, o, r):
    "rak penuh buku"
    k = "kayu:" + _w(o, "#6f4028")
    for x in (-1, 1):
        b.kotak(0.035, h, d, x * (w / 2 - 0.018), h / 2, 0, k, 0.006)
    b.kotak(w, h, 0.012, 0, h / 2, -d / 2 + 0.008, k, 0.002)
    n = round(h / 0.34)
    for i in range(n + 1):
        y = 0.05 + i * (h - 0.07) / n
        b.kotak(w - 0.03, 0.025, d, 0, y, 0, k, 0.004)
        if i < n:
            _buku(b, -w / 2 + 0.05, w / 2 - 0.06, y + 0.013, (h - 0.07) / n - 0.06, r)


def _buku(b, x, sampai, y, tinggi, r):
    while x < sampai:
        t, lb = tinggi * r.uniform(0.68, 0.98), r.uniform(0.022, 0.05)
        if r.random() < 0.08:
            x += 0.07
            continue
        b.kotak(lb, t, 0.19, x + lb / 2, y + t / 2, 0.02, "kertas:" + r.choice(["#b8472f", "#e0a13c", "#27695d", "#2f5878", "#6b3452", "#efe0bd", "#4b4a55"]), 0.005, putar=(0, 0, r.choice([0, 0, 0, 0, 0.09])))
        x += lb + 0.003


@benda("lemari", [1.0, 1.9, 0.5], permukaan=1.9)
def lemari(b, w, h, d, o, r):
    "lemari dua pintu"
    k = "kayu:" + _w(o, "#9a5b34")
    b.kotak(w, h - 0.06, d, 0, h / 2 + 0.03, 0, k, 0.014)
    b.kotak(w + 0.05, 0.05, d + 0.04, 0, h - 0.02, 0, k, 0.012)
    for x in (-1, 1):
        b.kotak(w / 2 - 0.05, h - 0.22, 0.022, x * w / 4, h / 2, d / 2 + 0.008, k, 0.01)
        b.kotak(w / 2 - 0.2, h / 2 - 0.24, 0.012, x * w / 4, h * 0.73, d / 2 + 0.022, k, 0.008)
        b.kotak(w / 2 - 0.2, h / 2 - 0.24, 0.012, x * w / 4, h * 0.27, d / 2 + 0.022, k, 0.008)
        b.bola(0.02, x * 0.05, h * 0.5, d / 2 + 0.035, "logam:#d8a94a")


@benda("etalase", [1.3, 1.05, 0.5], permukaan=1.05)
def etalase(b, w, h, d, o, r):
    "lemari kaca berisi makanan"
    c = "cat:" + _w(o, "#1f7a6b")
    b.kotak(w, 0.45, d, 0, 0.225, 0, c, 0.012)
    b.kotak(w, 0.045, d, 0, h - 0.022, 0, "kayu:#8a5230", 0.01)
    for x in (-1, 1):
        for z in (-1, 1):
            b.kotak(0.035, h - 0.48, 0.035, x * (w / 2 - 0.02), 0.45 + (h - 0.48) / 2, z * (d / 2 - 0.02), c, 0.006)
    b.kotak(w - 0.06, 0.02, d - 0.06, 0, 0.72, 0, "kayu:#c08a55", 0.004)
    for y in (0.46, 0.735):
        for i in range(4):
            x = -w / 2 + 0.2 + i * (w - 0.4) / 3
            b.tabung(0.11, 0.02, x, y + 0.012, 0.03, "keramik:#fbf4e4", bulat=0.008)
            for j in range(5):
                a = j * 1.3 + i
                b.bola(0.035, x + math.cos(a) * 0.05, y + 0.045 + (j % 2) * 0.02, 0.03 + math.sin(a) * 0.05, "makanan:" + ["#d98a3d", "#b85a2a", "#e6b84f", "#8f4a26"][(i + int(y * 10)) % 4], gepeng=0.7)
    b.kaca(w - 0.04, h - 0.5, 0.012, 0, 0.45 + (h - 0.48) / 2, d / 2 - 0.012)


@benda("kulkas", [0.66, 1.7, 0.64], permukaan=1.7)
def kulkas(b, w, h, d, o, r):
    "kulkas dua pintu dengan magnet"
    c = "cat:" + _w(o, "#e8e0cc")
    b.kotak(w, h - 0.05, d - 0.05, 0, h / 2 + 0.02, -0.02, c, 0.03)
    b.kotak(w - 0.01, h * 0.62, 0.05, 0, h * 0.33 + 0.05, d / 2 - 0.03, c, 0.022)
    b.kotak(w - 0.01, h * 0.3, 0.05, 0, h * 0.82 + 0.015, d / 2 - 0.03, c, 0.022)
    for y, t in ((h * 0.5, 0.3), (h * 0.76, 0.16)):
        b.kotak(0.025, t, 0.03, -w / 2 + 0.07, y, d / 2 + 0.015, "logam:#9a948c", 0.01)
    for i in range(4):
        b.kotak(0.05, 0.05, 0.01, r.uniform(-0.1, 0.22), h * r.uniform(0.35, 0.6), d / 2 + 0.002, "plastik:" + r.choice(["#e4572e", "#f2a541", "#33658a"]), 0.004, putar=(0, 0, r.uniform(-0.3, 0.3)))


@benda("laci", [0.5, 0.6, 0.45], permukaan=0.6)
def laci(b, w, h, d, o, r):
    "meja laci kecil"
    k = "kayu:" + _w(o, "#9a5b34")
    b.kotak(w, h, d, 0, h / 2, 0, k, 0.014)
    for i in range(3):
        y = h * (0.18 + i * 0.3)
        b.kotak(w - 0.06, h * 0.26, 0.02, 0, y, d / 2 + 0.006, k, 0.008)
        b.bola(0.016, 0, y, d / 2 + 0.025, "logam:#d8a94a")


# --- dapur dan warung
@benda("kompor", [0.7, 0.22, 0.4], permukaan=0.2)
def kompor(b, w, h, d, o, r):
    "kompor gas dua tungku"
    b.kotak(w, 0.12, d, 0, 0.07, 0, "logam:#8f8a84", 0.014)
    for x in (-0.17, 0.17):
        b.tabung(0.1, 0.02, x, 0.14, 0, "logam:#2e2c33")
        for i in range(4):
            a = i * math.pi / 2 + 0.78
            b.batang((x + math.cos(a) * 0.05, 0.17, math.sin(a) * 0.05), (x + math.cos(a) * 0.13, 0.17, math.sin(a) * 0.13), 0.01, "logam:#2e2c33")
        b.tabung(0.022, 0.03, x, 0.08, d / 2 + 0.01, "plastik:#1f1d22", putar=(math.pi / 2, 0, 0))


@benda("wajan", [0.56, 0.16, 0.42])
def wajan(b, w, h, d, o, r):
    "wajan bergagang"
    b.putar([(0.02, 0.01), (0.12, 0.02), (0.19, 0.08), (0.205, 0.13), (0.195, 0.13), (0.17, 0.08), (0.02, 0.03)], 0, 0, 0, "logam:#34313a")
    b.batang((0.19, 0.12, 0), (0.36, 0.15, 0), 0.014, "kayu:#5a3526")
    b.tabung(0.16, 0.01, 0, 0.085, 0, "makanan:#d98a3d")


@benda("panci", [0.36, 0.28, 0.3], permukaan=0.27)
def panci(b, w, h, d, o, r):
    "panci dengan tutup"
    c = "logam:" + _w(o, "#b9b3aa")
    b.tabung(0.14, 0.19, 0, 0.1, 0, c, bulat=0.014)
    b.putar([(0, 0.245), (0.06, 0.24), (0.145, 0.2), (0.145, 0.19), (0, 0.19)], 0, 0, 0, c)
    b.bola(0.02, 0, 0.262, 0, "plastik:#1f1d22")
    for x in (-1, 1):
        b.kotak(0.05, 0.02, 0.06, x * 0.16, 0.15, 0, "plastik:#1f1d22", 0.008)


@benda("teko", [0.34, 0.3, 0.22])
def teko(b, w, h, d, o, r):
    "teko blirik"
    c = "keramik:" + _w(o, "#3d7f8c")
    b.putar([(0.02, 0.01), (0.1, 0.01), (0.115, 0.07), (0.1, 0.15), (0.065, 0.2), (0.03, 0.215), (0, 0.22)], 0, 0, 0, c)
    b.bola(0.018, 0, 0.235, 0, "plastik:#1f1d22")
    b.batang((0.09, 0.09, 0), (0.17, 0.19, 0), 0.018, c)
    b.busur((-0.08, 0.17, 0), (0.06, 0.19, 0), 0.11, 0.01, "logam:#2e2c33")


@benda("termos", [0.18, 0.42, 0.18])
def termos(b, w, h, d, o, r):
    "termos air panas bermotif"
    c = "bunga:" + _w(o, "#d9503f")
    b.tabung(0.075, 0.3, 0, 0.155, 0, c, bulat=0.01)
    b.tabung(0.078, 0.02, 0, 0.02, 0, "logam:#b9b3aa")
    b.putar([(0.075, 0.305), (0.05, 0.345), (0.05, 0.4), (0, 0.405)], 0, 0, 0, "plastik:#f4ead6")
    b.busur((-0.075, 0.27, 0), (0.075, 0.27, 0), 0.12, 0.008, "logam:#b9b3aa")


@benda("toples", [0.46, 0.26, 0.18])
def toples(b, w, h, d, o, r):
    "tiga toples kerupuk dan permen"
    for i, c in enumerate(["#e6b84f", "#e4572e", "#c9d36b"]):
        x = -0.15 + i * 0.15
        b.tabung(0.062, 0.17, x, 0.09, 0, "makanan:" + c, bulat=0.014)
        b.tabung(0.056, 0.035, x, 0.195, 0, "plastik:" + ["#d9503f", "#33658a", "#1f7a6b"][i], bulat=0.008)


@benda("gelas_deret", [0.42, 0.13, 0.2])
def gelas_deret(b, w, h, d, o, r):
    "gelas bersih berjajar"
    for i in range(8):
        b.putar([(0.022, 0.002), (0.03, 0.002), (0.037, 0.11), (0.032, 0.11), (0.024, 0.01), (0, 0.01)], -0.15 + (i % 4) * 0.1, 0, -0.05 + (i // 4) * 0.1, "keramik:#dfeee8")


@benda("piring_tumpuk", [0.26, 0.14, 0.26], permukaan=0.13)
def piring_tumpuk(b, w, h, d, o, r):
    "tumpukan piring"
    for i in range(7):
        b.putar([(0.02, 0), (0.06, 0), (0.12, 0.018), (0.12, 0.022), (0.05, 0.008), (0, 0.008)], r.uniform(-0.006, 0.006), i * 0.014, r.uniform(-0.006, 0.006), "keramik:" + ("#fbf4e4" if i % 3 else "#9cc4bd"))


@benda("galon", [0.3, 0.5, 0.3], permukaan=0.5)
def galon(b, w, h, d, o, r):
    "galon air"
    b.putar([(0.02, 0.005), (0.13, 0.005), (0.138, 0.03), (0.138, 0.13), (0.128, 0.15), (0.138, 0.17), (0.138, 0.3), (0.12, 0.38), (0.04, 0.43), (0.04, 0.48), (0, 0.48)], 0, 0, 0, "plastik:#6fb3d2")
    b.tabung(0.043, 0.03, 0, 0.485, 0, "plastik:#33658a", bulat=0.006)


@benda("krat", [0.44, 0.3, 0.34], permukaan=0.24)
def krat(b, w, h, d, o, r):
    "krat minuman botol"
    c = "plastik:" + _w(o, "#d9503f")
    for y in (0.03, 0.12, 0.21):
        for z in (-1, 1):
            b.kotak(w, 0.05, 0.02, 0, y, z * (d / 2 - 0.01), c, 0.006)
        for x in (-1, 1):
            b.kotak(0.02, 0.05, d, x * (w / 2 - 0.01), y, 0, c, 0.006)
    for x in (-1, 1):
        for z in (-1, 1):
            b.kotak(0.03, 0.24, 0.03, x * (w / 2 - 0.015), 0.12, z * (d / 2 - 0.015), c, 0.006)
    for i in range(12):
        b.putar([(0.03, 0.01), (0.03, 0.15), (0.013, 0.2), (0.013, 0.27), (0, 0.27)], -0.15 + (i % 4) * 0.1, 0, -0.1 + (i // 4) * 0.1, "plastik:" + ["#3f7a4a", "#6b3a24"][i % 2], sisi=10)


@benda("kardus", [0.42, 0.34, 0.34], permukaan=0.34)
def kardus(b, w, h, d, o, r):
    "kardus berlakban"
    c = "kardus:" + _w(o, "#c4935a")
    b.kotak(w, h, d, 0, h / 2, 0, c, 0.008)
    b.kotak(0.06, 0.004, d + 0.006, 0, h, 0, "kertas:#e8d6ae", 0.001)
    b.kotak(0.06, 0.1, 0.004, 0, h - 0.05, d / 2 + 0.001, "kertas:#e8d6ae", 0.001)


@benda("ember", [0.32, 0.3, 0.32])
def ember(b, w, h, d, o, r):
    "ember"
    b.putar([(0.02, 0.005), (0.1, 0.005), (0.145, 0.27), (0.155, 0.275), (0.155, 0.29), (0.135, 0.29), (0.095, 0.02), (0, 0.02)], 0, 0, 0, "plastik:" + _w(o, "#33658a"))
    b.busur((-0.145, 0.27, 0), (0.145, 0.27, 0), -0.09, 0.006, "logam:#9a948c")


@benda("tong_sampah", [0.34, 0.5, 0.34])
def tong_sampah(b, w, h, d, o, r):
    "tempat sampah"
    c = "plastik:" + _w(o, "#4f6b52")
    b.putar([(0.02, 0.01), (0.12, 0.01), (0.155, 0.42), (0, 0.42)], 0, 0, 0, c)
    b.putar([(0.165, 0.42), (0.165, 0.45), (0.1, 0.49), (0, 0.5)], 0, 0, 0, c)


@benda("gerobak", [1.5, 2.1, 0.8], permukaan=0.95)
def gerobak(b, w, h, d, o, r):
    "gerobak makanan beratap"
    c = "cat:" + _w(o, "#d9503f")
    b.kotak(w, 0.5, d - 0.1, 0, 0.68, 0, c, 0.014)
    b.kotak(w + 0.06, 0.05, d, 0, 0.93, 0, "kayu:#c08a55", 0.01)
    b.kotak(w - 0.1, 0.08, 0.02, 0, 0.76, d / 2 - 0.04, "cat:#f4ead6", 0.006)
    for x in (-1, 1):
        b.kotak(0.045, 1.0, 0.045, x * (w / 2 - 0.05), 1.43, d / 2 - 0.1, "kayu:#8a5230", 0.008)
        b.kotak(0.045, 1.0, 0.045, x * (w / 2 - 0.05), 1.43, -d / 2 + 0.1, "kayu:#8a5230", 0.008)
        b.tabung(0.24, 0.05, x * (w / 2 - 0.3), 0.24, d / 2 - 0.06, "plastik:#2b2930", putar=(math.pi / 2, 0, 0), bulat=0.012)
        b.tabung(0.09, 0.07, x * (w / 2 - 0.3), 0.24, d / 2 - 0.06, "logam:#d8a94a", putar=(math.pi / 2, 0, 0))
    n = 8
    for i in range(n):
        b.kotak((w + 0.24) / n, 0.04, d + 0.3, -(w + 0.24) / 2 + (i + 0.5) * (w + 0.24) / n, 1.98, 0, "kain:" + ("#f4ead6" if i % 2 else _w(o, "#d9503f")), 0.008, putar=(0.1, 0, 0))
        b.kotak((w + 0.24) / n - 0.01, 0.16, 0.02, -(w + 0.24) / 2 + (i + 0.5) * (w + 0.24) / n, 1.84, d / 2 + 0.145, "kain:" + ("#f4ead6" if i % 2 else _w(o, "#d9503f")), 0.008)


@benda("kotak_sayur", [0.6, 0.34, 0.42], permukaan=0.3)
def kotak_sayur(b, w, h, d, o, r):
    "peti kayu berisi sayur atau buah; isi: tomat, jeruk, kol, terong, cabai"
    k = "kayu:#b98250"
    for y in (0.05, 0.14):
        for z in (-1, 1):
            b.kotak(w, 0.07, 0.016, 0, y, z * (d / 2 - 0.01), k, 0.004)
        for x in (-1, 1):
            b.kotak(0.016, 0.07, d, x * (w / 2 - 0.01), y, 0, k, 0.004)
    b.kotak(w - 0.03, 0.1, d - 0.03, 0, 0.09, 0, "kayu:#6f4028", 0.003)
    c, j = {"tomat": ("#dd4a33", 0.05), "jeruk": ("#f0973a", 0.05), "kol": ("#a9c76a", 0.085), "terong": ("#6a3a72", 0.05), "cabai": ("#d63a2a", 0.032)}.get(o.get("isi", "tomat"), ("#dd4a33", 0.05))
    for i in range(int(0.13 / (j * j * 2.1))):
        b.bola(j * r.uniform(0.88, 1.1), r.uniform(-w / 2 + j + 0.02, w / 2 - j - 0.02), 0.16 + r.uniform(0, 0.055), r.uniform(-d / 2 + j + 0.02, d / 2 - j - 0.02), "makanan:" + c, gepeng=r.uniform(0.82, 1.0))


@benda("tenda", [2.4, 2.4, 1.6], tembus=True)
def tenda(b, w, h, d, o, r):
    "atap tenda pasar bergaris dengan empat tiang"
    for x in (-1, 1):
        for z, t in ((-1, h - 0.1), (1, h - 0.45)):
            b.batang((x * (w / 2 - 0.06), 0, z * (d / 2 - 0.06)), (x * (w / 2 - 0.06), t, z * (d / 2 - 0.06)), 0.026, "kayu:#a8683c")
    n = 10
    miring = math.atan2(0.35, d)
    for i in range(n):
        c = "kain:" + (_w(o, "#33658a") if i % 2 else "#f4ead6")
        x = -w / 2 + (i + 0.5) * w / n
        b.kotak(w / n, 0.025, math.hypot(d + 0.3, 0.4), x, h - 0.25, 0.05, c, 0.004, putar=(miring, 0, 0))
        b.kotak(w / n - 0.012, 0.18, 0.016, x, h - 0.53, d / 2 + 0.19, c, 0.006)


# --- dinding dan gantungan
@benda("jam", [0.42, 0.42, 0.06])
def jam(b, w, h, d, o, r):
    "jam dinding; pukul: [jam, menit]"
    j, m = o.get("pukul", [5, 0])
    b.tabung(w / 2, 0.045, 0, h / 2, 0, "kayu:" + _w(o, "#5a3526"), putar=(math.pi / 2, 0, 0), bulat=0.012)
    b.tabung(w / 2 - 0.035, 0.05, 0, h / 2, 0.004, "kertas:#fbf4e4", putar=(math.pi / 2, 0, 0))
    for i in range(12):
        a = i * math.tau / 12
        b.kotak(0.008, 0.028 if i % 3 else 0.042, 0.006, math.sin(a) * (w / 2 - 0.065), h / 2 + math.cos(a) * (w / 2 - 0.065), 0.03, "kertas:#2b1f22", 0.001, putar=(0, 0, -a))
    for p, t, a in ((w * 0.25, 0.016, (j % 12 + m / 60) * math.tau / 12), (w * 0.35, 0.011, m * math.tau / 60)):
        b.kotak(t, p, 0.006, math.sin(a) * p * 0.42, h / 2 + math.cos(a) * p * 0.42, 0.034, "kertas:#2b1f22", 0.001, putar=(0, 0, -a))
    b.bola(0.014, 0, h / 2, 0.036, "plastik:#e4572e")


@benda("gambar", [0.6, 0.8, 0.03], tembus=True)
def gambar(b, w, h, d, o, r):
    "poster atau papan bertulisan; teks: [baris, ...]; bingkai: true"
    if o.get("bingkai"):
        b.kotak(w, h, 0.025, 0, h / 2, 0, "kayu:#5a3526", 0.008)
    b.papan(w - (0.07 if o.get("bingkai") else 0), h - (0.07 if o.get("bingkai") else 0), 0, h / 2, 0.016, o.get("teks", []), _w(o, "#fbf4e4"), _w(o, "#2b1f22", "tinta"), o.get("hias", ""))


@benda("papan_nama", [1.6, 0.42, 0.06], tembus=True)
def papan_nama(b, w, h, d, o, r):
    "papan nama toko; teks: [baris]"
    b.kotak(w, h, 0.045, 0, h / 2, 0, "kayu:#5a3526", 0.014)
    b.papan(w - 0.07, h - 0.07, 0, h / 2, 0.026, o.get("teks", ["WARUNG"]), _w(o, "#d9503f"), _w(o, "#fff4d8", "tinta"), "papan")


@benda("papan_tulis", [1.8, 1.1, 0.06], tembus=True)
def papan_tulis(b, w, h, d, o, r):
    "papan tulis hijau atau putih; teks: [baris, ...]"
    b.kotak(w, h, 0.035, 0, h / 2, 0, "kayu:#8a5230", 0.01)
    b.papan(w - 0.08, h - 0.08, 0, h / 2, 0.02, o.get("teks", []), _w(o, "#2f5d4c"), _w(o, "#f4f0e0", "tinta"), "kapur")
    b.kotak(w - 0.3, 0.025, 0.07, 0, 0.0, 0.03, "kayu:#8a5230", 0.006)


@benda("layar", [2.0, 1.15, 0.07], tembus=True)
def layar(b, w, h, d, o, r):
    "televisi atau layar besar; isinya bisa dianimasikan modul kode"
    b.kotak(w, h, 0.05, 0, h / 2, 0, "plastik:#1f1d22", 0.014)
    b.layar(w - 0.07, h - 0.07, 0, h / 2, 0.027)


@benda("jendela", [1.3, 1.25, 0.14], tembus=True)
def jendela(b, w, h, d, o, r):
    "jendela kayu; dinding di belakangnya berlubang sehingga cahaya masuk"
    k = "kayu:" + _w(o, "#f0dfb8")
    t = 0.065
    for x in (-1, 1):
        b.kotak(t, h, d, x * (w / 2 - t / 2), h / 2, 0, k, 0.01)
    for y in (t / 2, h - t / 2):
        b.kotak(w - 0.012, t, d - 0.014, 0, y, 0, k, 0.01)
    b.kotak(0.04, h - 0.1, 0.05, 0, h / 2, 0, k, 0.006)
    b.kotak(w - 0.1, 0.04, 0.036, 0, h * 0.62, 0, k, 0.006)
    b.kotak(w + 0.1, 0.035, d + 0.08, 0, -0.005, 0.04, k, 0.01)


@benda("pintu", [0.95, 2.1, 0.12], tembus=True)
def pintu(b, w, h, d, o, r):
    "pintu kayu"
    k, c = "kayu:#7a4630", "kayu:" + _w(o, "#b06a3a")
    for x in (-1, 1):
        b.kotak(0.08, h, d, x * (w / 2 - 0.04), h / 2, 0, k, 0.01)
    b.kotak(w - 0.012, 0.08, d - 0.014, 0, h - 0.045, 0, k, 0.01)
    b.kotak(w - 0.15, h - 0.1, 0.05, 0, (h - 0.1) / 2, 0, c, 0.008)
    for y, t in ((0.5, 0.7), (1.42, 0.85)):
        b.kotak(w - 0.4, t, 0.02, 0, y, 0.03, c, 0.014)
    b.bola(0.03, w / 2 - 0.16, 0.98, 0.06, "logam:#d8a94a")


@benda("tirai", [1.5, 1.45, 0.1], tembus=True)
def tirai(b, w, h, d, o, r):
    "tirai terbuka di dua sisi"
    c = "kain:" + _w(o, "#e0913c")
    b.batang((-w / 2, h - 0.02, 0), (w / 2, h - 0.02, 0), 0.014, "logam:#5a3526")
    for s in (-1, 1):
        for i in range(5):
            b.kotak(0.055, h - 0.06, 0.05, s * (w / 2 - 0.05 - i * 0.05), (h - 0.06) / 2, 0.012 * (-1) ** i, c, 0.024)


@benda("rak_dinding", [0.9, 0.28, 0.22], permukaan=0.03)
def rak_dinding(b, w, h, d, o, r):
    "papan rak kecil di dinding"
    k = "kayu:" + _w(o, "#8a5230")
    b.kotak(w, 0.03, d, 0, 0.015, 0, k, 0.006)
    for x in (-1, 1):
        b.kotak(0.03, 0.12, d - 0.05, x * (w / 2 - 0.1), -0.05, -0.02, k, 0.006)


@benda("lampu_gantung", [0.36, 0.9, 0.36], tembus=True, lampu=(0.05, 1.0))
def lampu_gantung(b, w, h, d, o, r):
    "lampu gantung, menyala pada suasana malam"
    b.batang((0, 0.2, 0), (0, h, 0), 0.007, "plastik:#1f1d22")
    b.putar([(0.02, 0.24), (0.05, 0.22), (0.17, 0.06), (0.175, 0.05), (0.16, 0.06), (0.04, 0.2), (0, 0.2)], 0, 0, 0, "logam:" + _w(o, "#1f7a6b"))
    b.bola(0.045, 0, 0.08, 0, "pancar:#ffe2a0")


@benda("lampu_neon", [1.2, 0.08, 0.14], tembus=True, lampu=(-0.05, 0.9))
def lampu_neon(b, w, h, d, o, r):
    "lampu neon panjang di langit-langit"
    b.kotak(w, 0.04, d, 0, 0.06, 0, "cat:#f4ead6", 0.008)
    b.kotak(w - 0.06, 0.035, 0.08, 0, 0.025, 0, "pancar:#fff6df", 0.014)


@benda("lampu_meja", [0.24, 0.42, 0.24], lampu=(0.24, 0.5))
def lampu_meja(b, w, h, d, o, r):
    "lampu meja"
    b.tabung(0.08, 0.02, 0, 0.01, 0, "logam:#d8a94a", bulat=0.006)
    b.batang((0, 0.02, 0), (0, 0.28, 0), 0.01, "logam:#d8a94a")
    b.putar([(0.115, 0.24), (0.07, 0.4), (0.066, 0.4), (0.11, 0.24)], 0, 0, 0, "pancar:" + _w(o, "#ffd48a"))


@benda("kipas", [0.5, 1.2, 0.4])
def kipas(b, w, h, d, o, r):
    "kipas angin berdiri"
    b.tabung(0.18, 0.03, 0, 0.015, 0, "plastik:#f4ead6", bulat=0.01)
    b.batang((0, 0.03, 0), (0, 0.95, 0), 0.018, "logam:#9a948c")
    b.tabung(0.06, 0.14, 0, 0.98, -0.05, "plastik:#1f7a6b", putar=(math.pi / 2, 0, 0), bulat=0.014)
    for k in (0.21, 0.14, 0.07):
        b.cincin(k, 0.006, 0, 0.98, 0.06, "logam:#9a948c")
    for i in range(3):
        a = i * math.tau / 3
        b.kotak(0.08, 0.17, 0.008, math.sin(a) * 0.1, 0.98 + math.cos(a) * 0.1, 0.03, "plastik:#8fc4cf", 0.003, putar=(0.3, 0, -a))


@benda("ac", [0.9, 0.3, 0.22])
def ac(b, w, h, d, o, r):
    "pendingin ruangan"
    b.kotak(w, h, d, 0, h / 2, 0, "cat:#f2ead8", 0.03)
    b.kotak(w - 0.1, 0.025, 0.03, 0, 0.05, d / 2, "plastik:#8b8580", 0.005)


# --- kantor dan sekolah
@benda("monitor", [0.52, 0.44, 0.2])
def monitor(b, w, h, d, o, r):
    "monitor komputer, layar menghadap depan"
    b.kotak(w, 0.33, 0.035, 0, 0.27, 0, "plastik:#2b2930", 0.012)
    b.kotak(0.05, 0.12, 0.03, 0, 0.07, -0.03, "plastik:#2b2930", 0.006)
    b.kotak(0.2, 0.015, 0.16, 0, 0.008, -0.01, "plastik:#2b2930", 0.005)
    b.papan(w - 0.035, 0.295, 0, 0.27, 0.0185, o.get("teks", []), _w(o, "#e9f1ea"), _w(o, "#33658a", "tinta"), "aplikasi", pancar=True)


@benda("laptop", [0.38, 0.27, 0.3])
def laptop(b, w, h, d, o, r):
    "laptop terbuka, layar menghadap depan"
    b.kotak(w - 0.02, 0.018, 0.24, 0, 0.009, 0.03, "logam:#c9c4bb", 0.005)
    b.kotak(w - 0.06, 0.003, 0.12, 0, 0.019, 0.0, "plastik:#3a3840", 0.001)
    b.kotak(w - 0.02, 0.23, 0.012, 0, 0.125, -0.115, "logam:#c9c4bb", 0.005, putar=(-0.22, 0, 0))


@benda("papan_ketik", [0.44, 0.03, 0.15])
def papan_ketik(b, w, h, d, o, r):
    "keyboard"
    b.kotak(w, 0.018, d, 0, 0.009, 0, "plastik:#2b2930", 0.006)
    for z in range(4):
        b.kotak(w - 0.03, 0.01, 0.024, 0, 0.021, -0.05 + z * 0.033, "plastik:#e8e0cc", 0.004)


@benda("buku_tumpuk", [0.26, 0.2, 0.2], permukaan=0.19)
def buku_tumpuk(b, w, h, d, o, r):
    "tumpukan buku"
    y = 0
    for i in range(5):
        t = r.uniform(0.026, 0.045)
        b.kotak(r.uniform(0.19, 0.24), t, r.uniform(0.14, 0.18), r.uniform(-0.01, 0.01), y + t / 2, 0, "kertas:" + ["#b8472f", "#e0a13c", "#27695d", "#2f5878", "#6b3452"][i], 0.005, putar=(0, r.uniform(-0.25, 0.25), 0))
        y += t


@benda("kertas_tumpuk", [0.24, 0.07, 0.3], permukaan=0.06)
def kertas_tumpuk(b, w, h, d, o, r):
    "tumpukan berkas"
    for i in range(5):
        b.kotak(0.2, 0.01, 0.27, 0, 0.006 + i * 0.011, 0, "kertas:#fbf4e4", 0.002, putar=(0, r.uniform(-0.14, 0.14), 0))


@benda("alat_tulis", [0.1, 0.2, 0.1])
def alat_tulis(b, w, h, d, o, r):
    "wadah pensil"
    b.tabung(0.038, 0.1, 0, 0.05, 0, "plastik:" + _w(o, "#e4572e"), bulat=0.005)
    for i in range(5):
        a = i * 1.25
        b.batang((math.cos(a) * 0.015, 0.06, math.sin(a) * 0.015), (math.cos(a) * 0.034, r.uniform(0.15, 0.19), math.sin(a) * 0.034), 0.005, "kayu:" + ["#f2a541", "#33658a", "#1f7a6b", "#d9503f", "#2b1f22"][i])


@benda("dispenser", [0.34, 1.35, 0.34])
def dispenser(b, w, h, d, o, r):
    "dispenser air dengan galon"
    b.kotak(w, 0.92, d, 0, 0.46, 0, "cat:#f2ead8", 0.022)
    b.kotak(w - 0.08, 0.2, 0.02, 0, 0.68, d / 2, "plastik:#4b4a55", 0.008)
    for x, c in ((-0.05, "#d9503f"), (0.05, "#33658a")):
        b.kotak(0.03, 0.04, 0.04, x, 0.74, d / 2 + 0.02, "plastik:" + c, 0.006)
    b.putar([(0.04, 0.9), (0.05, 0.95), (0.13, 1.0), (0.138, 1.05), (0.138, 1.32), (0.12, 1.345), (0, 1.345)], 0, 0, 0, "plastik:#6fb3d2")


# --- tanaman dan luar ruangan
def _daun(b, r, n, panjang, y0, c, lebar=0.05):
    for i in range(n):
        a, e, p = i * 2.4 + r.uniform(-0.2, 0.2), r.uniform(0.45, 1.25), panjang * r.uniform(0.75, 1.1)
        b.daun((0, y0, 0), a, e, p, lebar * r.uniform(0.85, 1.25), "daun:" + r.choice(c))


@benda("tanaman", [0.5, 0.75, 0.5])
def tanaman(b, w, h, d, o, r):
    "tanaman hias dalam pot"
    b.putar([(0.02, 0.005), (0.085, 0.005), (0.12, 0.2), (0.135, 0.205), (0.135, 0.235), (0.11, 0.235), (0.1, 0.2), (0, 0.2)], 0, 0, 0, "tanah:" + _w(o, "#c8693f"))
    _daun(b, r, 15, h * 0.68, 0.2, ["#3f8a55", "#2f7048", "#5ba363"], 0.055)


@benda("tanaman_tinggi", [0.8, 1.6, 0.8])
def tanaman_tinggi(b, w, h, d, o, r):
    "tanaman besar untuk mengisi sudut"
    b.putar([(0.02, 0.005), (0.14, 0.005), (0.18, 0.3), (0.195, 0.305), (0.195, 0.345), (0.16, 0.345), (0.15, 0.3), (0, 0.3)], 0, 0, 0, "tanah:" + _w(o, "#8f5a7a"))
    for i in range(3):
        a = i * 2.1
        x, z, y = math.cos(a) * 0.07, math.sin(a) * 0.07, h * (0.5 + i * 0.1)
        b.batang((x * 0.3, 0.3, z * 0.3), (x, y, z), 0.016, "kayu:#7a5a38")
        for j in range(7):
            b.daun((x, y, z), j * 0.9 + i, r.uniform(0.3, 1.1), h * r.uniform(0.28, 0.4), 0.075, "daun:" + r.choice(["#3f8a55", "#2f7048", "#5ba363"]))


@benda("pohon", [2.2, 3.6, 2.2], alas=[0.4, 0.4])
def pohon(b, w, h, d, o, r):
    "pohon rindang"
    b.putar([(0.17, 0), (0.12, 0.15), (0.095, h * 0.35), (0.06, h * 0.62), (0, h * 0.62)], 0, 0, 0, "kulit:#7a5138", sisi=12)
    for i in range(9):
        a = i * 2.4
        q = w * 0.27 * math.sqrt(i / 8)
        b.bola(w * r.uniform(0.2, 0.28), math.cos(a) * q, h * r.uniform(0.62, 0.84), math.sin(a) * q, "semak:" + _w(o, r.choice(["#5d9a4c", "#4c8a46", "#77ab55"])), gepeng=0.84)


@benda("semak", [0.9, 0.6, 0.6])
def semak(b, w, h, d, o, r):
    "semak"
    for i in range(6):
        b.bola(h * r.uniform(0.34, 0.48), r.uniform(-w / 3, w / 3), h * r.uniform(0.3, 0.5), r.uniform(-d / 5, d / 5), "semak:" + r.choice(["#5d9a4c", "#4c8a46", "#77ab55"]), gepeng=0.9)


@benda("lampu_jalan", [0.5, 3.2, 0.4], lampu=(2.9, 1.2))
def lampu_jalan(b, w, h, d, o, r):
    "tiang lampu jalan"
    c = "logam:" + _w(o, "#3f5d57")
    b.putar([(0.11, 0), (0.1, 0.12), (0.045, 0.18), (0.035, h - 0.5), (0, h - 0.5)], 0, 0, 0, c, sisi=12)
    b.putar([(0.05, h - 0.5), (0.13, h - 0.42), (0.16, h - 0.16), (0.03, h), (0, h)], 0, 0, 0, c, sisi=6)
    b.bola(0.1, 0, h - 0.3, 0.05, "pancar:#ffe2a0")


@benda("pagar", [2.0, 0.9, 0.08])
def pagar(b, w, h, d, o, r):
    "pagar kayu"
    c = "kayu:" + _w(o, "#f0e2c2")
    for y in (0.25, 0.65):
        b.kotak(w, 0.07, 0.03, 0, y, -0.02, c, 0.006)
    n = round(w / 0.17)
    for i in range(n):
        b.kotak(0.1, h * r.uniform(0.94, 1.0), 0.025, -w / 2 + (i + 0.5) * w / n, h / 2, 0.01, c, 0.01)


@benda("bangku_taman", [1.4, 0.85, 0.5], dudukan=0.45)
def bangku_taman(b, w, h, d, o, r):
    "bangku taman bersandaran"
    c = "kayu:" + _w(o, "#a8683c")
    for i in range(4):
        b.kotak(w, 0.03, 0.09, 0, 0.44, -0.14 + i * 0.105, c, 0.008)
    for y in (0.6, 0.72, 0.83):
        b.kotak(w, 0.085, 0.028, 0, y, -0.22, c, 0.008)
    for x in (-1, 1):
        b.kotak(0.05, 0.43, 0.4, x * (w / 2 - 0.12), 0.215, 0, "logam:#3f5d57", 0.01)
        b.kotak(0.05, 0.5, 0.04, x * (w / 2 - 0.12), 0.64, -0.24, "logam:#3f5d57", 0.008)


@benda("rumah", [3.0, 3.4, 1.2])
def rumah(b, w, h, d, o, r):
    "muka rumah untuk latar belakang"
    c = "plester:" + _w(o, "#e8b27a")
    t = h * 0.68
    b.kotak(w, t, d, 0, t / 2, 0, c, 0.014)
    b.atap(w + 0.4, h - t, d + 0.5, 0, t, 0, "genteng:" + _w(o, "#b5503a", "atap"))
    b.kotak(0.8, 1.65, 0.05, -w * 0.22, 0.83, d / 2 + 0.01, "kayu:" + _w(o, "#1f7a6b", "pintu"), 0.01)
    b.kotak(0.92, 1.75, 0.03, -w * 0.22, 0.87, d / 2 + 0.002, "kayu:#f0dfb8", 0.008)
    b.kotak(0.92, 0.9, 0.06, w * 0.22, 1.35, d / 2 + 0.01, "kayu:#f0dfb8", 0.01)
    b.kotak(0.78, 0.76, 0.03, w * 0.22, 1.35, d / 2 + 0.032, "pancar_malam:#8fb7c2", 0.004)
    for s in ("x", "y"):
        b.kotak(*((0.035, 0.78, 0.04) if s == "x" else (0.8, 0.035, 0.04)), w * 0.22, 1.35, d / 2 + 0.04, "kayu:#f0dfb8", 0.004)
    b.kotak(w + 0.04, 0.3, 0.05, 0, 0.15, d / 2 + 0.012, "plester:" + _w(o, "#a8683c", "bawah"), 0.008)


@benda("batu", [0.6, 0.4, 0.5], permukaan=0.34)
def batu(b, w, h, d, o, r):
    "batu besar"
    for i in range(4):
        b.bola(w * r.uniform(0.24, 0.36), r.uniform(-w / 6, w / 6), h * 0.36, r.uniform(-d / 7, d / 7), "batu:" + _w(o, "#9a9088"), gepeng=h / w * r.uniform(0.95, 1.2), kasar=0.12)


@benda("karpet", [1.8, 0.015, 1.2], tembus=True)
def karpet(b, w, h, d, o, r):
    "karpet"
    b.kotak(w, 0.012, d, 0, 0.007, 0, "kain:" + _w(o, "#7a3b5e"), 0.004)
    b.kotak(w - 0.2, 0.004, d - 0.2, 0, 0.0145, 0, "kotak:" + _w(o, "#d08a4a", "pola"), 0.001)


# --- fiksi ilmiah
@benda("konsol", [1.5, 1.0, 0.6], permukaan=0.86)
def konsol(b, w, h, d, o, r):
    "meja kendali penuh tombol"
    c = "cat:" + _w(o, "#d8cdb6")
    b.kotak(w, 0.74, d - 0.14, 0, 0.37, -0.05, c, 0.03)
    b.kotak(w, 0.07, d, 0, 0.8, 0.02, c, 0.022, putar=(0.22, 0, 0))
    for i in range(22):
        x, z = -w / 2 + 0.12 + (i % 11) * (w - 0.24) / 10, -0.08 + (i // 11) * 0.16
        b.tabung(0.026, 0.025, x, 0.852 - z * 0.21, z + 0.03, "pancar:" + r.choice(["#ff7a4d", "#ffd05c", "#7fe0c0", "#8fd3ff"]), bulat=0.006)
    b.batang((0, 0.84, 0.05), (0.03, 1.0, 0.0), 0.014, "logam:#4b4a55")
    b.bola(0.035, 0.03, 1.0, 0.0, "plastik:#e4572e")


@benda("kursi_pilot", [0.62, 1.2, 0.64], dudukan=0.5)
def kursi_pilot(b, w, h, d, o, r):
    "kursi pilot"
    k = "kain:" + _w(o, "#e4572e")
    b.tabung(0.07, 0.36, 0, 0.18, 0, "logam:#4b4a55")
    b.tabung(0.24, 0.04, 0, 0.02, 0, "logam:#4b4a55", bulat=0.012)
    b.kotak(0.54, 0.13, 0.52, 0, 0.44, 0.02, k, 0.05)
    b.kotak(0.5, 0.58, 0.13, 0, 0.78, -0.25, k, 0.055)
    b.kotak(0.3, 0.16, 0.11, 0, 1.13, -0.27, k, 0.045)
    for x in (-1, 1):
        b.kotak(0.08, 0.06, 0.4, x * 0.3, 0.64, 0, "cat:#d8cdb6", 0.022)


@benda("jendela_bulat", [1.2, 1.2, 0.16], tembus=True)
def jendela_bulat(b, w, h, d, o, r):
    "jendela bundar kapal, dinding di belakangnya berlubang"
    b.cincin(w / 2 - 0.06, 0.07, 0, h / 2, 0.02, "logam:" + _w(o, "#c9b88f"))
    for i in range(12):
        a = i * math.tau / 12
        b.bola(0.022, math.cos(a) * (w / 2 - 0.05), h / 2 + math.sin(a) * (w / 2 - 0.05), 0.09, "logam:#8b7f68")


@benda("pipa", [0.3, 2.6, 0.2], tembus=True)
def pipa(b, w, h, d, o, r):
    "pipa di dinding"
    c = "logam:" + _w(o, "#b5765a")
    for x in (-0.08, 0.05):
        b.tabung(0.04, h, x, h / 2, 0, c)
        for y in (0.4, 1.3, 2.2):
            b.tabung(0.055, 0.05, x, y * h / 2.6, 0, "logam:#7a6a58", bulat=0.008)
    b.cincin(0.07, 0.012, 0.05, h * 0.42, 0.09, "plastik:#e4572e")


@benda("tabung_kaca", [0.7, 2.2, 0.7])
def tabung_kaca(b, w, h, d, o, r):
    "tabung percobaan berisi cairan bercahaya"
    b.tabung(w / 2, 0.24, 0, 0.12, 0, "logam:#6a6570", bulat=0.02)
    b.tabung(w / 2, 0.2, 0, h - 0.1, 0, "logam:#6a6570", bulat=0.02)
    b.tabung(w / 2 - 0.09, h - 0.46, 0, h / 2, 0, "pancar:" + _w(o, "#6fd6b4"))
    for i in range(4):
        a = i * math.pi / 2 + 0.78
        b.batang((math.cos(a) * 0.31, 0.2, math.sin(a) * 0.31), (math.cos(a) * 0.31, h - 0.2, math.sin(a) * 0.31), 0.018, "logam:#8b8580")


def acak_untuk(nama: str) -> random.Random:
    return random.Random("katalog/" + nama)
