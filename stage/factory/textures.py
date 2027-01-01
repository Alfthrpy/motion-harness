"""Painterly tile textures, made from code. Each material "jenis:#warna" becomes one repeatable image."""
import hashlib
import re
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

N = 512
FONTS = Path(__file__).resolve().parents[2] / "assets/fonts"
# metres covered by one texture tile
SCALE = {"kayu": 0.9, "cat": 1.6, "plester": 2.2, "kain": 0.5, "kotak": 0.42, "ubin": 1.2, "papan": 1.6, "rumput": 2.4, "aspal": 2.6, "semen": 2.2, "jalan_batu": 1.6, "genteng": 1.0, "semak": 0.7,
         "bunga": 0.34, "kardus": 0.6, "kulit": 0.6, "batu": 0.9, "tanah": 1.0, "makanan": 0.14, "panel": 0.9, "bata": 1.0, "logam": 0.8, "pasir": 2.4, "wallpaper": 0.8, "pelat": 1.4}
KINDS = sorted({*SCALE, "plastik", "kertas", "keramik", "daun", "pancar", "pancar_malam"})
MATERIAL = re.compile(r"^([a-z_]+):(#[0-9a-fA-F]{6})$")


def parse(material: str) -> tuple[str, str]:
    m = MATERIAL.match(material or "")
    if not m or m[1] not in KINDS:
        from ..suggest import choices
        j = (material or "").split(":")[0]
        raise ValueError(f'bahan "{material}" tidak dikenal. Tulis jenis:#rrggbb. {choices(j, KINDS, limit=30)}')
    return m[1], m[2].lower()


def file_name(material: str) -> str:
    return material.replace(":#", "-") + ".png"


def _random(key):
    return np.random.default_rng(int.from_bytes(hashlib.sha256(key.encode()).digest()[:8], "big"))


def noise(r, fx: int, fy: int, n=N, octaves=4) -> np.ndarray:
    """Smooth noise that tiles at the edges, roughly -1..1."""
    result, strength = np.zeros((n, n)), 1.0
    for i in range(octaves):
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
        result += strength * ((a * (1 - v) + b * v) * (1 - u) + (c * (1 - v) + d * v) * u)
        strength *= 0.5
    return result / 1.4


def _rgb(hex_):
    return np.array([int(hex_[i:i + 2], 16) for i in (1, 3, 5)], float) / 255


def paint(color, value, shift=0.5):
    """value -1..1 becomes shadow and light; shadows lean purple, lights lean yellow, like poster paint."""
    c = _rgb(color)[None, None]
    dark, brightness = c * np.array([0.60, 0.50, 0.62]), 1 - (1 - c) * np.array([0.62, 0.68, 0.86])
    v = np.clip(value, -1, 1)[..., None] * shift
    return np.where(v < 0, c + (dark - c) * -v, c + (brightness - c) * v)


def _line_distance(pos, width):
    return np.abs((pos + 0.5) % 1 - 0.5) * width


def create(material: str) -> Image.Image:
    kind, color = parse(material)
    r = _random(material)
    y, x = np.meshgrid(np.arange(N) / N, np.arange(N) / N, indexing="ij")
    width = noise(r, 3, 3)
    strokes = noise(r, 3, 16)
    fine = noise(r, 24, 24, octaves=2)
    if kind in ("plastik", "kertas", "keramik", "pancar", "pancar_malam", "daun"):
        v = width * 0.12
    elif kind in ("kayu", "papan", "panel"):
        k = {"kayu": 1, "papan": 6, "panel": 5}[kind]
        px, py = (y, x) if kind != "panel" else (x, y)
        slats = np.floor(px * k).astype(int) % k
        variation, shift = r.uniform(-0.38, 0.38, k)[slats], r.uniform(0, 1, k)[slats]
        grooves = noise(r, 2, 14, octaves=3)
        if kind == "panel":
            grooves = grooves.T
        s = np.sin((px * k * 5.0 + grooves * 1.5 + shift) * 2 * np.pi)
        v = variation * (k > 1) + 0.26 * np.where(s > 0.72, -1, 0) * (grooves > -0.35) + grooves * 0.3
        if k > 1:
            v = np.where(_line_distance(px * k, 1) < 0.022, -1.5, v)
            v = np.where((_line_distance(px * k - 0.04, 1) < 0.014), v + 0.35, v)
        if kind == "papan":
            v = np.where(_line_distance(py + shift, 1) < 0.0035, -1.4, v)
    elif kind in ("cat", "wallpaper"):
        v = strokes.T * 0.2 + width * 0.16
        if kind == "wallpaper":
            gx, gy = (x * 4) % 1 - 0.5, (y * 4 + (np.floor(x * 4) % 2) * 0.5) % 1 - 0.5
            v = v * 0.5 + np.where(np.abs(gx) + np.abs(gy) * 0.7 < 0.17, 0.75, 0) + np.where(np.abs(np.abs(gx) + np.abs(gy) * 0.7 - 0.25) < 0.018, -0.35, 0)
    elif kind in ("plester", "semen", "pasir"):
        v = width * 0.24 + strokes.T * 0.1 + np.where(fine > 0.74, 0.1, 0) - np.where(fine < -0.8, 0.1, 0)
    elif kind == "logam":
        v = noise(r, 2, 30, octaves=2) * 0.16 + width * 0.2
    elif kind == "pelat":
        gx, gy = (x * 2) % 1, (y * 2) % 1
        v = width * 0.2 + strokes * 0.1
        edge = np.minimum(np.minimum(gx, 1 - gx), np.minimum(gy, 1 - gy))
        v = np.where(edge < 0.012, -1.3, np.where(edge < 0.024, 0.55, v))
        for a in (0.07, 0.93):
            for b in (0.07, 0.93):
                v = np.where(np.hypot(gx - a, gy - b) < 0.018, -0.7, v)
    elif kind == "kain":
        v = width * 0.2 + 0.09 * np.sign(np.sin(x * 2 * np.pi * 40)) * np.sign(np.sin(y * 2 * np.pi * 40)) + strokes * 0.12
    elif kind == "kotak":
        a, b = (x * 4).astype(int) % 2, (y * 4).astype(int) % 2
        v = np.where(a + b == 2, 0, np.where(a + b == 1, 0.85, 1.9)) + fine * 0.05
        img = paint(color, np.zeros_like(v))
        white = np.array([0.985, 0.94, 0.85])
        m = np.clip(v / 1.9, 0, 1)[..., None]
        return _to_image(img * (1 - m) + white * m + (width * 0.015)[..., None])
    elif kind in ("ubin", "jalan_batu"):
        k = 4 if kind == "ubin" else 5
        ox = x * k + (0 if kind == "ubin" else (np.floor(y * k) % 2) * 0.5)
        w = width * 0 + noise(r, 6, 6, octaves=2) * (0.0 if kind == "ubin" else 0.09)
        ix, iy = np.floor(ox + w).astype(int) % k, np.floor(y * k + w).astype(int) % k
        variation = r.uniform(-0.22, 0.22, (k, k))[iy, ix] * (1 if kind == "ubin" else 2.0)
        gx, gy = (ox + w) % 1, (y * k + w) % 1
        edge = np.minimum(np.minimum(gx, 1 - gx), np.minimum(gy, 1 - gy))
        nat = 0.018 if kind == "ubin" else 0.05
        v = variation + width * 0.16 + np.where(np.minimum(gx, gy) < nat * 2.2, 0.3, 0)
        v = np.where(edge < nat, -0.85, v)
    elif kind == "bata":
        oy = np.floor(y * 8)
        ox = x * 4 + (oy % 2) * 0.5
        gx, gy = ox % 1, (y * 8) % 1
        variation = r.uniform(-0.45, 0.4, (8, 4))[oy.astype(int), np.floor(ox).astype(int) % 4]
        v = np.where((np.minimum(gx, 1 - gx) < 0.025) | (np.minimum(gy, 1 - gy) < 0.055), 1.5, variation + fine * 0.15)
    elif kind == "genteng":
        oy = np.floor(y * 6)
        gx, gy = (x * 6 + (oy % 2) * 0.5) % 1, (y * 6) % 1
        variation = r.uniform(-0.3, 0.3, (6, 6))[oy.astype(int), np.floor(x * 6 + (oy % 2) * 0.5).astype(int) % 6]
        curve = gy - (1 - 0.34 * (2 * gx - 1) ** 2)
        v = variation + 0.3 * gy + np.where(np.abs(curve) < 0.06, -1.3, 0) + np.where(np.abs(gx - 0.5) > 0.47, -0.8, 0) - np.where(curve > 0, 0.5, 0)
    elif kind in ("rumput", "semak"):
        return _blotches(color, r, 900 if kind == "rumput" else 420, (5, 15) if kind == "rumput" else (13, 30), kind)
    elif kind == "aspal":
        v = width * 0.3 + np.where(fine > 0.5, 0.28, 0) - np.where(fine < -0.55, 0.3, 0)
    elif kind == "bunga":
        im = _to_image(paint(color, width * 0.12))
        g = ImageDraw.Draw(im)
        for i in range(7):
            cx, cy, s = r.uniform(70, N - 70), r.uniform(70, N - 70), r.uniform(28, 48)
            for a in range(5):
                q = a * 1.2566 + i
                px, py = cx + np.cos(q) * s * 0.7, cy + np.sin(q) * s * 0.7
                g.ellipse([px - s * 0.5, py - s * 0.5, px + s * 0.5, py + s * 0.5], fill=["#fff1d6", "#f6c85f", "#f7b2a0"][i % 3])
            g.ellipse([cx - s * 0.36, cy - s * 0.36, cx + s * 0.36, cy + s * 0.36], fill="#7a3b2e")
        return im
    elif kind == "makanan":
        v = width * 0.45 + np.where(fine > 0.45, 0.35, 0)
    else:  # cardboard, leather, stone, soil
        grooves = noise(r, 16, 2, octaves=3) if kind == "kulit" else width
        v = grooves * 0.5 + np.where(fine > 0.6, 0.15, 0) - np.where((kind == "kulit") & (grooves < -0.25), 0.4, 0)
    return _to_image(paint(color, v))


def _to_image(a) -> Image.Image:
    return Image.fromarray((np.clip(a, 0, 1) * 255).astype(np.uint8))


def _blotches(color, r, count, size_range, kind) -> Image.Image:
    """Short overlapping brush strokes for grass and foliage; tiles at the edges."""
    im = _to_image(paint(color, np.full((N, N), -0.35)))
    g = ImageDraw.Draw(im)
    for i in range(count):
        cx, cy, s, a = r.uniform(0, N), r.uniform(0, N), r.uniform(*size_range), r.uniform(-0.6, 0.6) + (1.57 if kind == "rumput" else r.uniform(0, 3))
        value = -0.7 + 1.5 * i / count + r.uniform(-0.3, 0.3)
        c = tuple(int(v * 255) for v in np.clip(paint(color, np.array([[value * 0.85]]))[0, 0], 0, 1))
        ux, uy = np.cos(a) * s, np.sin(a) * s
        for ox in (-N, 0, N):
            for oy in (-N, 0, N):
                if -40 < cx + ox < N + 40 and -40 < cy + oy < N + 40:
                    X, Y, t = cx + ox, cy + oy, 0.16 if kind == "rumput" else 0.42
                    g.polygon([(X - ux, Y - uy), (X - uy * t, Y + ux * t), (X + ux, Y + uy), (X + uy * t, Y - ux * t)], fill=c)
    return im.filter(ImageFilter.GaussianBlur(0.6))


def font(size: int) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / "Baloo2-ExtraBold.ttf"), size)


def board_name(p: dict) -> str:
    return "papan-" + hashlib.sha256(repr(sorted(p.items())).encode()).hexdigest()[:12] + ".png"


def board(p: dict) -> Image.Image:
    """Posters, name boards, whiteboards, and screens. Text shrinks until it fits."""
    W = 768
    H = max(64, round(W * p["h"] / p["w"]))
    if H > 1024:
        W, H = round(W * 1024 / H), 1024
    r = _random(repr(p))
    background = paint(p["warna"], noise(r, 3, 3) * 0.16 + noise(r, 3, 16) * 0.12)
    im = _to_image(np.asarray(Image.fromarray((np.clip(background, 0, 1) * 255).astype(np.uint8)).resize((W, H))) / 255)
    g = ImageDraw.Draw(im)
    decoration, ink = p.get("hias", ""), p["tinta"]
    edge = round(min(W, H) * 0.05)
    top = 0
    if decoration == "papan":
        g.rounded_rectangle([edge, edge, W - edge, H - edge], edge * 1.5, outline=ink, width=max(3, edge // 4))
    elif decoration == "aplikasi":
        g.rectangle([0, 0, W, H * 0.11], fill=ink)
        for i in range(3):
            g.ellipse([20 + i * 30, H * 0.035, 38 + i * 30, H * 0.035 + 18], fill=["#e4572e", "#f2a541", "#7ac08a"][i])
        g.rectangle([0, H * 0.11, W * 0.24, H], fill="#c9dad0")
        if not p["teks"]:
            for i in range(6):
                g.rounded_rectangle([W * 0.3, H * (0.2 + i * 0.125), W * (0.3 + r.uniform(0.25, 0.62)), H * (0.255 + i * 0.125)], 8, fill=["#8fb0a8", "#f2a541"][i == 2])
        top = H * 0.13
    elif decoration in ("kopi", "ikan", "hati", "bintang", "buah", "matahari"):
        _draw_decoration(g, decoration, W / 2, H * 0.34, min(W, H) * 0.24, ink)
        top = H * 0.58
    line = [str(b) for b in p["teks"]]
    if line:
        space = (H - top - edge * 2.4) / len(line)
        left = W * 0.27 if decoration == "aplikasi" else edge * 2
        for i, b in enumerate(line):
            u = int(space * (0.86 if len(line) > 1 else 0.95))
            while u > 10 and g.textlength(b, font=font(u)) > W - left - edge * 2:
                u = int(u * 0.93)
            cx, cy = (left + W - edge * 2) / 2 if decoration != "aplikasi" else None, top + edge * 1.2 + space * (i + 0.5)
            g.text((cx, cy) if cx else (left, cy), b, font=font(u), fill=ink, anchor="mm" if cx else "lm")
    elif decoration == "":
        g.ellipse([W * 0.2, H * 0.16, W * 0.72, H * 0.16 + W * 0.52], fill="#f2a541")
        g.polygon([(0, H * 0.78), (W * 0.38, H * 0.46), (W * 0.7, H * 0.78)], fill="#1f7a6b")
        g.polygon([(W * 0.34, H * 0.84), (W * 0.72, H * 0.55), (W, H * 0.8), (W, H), (0, H), (0, H * 0.78)], fill="#33658a")
    return im


def _draw_decoration(g, kind, x, y, s, c):
    def e(a, b, w, h, f):
        g.ellipse([x + a * s - w * s, y + b * s - h * s, x + a * s + w * s, y + b * s + h * s], fill=f)
    if kind == "kopi":
        g.arc([x + s * 0.35, y - s * 0.2, x + s * 1.05, y + s * 0.5], -90, 90, fill=c, width=int(s * 0.14))
        g.rounded_rectangle([x - s * 0.7, y - s * 0.35, x + s * 0.7, y + s * 0.75], s * 0.3, fill=c)
        for i in (-0.35, 0, 0.35):
            g.line([(x + i * s, y - s * 0.55), (x + i * s + s * 0.1, y - s * 0.75), (x + i * s, y - s * 0.95)], fill=c, width=int(s * 0.09))
    elif kind == "ikan":
        e(-0.1, 0, 0.8, 0.45, c)
        g.polygon([(x + s * 0.55, y), (x + s * 1.1, y - s * 0.42), (x + s * 1.1, y + s * 0.42)], fill=c)
        e(-0.5, -0.1, 0.08, 0.08, "#fff4d8")
    elif kind == "hati":
        e(-0.36, -0.2, 0.42, 0.42, c)
        e(0.36, -0.2, 0.42, 0.42, c)
        g.polygon([(x - s * 0.74, y - s * 0.02), (x + s * 0.74, y - s * 0.02), (x, y + s * 0.85)], fill=c)
    elif kind == "buah":
        e(-0.32, 0.15, 0.5, 0.5, "#e4572e")
        e(0.38, 0.2, 0.46, 0.46, "#f2a541")
        g.line([(x - s * 0.3, y - s * 0.3), (x, y - s * 0.85), (x + s * 0.36, y - s * 0.25)], fill=c, width=int(s * 0.08))
    else:
        n = 5 if kind == "bintang" else 12
        pts = [(x + np.sin(i * np.pi / n) * s * (0.95 if i % 2 == 0 else (0.42 if n == 5 else 0.68)), y - np.cos(i * np.pi / n) * s * (0.95 if i % 2 == 0 else (0.42 if n == 5 else 0.68))) for i in range(2 * n)]
        g.polygon(pts, fill="#f2a541" if kind == "matahari" else c)
