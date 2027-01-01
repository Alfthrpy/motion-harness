"""Tekstur ubin bergaya lukisan, dibuat dari kode. Setiap bahan "jenis:#warna" menjadi satu gambar yang bisa diulang."""
import hashlib
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

N = 512
HURUF = Path(__file__).resolve().parents[2] / "assets/fonts"
# meter yang dicakup satu ubin tekstur
SKALA = {"kayu": 0.9, "cat": 1.6, "plester": 2.2, "kain": 0.5, "kotak": 0.42, "ubin": 1.2, "papan": 1.6, "rumput": 2.4, "aspal": 2.6, "semen": 2.2, "jalan_batu": 1.6, "genteng": 1.0, "semak": 0.7,
         "bunga": 0.34, "kardus": 0.6, "kulit": 0.6, "batu": 0.9, "tanah": 1.0, "makanan": 0.14, "panel": 0.9, "bata": 1.0, "logam": 0.8, "pasir": 2.4, "wallpaper": 0.8, "pelat": 1.4}
JENIS = sorted({*SKALA, "plastik", "kertas", "keramik", "daun", "pancar", "pancar_malam"})
BAHAN = re.compile(r"^([a-z_]+):(#[0-9a-fA-F]{6})$")


def urai(bahan: str) -> tuple[str, str]:
    m = BAHAN.match(bahan or "")
    if not m or m[1] not in JENIS:
        from ..suggest import pilihan
        j = (bahan or "").split(":")[0]
        raise ValueError(f'bahan "{bahan}" tidak dikenal. Tulis jenis:#rrggbb. {pilihan(j, JENIS, batas=30)}')
    return m[1], m[2].lower()


def nama_file(bahan: str) -> str:
    return bahan.replace(":#", "-") + ".png"


def _acak(kunci):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(kunci.encode()).digest()[:8], "big"))


def derau(r, fx: int, fy: int, n=N, lapis=4) -> np.ndarray:
    """Derau halus yang menyambung di tepi, kira-kira -1..1."""
    hasil, kuat = np.zeros((n, n)), 1.0
    for i in range(lapis):
        gx, gy = fx * 2**i, fy * 2**i
        if max(gx, gy) > n // 2:
            break
        g = r.uniform(-1, 1, (gy, gx))
        y, x = np.meshgrid(np.arange(n) * gy / n, np.arange(n) * gx / n, indexing="ij")
        i0, j0 = y.astype(int), x.astype(int)
        u, v = y - i0, x - j0
        u, v = u * u * (3 - 2 * u), v * v * (3 - 2 * v)
        a, b = g[i0 % gy, j0 % gx], g[i0 % gy, (j0 + 1) % gx]
        c, d = g[(i0 + 1) % gy, j0 % gx], g[(i0 + 1) % gy, (j0 + 1) % gx]
        hasil += kuat * ((a * (1 - v) + b * v) * (1 - u) + (c * (1 - v) + d * v) * u)
        kuat *= 0.5
    return hasil / 1.4


def _rgb(hexa):
    return np.array([int(hexa[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def warnai(warna, nilai, geser=0.5):
    """nilai -1..1 menjadi bayangan dan terang; bayangan condong ungu, terang condong kuning, seperti cat poster."""
    c = _rgb(warna)[None, None]
    gelap, terang = c * np.array([0.60, 0.50, 0.62]), 1 - (1 - c) * np.array([0.62, 0.68, 0.86])
    v = np.clip(nilai, -1, 1)[..., None] * geser
    return np.where(v < 0, c + (gelap - c) * -v, c + (terang - c) * v)


def _jarak_garis(pos, lebar):
    return np.abs((pos + 0.5) % 1 - 0.5) * lebar


def buat(bahan: str) -> Image.Image:
    jenis, warna = urai(bahan)
    r = _acak(bahan)
    y, x = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")
    lebar = derau(r, 3, 3)
    sapuan = derau(r, 3, 16)
    kecil = derau(r, 24, 24, lapis=2)
    if jenis in ("plastik", "kertas", "keramik", "pancar", "pancar_malam", "daun"):
        v = lebar * 0.12
    elif jenis in ("kayu", "papan", "panel"):
        k = {"kayu": 1, "papan": 6, "panel": 5}[jenis]
        px, py = (y, x) if jenis != "panel" else (x, y)
        bilah = np.floor(px * k).astype(int) % k
        beda, geser = r.uniform(-0.38, 0.38, k)[bilah], r.uniform(0, 1, k)[bilah]
        alur = derau(r, 2, 14, lapis=3)
        if jenis == "panel":
            alur = alur.T
        s = np.sin((px * k * 5.0 + alur * 1.5 + geser) * 2 * np.pi)
        v = beda * (k > 1) + 0.26 * np.where(s > 0.72, -1, 0) * (alur > -0.35) + alur * 0.3
        if k > 1:
            v = np.where(_jarak_garis(px * k, 1) < 0.022, -1.5, v)
            v = np.where((_jarak_garis(px * k - 0.04, 1) < 0.014), v + 0.35, v)
        if jenis == "papan":
            v = np.where(_jarak_garis(py + geser, 1) < 0.0035, -1.4, v)
    elif jenis in ("cat", "wallpaper"):
        v = sapuan.T * 0.2 + lebar * 0.16
        if jenis == "wallpaper":
            gx, gy = (x * 4) % 1 - 0.5, (y * 4 + (np.floor(x * 4) % 2) * 0.5) % 1 - 0.5
            v = v * 0.5 + np.where(np.abs(gx) + np.abs(gy) * 0.7 < 0.17, 0.75, 0) + np.where(np.abs(np.abs(gx) + np.abs(gy) * 0.7 - 0.25) < 0.018, -0.35, 0)
    elif jenis in ("plester", "semen", "pasir"):
        v = lebar * 0.24 + sapuan.T * 0.1 + np.where(kecil > 0.74, 0.1, 0) - np.where(kecil < -0.8, 0.1, 0)
    elif jenis == "logam":
        v = derau(r, 2, 30, lapis=2) * 0.16 + lebar * 0.2
    elif jenis == "pelat":
        gx, gy = (x * 2) % 1, (y * 2) % 1
        v = lebar * 0.2 + sapuan * 0.1
        tepi = np.minimum(np.minimum(gx, 1 - gx), np.minimum(gy, 1 - gy))
        v = np.where(tepi < 0.012, -1.3, np.where(tepi < 0.024, 0.55, v))
        for a in (0.07, 0.93):
            for b in (0.07, 0.93):
                v = np.where(np.hypot(gx - a, gy - b) < 0.018, -0.7, v)
    elif jenis == "kain":
        v = lebar * 0.2 + 0.09 * np.sign(np.sin(x * 2 * np.pi * 40)) * np.sign(np.sin(y * 2 * np.pi * 40)) + sapuan * 0.12
    elif jenis == "kotak":
        a, b = (x * 4).astype(int) % 2, (y * 4).astype(int) % 2
        v = np.where(a + b == 2, 0, np.where(a + b == 1, 0.85, 1.9)) + kecil * 0.05
        img = warnai(warna, np.zeros_like(v))
        putih = np.array([0.985, 0.94, 0.85])
        m = np.clip(v / 1.9, 0, 1)[..., None]
        return _gambar(img * (1 - m) + putih * m + (lebar * 0.015)[..., None])
    elif jenis in ("ubin", "jalan_batu"):
        k = 4 if jenis == "ubin" else 5
        ox = x * k + (0 if jenis == "ubin" else (np.floor(y * k) % 2) * 0.5)
        w = lebar * 0 + derau(r, 6, 6, lapis=2) * (0.0 if jenis == "ubin" else 0.09)
        ix, iy = np.floor(ox + w).astype(int) % k, np.floor(y * k + w).astype(int) % k
        beda = r.uniform(-0.22, 0.22, (k, k))[iy, ix] * (1 if jenis == "ubin" else 2.0)
        gx, gy = (ox + w) % 1, (y * k + w) % 1
        tepi = np.minimum(np.minimum(gx, 1 - gx), np.minimum(gy, 1 - gy))
        nat = 0.018 if jenis == "ubin" else 0.05
        v = beda + lebar * 0.16 + np.where(np.minimum(gx, gy) < nat * 2.2, 0.3, 0)
        v = np.where(tepi < nat, -0.85, v)
    elif jenis == "bata":
        oy = np.floor(y * 8)
        ox = x * 4 + (oy % 2) * 0.5
        gx, gy = ox % 1, (y * 8) % 1
        beda = r.uniform(-0.45, 0.4, (8, 4))[oy.astype(int), np.floor(ox).astype(int) % 4]
        v = np.where((np.minimum(gx, 1 - gx) < 0.025) | (np.minimum(gy, 1 - gy) < 0.055), 1.5, beda + kecil * 0.15)
    elif jenis == "genteng":
        oy = np.floor(y * 6)
        gx, gy = (x * 6 + (oy % 2) * 0.5) % 1, (y * 6) % 1
        beda = r.uniform(-0.3, 0.3, (6, 6))[oy.astype(int), np.floor(x * 6 + (oy % 2) * 0.5).astype(int) % 6]
        lengkung = gy - (1 - 0.34 * (2 * gx - 1) ** 2)
        v = beda + 0.3 * gy + np.where(np.abs(lengkung) < 0.06, -1.3, 0) + np.where(np.abs(gx - 0.5) > 0.47, -0.8, 0) - np.where(lengkung > 0, 0.5, 0)
    elif jenis in ("rumput", "semak"):
        return _bercak(warna, r, 900 if jenis == "rumput" else 420, (5, 15) if jenis == "rumput" else (13, 30), jenis)
    elif jenis == "aspal":
        v = lebar * 0.3 + np.where(kecil > 0.5, 0.28, 0) - np.where(kecil < -0.55, 0.3, 0)
    elif jenis == "bunga":
        im = _gambar(warnai(warna, lebar * 0.12))
        g = ImageDraw.Draw(im)
        for i in range(7):
            cx, cy, s = r.uniform(70, N - 70), r.uniform(70, N - 70), r.uniform(28, 48)
            for a in range(5):
                q = a * 1.2566 + i
                px, py = cx + np.cos(q) * s * 0.7, cy + np.sin(q) * s * 0.7
                g.ellipse([px - s * 0.5, py - s * 0.5, px + s * 0.5, py + s * 0.5], fill=["#fff1d6", "#f6c85f", "#f7b2a0"][i % 3])
            g.ellipse([cx - s * 0.36, cy - s * 0.36, cx + s * 0.36, cy + s * 0.36], fill="#7a3b2e")
        return im
    elif jenis == "makanan":
        v = lebar * 0.45 + np.where(kecil > 0.45, 0.35, 0)
    else:  # kardus, kulit, batu, tanah
        alur = derau(r, 16, 2, lapis=3) if jenis == "kulit" else lebar
        v = alur * 0.5 + np.where(kecil > 0.6, 0.15, 0) - np.where((jenis == "kulit") & (alur < -0.25), 0.4, 0)
    return _gambar(warnai(warna, v))


def _gambar(a) -> Image.Image:
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def _bercak(warna, r, jumlah, besar, jenis) -> Image.Image:
    """Sapuan kuas pendek bertumpuk untuk rumput dan dedaunan; menyambung di tepi."""
    im = _gambar(warnai(warna, np.full((N, N), -0.35)))
    g = ImageDraw.Draw(im)
    for i in range(jumlah):
        cx, cy, s, a = r.uniform(0, N), r.uniform(0, N), r.uniform(*besar), r.uniform(-0.6, 0.6) + (1.57 if jenis == "rumput" else r.uniform(0, 3))
        nilai = -0.7 + 1.5 * i / jumlah + r.uniform(-0.3, 0.3)
        c = tuple(int(v * 255) for v in np.clip(warnai(warna, np.array([[nilai * 0.85]]))[0, 0], 0, 1))
        ux, uy = np.cos(a) * s, np.sin(a) * s
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -40 < cx + ox < N + 40 and -40 < cy + oy < N + 40:
                    X, Y, t = cx + ox, cy + oy, 0.16 if jenis == "rumput" else 0.42
                    g.polygon([(X - ux, Y - uy), (X - uy * t, Y + ux * t), (X + ux, Y + uy), (X + uy * t, Y - ux * t)], fill=c)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def huruf(ukuran: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(HURUF / "Baloo2-ExtraBold.ttf"), ukuran)


def nama_papan(p: dict) -> str:
    return "papan-" + hashlib.sha256(repr(sorted(p.items())).encode()).hexdigest()[:12] + ".png"


def papan(p: dict) -> Image.Image:
    """Poster, papan nama, papan tulis, dan layar. Teks diperkecil sampai muat."""
    W = 768
    H = max(64, round(W * p["h"] / p["w"]))
    if H > 1024:
        W, H = round(W * 1024 / H), 1024
    r = _acak(repr(p))
    dasar = warnai(p["warna"], derau(r, 3, 3) * 0.16 + derau(r, 3, 16) * 0.12)
    im = _gambar(np.asarray(Image.fromarray((np.clip(dasar, 0, 1) * 255).astype(np.uint8)).resize((W, H))) / 255)
    g = ImageDraw.Draw(im)
    hias, tinta = p.get("hias", ""), p["tinta"]
    tepi = round(min(W, H) * 0.05)
    atas = 0
    if hias == "papan":
        g.rounded_rectangle([tepi, tepi, W - tepi, H - tepi], tepi * 1.5, outline=tinta, width=max(3, tepi // 4))
    elif hias == "aplikasi":
        g.rectangle([0, 0, W, H * 0.11], fill=tinta)
        for i in range(3):
            g.ellipse([20 + i * 30, H * 0.035, 38 + i * 30, H * 0.035 + 18], fill=["#e4572e", "#f2a541", "#7ac08a"][i])
        g.rectangle([0, H * 0.11, W * 0.24, H], fill="#c9dad0")
        if not p["teks"]:
            for i in range(6):
                g.rounded_rectangle([W * 0.3, H * (0.2 + i * 0.125), W * (0.3 + r.uniform(0.25, 0.62)), H * (0.255 + i * 0.125)], 8, fill=["#8fb0a8", "#f2a541"][i == 2])
        atas = H * 0.13
    elif hias in ("kopi", "ikan", "hati", "bintang", "buah", "matahari"):
        _hiasan(g, hias, W / 2, H * 0.34, min(W, H) * 0.24, tinta)
        atas = H * 0.58
    baris = [str(b) for b in p["teks"]]
    if baris:
        ruang = (H - atas - tepi * 2.4) / len(baris)
        kiri = W * 0.27 if hias == "aplikasi" else tepi * 2
        for i, b in enumerate(baris):
            u = int(ruang * (0.86 if len(baris) > 1 else 0.95))
            while u > 10 and g.textlength(b, font=huruf(u)) > W - kiri - tepi * 2:
                u = int(u * 0.93)
            cx, cy = (kiri + W - tepi * 2) / 2 if hias != "aplikasi" else None, atas + tepi * 1.2 + ruang * (i + 0.5)
            g.text((cx, cy) if cx else (kiri, cy), b, font=huruf(u), fill=tinta, anchor="mm" if cx else "lm")
    elif hias == "":
        g.ellipse([W * 0.2, H * 0.16, W * 0.72, H * 0.16 + W * 0.52], fill="#f2a541")
        g.polygon([(0, H * 0.78), (W * 0.38, H * 0.46), (W * 0.7, H * 0.78)], fill="#1f7a6b")
        g.polygon([(W * 0.34, H * 0.84), (W * 0.72, H * 0.55), (W, H * 0.8), (W, H), (0, H), (0, H * 0.78)], fill="#33658a")
    return im


def _hiasan(g, jenis, x, y, s, c):
    def e(a, b, w, h, f):
        g.ellipse([x + a * s - w * s, y + b * s - h * s, x + a * s + w * s, y + b * s + h * s], fill=f)
    if jenis == "kopi":
        g.arc([x + s * 0.35, y - s * 0.2, x + s * 1.05, y + s * 0.5], -90, 90, fill=c, width=int(s * 0.14))
        g.rounded_rectangle([x - s * 0.7, y - s * 0.35, x + s * 0.7, y + s * 0.75], s * 0.3, fill=c)
        for i in (-0.35, 0, 0.35):
            g.line([(x + i * s, y - s * 0.55), (x + i * s + s * 0.1, y - s * 0.75), (x + i * s, y - s * 0.95)], fill=c, width=int(s * 0.09))
    elif jenis == "ikan":
        e(-0.1, 0, 0.8, 0.45, c)
        g.polygon([(x + s * 0.55, y), (x + s * 1.1, y - s * 0.42), (x + s * 1.1, y + s * 0.42)], fill=c)
        e(-0.5, -0.1, 0.08, 0.08, "#fff4d8")
    elif jenis == "hati":
        e(-0.36, -0.2, 0.42, 0.42, c)
        e(0.36, -0.2, 0.42, 0.42, c)
        g.polygon([(x - s * 0.74, y - s * 0.02), (x + s * 0.74, y - s * 0.02), (x, y + s * 0.85)], fill=c)
    elif jenis == "buah":
        e(-0.32, 0.15, 0.5, 0.5, "#e4572e")
        e(0.38, 0.2, 0.46, 0.46, "#f2a541")
        g.line([(x - s * 0.3, y - s * 0.3), (x, y - s * 0.85), (x + s * 0.36, y - s * 0.25)], fill=c, width=int(s * 0.08))
    else:
        n = 5 if jenis == "bintang" else 12
        pts = [(x + np.sin(i * np.pi / n) * s * (0.95 if i % 2 == 0 else (0.42 if n == 5 else 0.68)), y - np.cos(i * np.pi / n) * s * (0.95 if i % 2 == 0 else (0.42 if n == 5 else 0.68))) for i in range(2 * n)]
        g.polygon(pts, fill="#f2a541" if jenis == "matahari" else c)
