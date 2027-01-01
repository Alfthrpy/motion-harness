"""Arranges a set from relations between props. Agents never write coordinates.

Axes: x to the right, y up, z toward the camera. The back wall is at z = -depth/2, the front side is open.
Heading 0 degrees = facing the camera; 90 = facing screen right.
"""
import math
import random
from dataclasses import dataclass, field

from ..suggest import choices
from .catalog import CATALOG

RELATIONS = {
    "menempel": "menempel pada dinding_belakang, dinding_kiri, dinding_kanan, atau dinding_depan (sisi kamera, hanya terlihat dari dalam); geser -1 sampai 1",
    "di_dinding": "tergantung di dinding pada ketinggian `tinggi` meter; geser -1 sampai 1",
    "di_atas": "berdiri di atas benda lain; geser [-1..1, -1..1]",
    "di_bawah_atap": "tergantung di langit-langit",
    "di_depan": "di depan benda lain sejauh `jarak` meter",
    "di_belakang": "di belakang benda lain",
    "di_kiri": "di kiri benda lain, dilihat dari kamera",
    "di_kanan": "di kanan benda lain, dilihat dari kamera",
    "dekat": "sekitar `jarak` meter dari benda lain, arah bebas",
    "area": "di lantai pada `x` dan `z` antara -1 (kiri, belakang) dan 1 (kanan, depan)",
}
WALLS = ("dinding_belakang", "dinding_kiri", "dinding_kanan", "dinding_depan")
HEADINGS = {"kamera": 0, "depan": 0, "kanan": 90, "belakang": 180, "kiri": -90}
POINT_KINDS = ("berdiri", "duduk", "taruh", "pandang")


@dataclass
class Box:
    """A placed prop. x, z centre of the base; y bottom; heading in degrees."""
    name: str
    x: float
    y: float
    z: float
    facing: float
    w: float
    h: float
    d: float
    content: dict = field(default_factory=dict)

    def along(self, side: float, front: float) -> tuple[float, float]:
        a = math.radians(self.facing)
        return self.x + side * math.cos(a) + front * math.sin(a), self.z - side * math.sin(a) + front * math.cos(a)

    def corners(self, slack: float = 0.0) -> list[tuple[float, float]]:
        base = CATALOG.get(self.content.get("jenis"), {}).get("alas")  # trees: only the trunk blocks
        w, d = (v * self.content.get("besar", 1) / 2 + slack for v in base) if base else (self.w / 2 + slack, self.d / 2 + slack)
        return [self.along(s * w, t * d) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def overlap(a: Box, b: Box, slack: float = 0.0) -> float:
    """Overlap depth of two bases (0 = not touching), by the separating axis test."""
    if a.y >= b.y + b.h - 0.01 or b.y >= a.y + a.h - 0.01:
        return 0.0
    inner = math.inf
    for k in (a, b):
        for off in (0, 90):
            r = math.radians(k.facing + off)
            u = (math.cos(r), -math.sin(r))
            pa = [p[0] * u[0] + p[1] * u[1] for p in a.corners(slack)]
            pb = [p[0] * u[0] + p[1] * u[1] for p in b.corners()]
            inner = min(inner, min(max(pa), max(pb)) - max(min(pa), min(pb)))
            if inner <= 0.005:
                return 0.0
    return inner


def check(layout: dict) -> list[str]:
    """All writing errors at once, before searching for positions."""
    errors = []
    for k in ("id", "ukuran", "benda", "titik"):
        if k not in layout:
            errors.append(f'denah: bagian "{k}" belum ada')
    if errors:
        return errors
    u = layout["ukuran"]
    if not (isinstance(u, list) and len(u) == 3 and all(isinstance(v, (int, float)) and v > 0 for v in u)):
        errors.append("ukuran: tulis [lebar, dalam, tinggi] dalam meter, misalnya [6, 5, 3]")
    names = [b.get("nama") for b in layout["benda"]]
    for i, b in enumerate(layout["benda"]):
        where = f"benda[{i}]" + (f' "{b.get("nama")}"' if b.get("nama") else "")
        if not b.get("nama"):
            errors.append(f"{where}: nama belum diisi")
        elif names.count(b["nama"]) > 1:
            errors.append(f"{where}: nama dipakai dua kali")
        if b.get("jenis") not in CATALOG:
            errors.append(f'{where}.jenis: "{b.get("jenis")}" tidak ada. {choices(b.get("jenis"), CATALOG)}')
        errors += _check_placement(where, b.get("letak"), names)
        if "menghadap" in b and b["menghadap"] not in HEADINGS and b["menghadap"] not in names and not isinstance(b["menghadap"], (int, float)):
            errors.append(f'{where}.menghadap: "{b["menghadap"]}" tidak ada. {choices(b["menghadap"], [*HEADINGS, *names])}')
    points = [t.get("nama") for t in layout["titik"]]
    for i, t in enumerate(layout["titik"]):
        where = f"titik[{i}]" + (f' "{t.get("nama")}"' if t.get("nama") else "")
        if not t.get("nama") or points.count(t["nama"]) > 1:
            errors.append(f"{where}: nama kosong atau dipakai dua kali")
        if t.get("jenis", "berdiri") not in POINT_KINDS:
            errors.append(f'{where}.jenis: "{t["jenis"]}" tidak ada. {choices(t["jenis"], POINT_KINDS)}')
        if t.get("jenis") in ("duduk", "taruh", "pandang"):
            if t.get("pada") not in names:
                errors.append(f'{where}.pada: isi nama benda tempat titik ini berada. {choices(t.get("pada"), names)}')
        else:
            errors += _check_placement(where, t.get("letak"), names)
    if not any(t.get("jenis", "berdiri") == "berdiri" for t in layout["titik"]):
        errors.append("titik: perlu minimal satu titik berjenis berdiri untuk tokoh")
    return errors


def _check_placement(where: str, placement, names: list) -> list[str]:
    if not isinstance(placement, dict) or "hub" not in placement:
        return [f'{where}.letak: tulis hubungan, misalnya {{"hub": "menempel", "ke": "dinding_belakang", "geser": 0}}']
    hub, target = placement["hub"], placement.get("ke")
    if hub not in RELATIONS:
        return [f'{where}.letak.hub: "{hub}" tidak ada. {choices(hub, RELATIONS)}']
    if hub in ("menempel", "di_dinding") and target not in WALLS:
        return [f'{where}.letak.ke: "{target}" bukan dinding. {choices(target, WALLS)}']
    if hub in ("di_atas", "di_depan", "di_belakang", "di_kiri", "di_kanan", "dekat") and target not in names:
        return [f'{where}.letak.ke: "{target}" tidak ada di daftar benda. {choices(target, names)}']
    return []


def _g(v, i=0, default=0.0):
    if isinstance(v, (list, tuple)):
        return float(v[i]) if i < len(v) else default
    return float(v) if isinstance(v, (int, float)) and i == 0 else default


class Arranger:
    def __init__(self, layout: dict, seed: int = 0):
        self.layout, self.random = layout, random.Random(f"{layout['id']}/{seed}")
        self.W, self.D, self.H = map(float, layout["ukuran"])
        self.placed: dict[str, Box] = {}
        self.errors: list[str] = []
        self.is_open = layout.get("jenis") == "luar"

    def _facing(self, b: dict, x: float, z: float, default: float) -> float:
        m = b.get("menghadap")
        if isinstance(m, (int, float)):
            return float(m)
        if m in HEADINGS:
            return HEADINGS[m]
        if m in self.placed:
            q = self.placed[m]
            corners = math.degrees(math.atan2(q.x - x, q.z - z))
            return round(corners / 90) * 90 if q.w > 0.9 and abs(corners - round(corners / 90) * 90) < 35 else corners
        return default

    def candidates(self, b: dict, w: float, h: float, d: float):
        """Possible positions, best match to the request first. Yields (penalty, Box)."""
        L, hub = b["letak"], b["letak"]["hub"]
        name, content = b["nama"], b

        def create(x, z, facing, y=0.0):
            return Box(name, x, y, z, facing, w, h, d, content)

        offsets = [0.0] + [s * i * 0.12 for i in range(1, 14) for s in (1, -1)]
        if hub in ("menempel", "di_dinding"):
            side = L["ke"]
            y = 0.0 if hub == "menempel" else float(L.get("tinggi", 1.5))
            span = (self.W if side in ("dinding_belakang", "dinding_depan") else self.D) / 2 - w / 2 - 0.05
            for g in offsets:
                u = max(-span, min(span, _g(L.get("geser", 0)) * span + g))
                density = d / 2 + (0.02 if hub == "menempel" else 0.0)
                if side == "dinding_belakang":
                    k = create(u, -self.D / 2 + density, 0, y)
                elif side == "dinding_depan":
                    k = create(u, self.D / 2 - density, 180, y)
                else:
                    s = -1 if side == "dinding_kiri" else 1
                    k = create(s * (self.W / 2 - density), u, -s * 90, y)
                yield abs(g), k
        elif hub == "di_bawah_atap":
            for g in offsets:
                for g2 in (0, 0.3, -0.3):
                    yield abs(g) + abs(g2), create(_g(L.get("geser", 0)) * (self.W / 2 - w) + g, _g(L.get("geser", 0), 1) * (self.D / 2 - d) + g2, self._facing(b, 0, 0, 0), self.H - h)
        elif hub == "area":
            for g in offsets:
                for g2 in offsets[:13]:
                    x, z = _g(L.get("x", 0)) * (self.W / 2 - w / 2 - 0.1) + g, _g(L.get("z", 0)) * (self.D / 2 - d / 2 - 0.1) + g2
                    yield abs(g) + abs(g2), create(x, z, self._facing(b, x, z, 0))
        elif hub == "di_atas":
            q = self.placed[L["ke"]]
            top = q.y + CATALOG[q.content["jenis"]].get("permukaan", q.h / q.content.get("besar", 1)) * q.content.get("besar", 1)
            for g in offsets[:15]:
                for g2 in (0, 0.08, -0.08, 0.16, -0.16):
                    bw, bd = max(0, q.w / 2 - w / 2 - 0.03), max(0, q.d / 2 - d / 2 - 0.03)
                    s, t = max(-bw, min(bw, _g(L.get("geser", 0)) * bw + g)), max(-bd, min(bd, _g(L.get("geser", 0), 1) * bd + g2))
                    x, z = q.along(s, t)
                    yield abs(g) + abs(g2), create(x, z, self._facing(b, x, z, q.facing), top)
        else:
            q = self.placed[L["ke"]]
            distance = float(L.get("jarak", 0.08 if hub != "dekat" else 0.6))
            if hub == "dekat":
                start = self.random.random() * 6.28
                for extra in (0, 0.15, 0.3, 0.5, 0.8):
                    for i in range(16):
                        a, r = start + i * math.pi / 8, max(q.w, q.d) / 2 + max(w, d) / 2 + distance + extra
                        x, z = q.x + math.sin(a) * r, q.z + math.cos(a) * r
                        yield extra + (0.25 if z < q.z else 0), create(x, z, self._facing(b, x, z, 0))
            elif hub in ("di_depan", "di_belakang"):
                s = 1 if hub == "di_depan" else -1
                for extra in (0, 0.1, 0.2, 0.35):
                    for g in offsets[:17]:
                        x, z = q.along(_g(L.get("geser", 0)) * max(0, q.w / 2 - w / 2) + g, s * (q.d / 2 + d / 2 + distance + extra))
                        yield abs(g) + extra, create(x, z, self._facing(b, x, z, q.facing + (180 if hub == "di_depan" and CATALOG[b["jenis"]].get("dudukan") else 0)))
            else:
                s = -1 if hub == "di_kiri" else 1
                width = max(abs(p[0] - q.x) for p in q.corners())
                for extra in (0, 0.1, 0.25, 0.45):
                    for g in offsets[:15]:
                        x, z = q.x + s * (width + w / 2 + distance + extra), q.z + g
                        yield abs(g) + extra, create(x, z, self._facing(b, x, z, 0 if CATALOG[b["jenis"]].get("dudukan") else q.facing))

    def _score(self, k: Box) -> tuple[float, str]:
        """The penalty and its main blocker."""
        overflow = max([abs(p[0]) - self.W / 2 for p in k.corners()] + [abs(p[1]) - self.D / 2 for p in k.corners()])
        if overflow > 0.03 and not self.is_open:
            return 50 + overflow * 10, "dinding"
        base = CATALOG[k.content["jenis"]].get("tembus") if k.content.get("jenis") in CATALOG else False
        worst, blocker = 0.0, ""
        for q in self.placed.values():
            support = k.content.get("letak", {}).get("hub") == "di_atas" and k.content["letak"]["ke"] == q.name
            if base or support or CATALOG[q.content["jenis"]].get("tembus"):
                continue
            t = overlap(k, q)
            if t > worst:
                worst, blocker = t, q.name
        return worst * 40, blocker

    def arrange(self) -> dict[str, Box]:
        remaining = {b["nama"]: b for b in self.layout["benda"]}
        while remaining:
            ready = [b for b in remaining.values() if b["letak"].get("ke") not in remaining and b.get("menghadap") not in remaining]
            if not ready:
                ready = [b for b in remaining.values() if b["letak"].get("ke") not in remaining]
            if not ready:
                self.errors.append(f"benda {', '.join(remaining)}: saling menunggu. Salah satunya harus menempel dinding atau memakai area")
                break
            # big ones first, so small props adapt
            b = max(ready, key=lambda b: (b["letak"]["hub"] in ("menempel", "di_dinding"), _area(b)))
            del remaining[b["nama"]]
            K = CATALOG[b["jenis"]]
            w, h, d = (v * b.get("besar", 1) for v in b.get("ukuran") or K["ukuran"])
            best = None
            for penalty, k in self.candidates(b, w, h, d):
                collision, blocker = self._score(k)
                if best is None or penalty + collision < best[0]:
                    best = (penalty + collision, k, collision, blocker)
                if collision == 0 and penalty <= 0:
                    break
            if best is None:
                continue
            _, k, collision, blocker = best
            if collision > 0.4:
                self.errors.append(f'benda "{b["nama"]}": tidak muat {b["letak"]["hub"]} {b["letak"].get("ke", "")}'.rstrip() + f", terhalang {blocker} ({collision / 40 * 100:.0f} cm)" * (blocker != "dinding") + " karena keluar ruangan" * (blocker == "dinding") + ". Geser, kecilkan (besar: 0.8), pindahkan salah satunya, atau perbesar ruangan")
            self.placed[b["nama"]] = k
        return self.placed

    def points(self) -> dict[str, dict]:
        result = {}
        for t in self.layout["titik"]:
            kind, name = t.get("jenis", "berdiri"), t["nama"]
            if kind == "berdiri":
                b = {"nama": name, "jenis": "_orang", "letak": t["letak"], "menghadap": t.get("menghadap", "kamera")}
                if t["letak"].get("ke") in WALLS or t["letak"].get("ke") in self.placed or "ke" not in t["letak"]:
                    best = min(((p + self._score(k)[0], k, self._score(k)) for p, k in self.candidates(b, 0.5, 1.7, 0.4)), key=lambda q: q[0], default=None)
                    if best is None:
                        continue
                    _, k, (collision, blocker) = best
                    if collision > 1.2:
                        self.errors.append(f'titik "{name}": tokoh tidak muat berdiri di sana, terhalang {blocker}. Tambah jarak atau pindahkan')
                    result[name] = {"pos": [round(k.x, 3), 0, round(k.z, 3)], "jenis": "berdiri", "hadap": round(k.facing, 1)}
                continue
            q = self.placed.get(t["pada"])
            if not q:
                continue
            K = CATALOG[q.content["jenis"]]
            scale = q.content.get("besar", 1)
            if kind == "duduk":
                if "dudukan" not in K:
                    self.errors.append(f'titik "{name}": {q.content["jenis"]} tidak bisa diduduki. {choices("", [k for k, v in CATALOG.items() if "dudukan" in v])}')
                    continue
                g = _g(t.get("geser", 0))
                min_offset = min(0.43, q.w / 2 - 0.2)  # two people on one bench: 0.65 m wide heads must not collide
                x, z = q.along((1 if g > 0 else -1) * max(abs(g) * (q.w / 2 - 0.25), min_offset) if g and q.w > 0.7 else 0, 0.04)
                result[name] = {"pos": [round(x, 3), 0, round(z, 3)], "jenis": "duduk", "hadap": round(q.facing, 1), "tinggi": round(K["dudukan"] * scale, 3)}
            elif kind == "taruh":
                x, z = q.along(_g(t.get("geser", 0)) * max(0, q.w / 2 - 0.12), _g(t.get("geser", 0), 1, 0.4) * max(0, q.d / 2 - 0.1))
                result[name] = {"pos": [round(x, 3), round(q.y + K.get("permukaan", q.h / scale) * scale, 3), round(z, 3)], "jenis": "taruh"}
            else:
                result[name] = {"pos": [round(q.x, 3), round(q.y + q.h / 2, 3), round(q.z, 3)], "jenis": "pandang"}
        return result


def _area(b: dict) -> float:
    w, _, d = b.get("ukuran") or CATALOG[b["jenis"]]["ukuran"]
    return w * d


def arrange(layout: dict) -> tuple[dict[str, Box], dict[str, dict], list[str]]:
    """Try several fixed random orders; use the one with the fewest errors."""
    errors = check(layout)
    if errors:
        return {}, {}, errors[:12]
    best = None
    for seed in range(6):
        p = Arranger(layout, seed)
        placed = p.arrange()
        points = p.points()
        if best is None or len(p.errors) < len(best[2]):
            best = (placed, points, p.errors)
        if not p.errors:
            break
    return best
