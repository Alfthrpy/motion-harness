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
    "against": "menempel pada dinding_belakang, dinding_kiri, dinding_kanan, atau dinding_depan (sisi kamera, hanya terlihat dari dalam); shift -1 sampai 1",
    "on_wall": "tergantung di dinding pada ketinggian `height` meter; shift -1 sampai 1",
    "on_top_of": "berdiri di atas benda lain; shift [-1..1, -1..1]",
    "hanging": "tergantung di langit-langit",
    "in_front_of": "di depan benda lain sejauh `distance_apart` meter",
    "behind": "di belakang benda lain",
    "left_of": "di kiri benda lain, dilihat dari kamera",
    "right_of": "di kanan benda lain, dilihat dari kamera",
    "near": "sekitar `distance_apart` meter dari benda lain, arah bebas",
    "area": "di lantai pada `x` dan `z` antara -1 (kiri, belakang) dan 1 (kanan, depan)",
}
WALLS = ("back_wall", "left_wall", "right_wall", "front_wall")
HEADINGS = {"camera": 0, "front": 0, "right": 90, "back": 180, "left": -90}
POINT_KINDS = ("stand", "sit", "lie", "surface", "look")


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
        base = CATALOG.get(self.content.get("kind"), {}).get("footprint")  # trees: only the trunk blocks
        w, d = (v * self.content.get("scale", 1) / 2 + slack for v in base) if base else (self.w / 2 + slack, self.d / 2 + slack)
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
    for k in ("id", "size", "props", "points"):
        if k not in layout:
            errors.append(f'denah: bagian "{k}" belum ada')
    if errors:
        return errors
    u = layout["size"]
    if not (isinstance(u, list) and len(u) == 3 and all(isinstance(v, (int, float)) and v > 0 for v in u)):
        errors.append("ukuran: tulis [lebar, dalam, tinggi] dalam meter, misalnya [6, 5, 3]")
    names = [b.get("name") for b in layout["props"]]
    for i, b in enumerate(layout["props"]):
        where = f"props[{i}]" + (f' "{b.get("name")}"' if b.get("name") else "")
        if not b.get("name"):
            errors.append(f"{where}: nama belum diisi")
        elif names.count(b["name"]) > 1:
            errors.append(f"{where}: nama dipakai dua kali")
        if b.get("kind") not in CATALOG:
            errors.append(f'{where}.kind: "{b.get("kind")}" tidak ada. {choices(b.get("kind"), CATALOG)}')
        errors += _check_placement(where, b.get("position"), names)
        if "look_at" in b and b["look_at"] not in HEADINGS and b["look_at"] not in names and not isinstance(b["look_at"], (int, float)):
            errors.append(f'{where}.look_at: "{b["look_at"]}" tidak ada. {choices(b["look_at"], [*HEADINGS, *names])}')
    points = [t.get("name") for t in layout["points"]]
    for i, t in enumerate(layout["points"]):
        where = f"points[{i}]" + (f' "{t.get("name")}"' if t.get("name") else "")
        if not t.get("name") or points.count(t["name"]) > 1:
            errors.append(f"{where}: nama kosong atau dipakai dua kali")
        if t.get("kind", "stand") not in POINT_KINDS:
            errors.append(f'{where}.kind: "{t["kind"]}" tidak ada. {choices(t["kind"], POINT_KINDS)}')
        if t.get("kind") in ("sit", "lie", "surface", "look"):
            if t.get("of") not in names:
                errors.append(f'{where}.of: isi nama benda tempat titik ini berada. {choices(t.get("of"), names)}')
        else:
            errors += _check_placement(where, t.get("position"), names)
            if (t.get("position") or {}).get("relation") == "on_top_of":
                errors.append(f'{where}: tokoh tidak bisa berdiri di atas benda. Untuk berbaring atau duduk pakai {{"kind": "lie" atau "sit", "of": "{t["position"].get("to", "")}"}}; untuk tempat menaruh benda, "surface"')
    if not any(t.get("kind", "stand") == "stand" for t in layout["points"]):
        errors.append("titik: perlu minimal satu titik berjenis berdiri untuk tokoh")
    return errors


def _check_placement(where: str, placement, names: list) -> list[str]:
    if not isinstance(placement, dict) or "relation" not in placement:
        return [f'{where}.position: tulis hubungan, misalnya {{"relation": "against", "to": "back_wall", "shift": 0}}']
    hub, target = placement["relation"], placement.get("to")
    if hub not in RELATIONS:
        return [f'{where}.position.relation: "{hub}" tidak ada. {choices(hub, RELATIONS)}']
    if hub in ("against", "on_wall") and target not in WALLS:
        return [f'{where}.position.to: "{target}" bukan dinding. {choices(target, WALLS)}']
    if hub in ("on_top_of", "in_front_of", "behind", "left_of", "right_of", "near") and target not in names:
        return [f'{where}.position.to: "{target}" tidak ada di daftar benda. {choices(target, names)}']
    return []


def _g(v, i=0, default=0.0):
    if isinstance(v, (list, tuple)):
        return float(v[i]) if i < len(v) else default
    return float(v) if isinstance(v, (int, float)) and i == 0 else default


class Arranger:
    def __init__(self, layout: dict, seed: int = 0):
        self.layout, self.random = layout, random.Random(f"{layout['id']}/{seed}")
        self.W, self.D, self.H = map(float, layout["size"])
        self.placed: dict[str, Box] = {}
        self.errors: list[str] = []
        self.is_open = layout.get("kind") == "outdoor"

    def _facing(self, b: dict, x: float, z: float, default: float) -> float:
        m = b.get("look_at")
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
        L, hub = b["position"], b["position"]["relation"]
        name, content = b["name"], b

        def create(x, z, facing, y=0.0):
            return Box(name, x, y, z, facing, w, h, d, content)

        offsets = [0.0] + [s * i * 0.12 for i in range(1, 14) for s in (1, -1)]
        if hub in ("against", "on_wall"):
            side = L["to"]
            y = 0.0 if hub == "against" else float(L.get("height", 1.5))
            span = (self.W if side in ("back_wall", "front_wall") else self.D) / 2 - w / 2 - 0.05
            for g in offsets:
                u = max(-span, min(span, _g(L.get("shift", 0)) * span + g))
                density = d / 2 + (0.02 if hub == "against" else 0.0)
                if side == "back_wall":
                    k = create(u, -self.D / 2 + density, 0, y)
                elif side == "front_wall":
                    k = create(u, self.D / 2 - density, 180, y)
                else:
                    s = -1 if side == "left_wall" else 1
                    k = create(s * (self.W / 2 - density), u, -s * 90, y)
                yield abs(g), k
        elif hub == "hanging":
            for g in offsets:
                for g2 in (0, 0.3, -0.3):
                    yield abs(g) + abs(g2), create(_g(L.get("shift", 0)) * (self.W / 2 - w) + g, _g(L.get("shift", 0), 1) * (self.D / 2 - d) + g2, self._facing(b, 0, 0, 0), self.H - h)
        elif hub == "area":
            for g in offsets:
                for g2 in offsets[:13]:
                    x, z = _g(L.get("x", 0)) * (self.W / 2 - w / 2 - 0.1) + g, _g(L.get("z", 0)) * (self.D / 2 - d / 2 - 0.1) + g2
                    yield abs(g) + abs(g2), create(x, z, self._facing(b, x, z, 0))
        elif hub == "on_top_of":
            q = self.placed[L["to"]]
            top = q.y + CATALOG[q.content["kind"]].get("surface", q.h / q.content.get("scale", 1)) * q.content.get("scale", 1)
            for g in offsets[:15]:
                for g2 in (0, 0.08, -0.08, 0.16, -0.16):
                    bw, bd = max(0, q.w / 2 - w / 2 - 0.03), max(0, q.d / 2 - d / 2 - 0.03)
                    s, t = max(-bw, min(bw, _g(L.get("shift", 0)) * bw + g)), max(-bd, min(bd, _g(L.get("shift", 0), 1) * bd + g2))
                    x, z = q.along(s, t)
                    yield abs(g) + abs(g2), create(x, z, self._facing(b, x, z, q.facing), top)
        else:
            q = self.placed[L["to"]]
            distance = float(L.get("distance_apart", 0.08 if hub != "near" else 0.6))
            if hub == "near":
                start = self.random.random() * 6.28
                for extra in (0, 0.15, 0.3, 0.5, 0.8):
                    for i in range(16):
                        a, r = start + i * math.pi / 8, max(q.w, q.d) / 2 + max(w, d) / 2 + distance + extra
                        x, z = q.x + math.sin(a) * r, q.z + math.cos(a) * r
                        yield extra + (0.25 if z < q.z else 0), create(x, z, self._facing(b, x, z, 0))
            elif hub in ("in_front_of", "behind"):
                s = 1 if hub == "in_front_of" else -1
                for extra in (0, 0.1, 0.2, 0.35):
                    for g in offsets[:17]:
                        x, z = q.along(_g(L.get("shift", 0)) * max(0, q.w / 2 - w / 2) + g, s * (q.d / 2 + d / 2 + distance + extra))
                        yield abs(g) + extra, create(x, z, self._facing(b, x, z, q.facing + (180 if hub == "in_front_of" and CATALOG[b["kind"]].get("seat") else 0)))
            else:
                s = -1 if hub == "left_of" else 1
                width = max(abs(p[0] - q.x) for p in q.corners())
                for extra in (0, 0.1, 0.25, 0.45):
                    for g in offsets[:15]:
                        x, z = q.x + s * (width + w / 2 + distance + extra), q.z + g
                        yield abs(g) + extra, create(x, z, self._facing(b, x, z, 0 if CATALOG[b["kind"]].get("seat") else q.facing))

    def _score(self, k: Box) -> tuple[float, str]:
        """The penalty and its main blocker."""
        overflow = max([abs(p[0]) - self.W / 2 for p in k.corners()] + [abs(p[1]) - self.D / 2 for p in k.corners()])
        if overflow > 0.03 and not self.is_open:
            return 50 + overflow * 10, "dinding"
        base = CATALOG[k.content["kind"]].get("see_through") if k.content.get("kind") in CATALOG else False
        worst, blocker = 0.0, ""
        for q in self.placed.values():
            support = k.content.get("position", {}).get("relation") == "on_top_of" and k.content["position"]["to"] == q.name
            if base or support or CATALOG[q.content["kind"]].get("see_through"):
                continue
            t = overlap(k, q)
            if t > worst:
                worst, blocker = t, q.name
        return worst * 40, blocker

    def arrange(self) -> dict[str, Box]:
        remaining = {b["name"]: b for b in self.layout["props"]}
        while remaining:
            ready = [b for b in remaining.values() if b["position"].get("to") not in remaining and b.get("look_at") not in remaining]
            if not ready:
                ready = [b for b in remaining.values() if b["position"].get("to") not in remaining]
            if not ready:
                self.errors.append(f"benda {', '.join(remaining)}: saling menunggu. Salah satunya harus menempel dinding atau memakai area")
                break
            # big ones first, so small props adapt
            b = max(ready, key=lambda b: (b["position"]["relation"] in ("against", "on_wall"), _area(b)))
            del remaining[b["name"]]
            K = CATALOG[b["kind"]]
            w, h, d = (v * b.get("scale", 1) for v in b.get("size") or K["size"])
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
                self.errors.append(f'benda "{b["name"]}": tidak muat {b["position"]["relation"]} {b["position"].get("to", "")}'.rstrip() + f", terhalang {blocker} ({collision / 40 * 100:.0f} cm)" * (blocker != "dinding") + " karena keluar ruangan" * (blocker == "dinding") + ". Geser, kecilkan (scale: 0.8), pindahkan salah satunya, atau perbesar ruangan")
            self.placed[b["name"]] = k
        return self.placed

    def _bedside(self, q: Box) -> tuple[int, tuple[float, float] | None]:
        """The long side of a bed with room to stand (1 or -1), and where the feet land when getting up."""
        best = (math.inf, 1, None)
        for side in (1, -1):
            for front in (0.1, 0.45, -0.25):
                x, z = q.along(side * (q.w / 2 + 0.32), front)
                penalty, _ = self._score(Box("_bedside", x, 0, z, q.facing, 0.4, 1.7, 0.4, {"kind": "_orang", "position": {}}))
                cost = penalty + math.hypot(x, z) * 0.5  # when both sides fit, the one facing the room
                if cost < best[0] - 0.01:
                    best = (cost, side, (x, z) if penalty < 4 else None)
        return best[1], best[2]

    def points(self) -> dict[str, dict]:
        result = {}
        for t in self.layout["points"]:
            kind, name = t.get("kind", "stand"), t["name"]
            if kind == "stand":
                b = {"name": name, "kind": "_orang", "position": t["position"], "look_at": t.get("look_at", "camera")}
                if t["position"].get("to") in WALLS or t["position"].get("to") in self.placed or "to" not in t["position"]:
                    best = min(((p + self._score(k)[0], k, self._score(k)) for p, k in self.candidates(b, 0.5, 1.7, 0.4)), key=lambda q: q[0], default=None)
                    if best is None:
                        continue
                    _, k, (collision, blocker) = best
                    if collision > 1.2:
                        self.errors.append(f'titik "{name}": tokoh tidak muat berdiri di sana, terhalang {blocker}. Tambah jarak atau pindahkan')
                    result[name] = {"pos": [round(k.x, 3), 0, round(k.z, 3)], "kind": "stand", "facing": round(k.facing, 1)}
                continue
            q = self.placed.get(t["of"])
            if not q:
                continue
            K = CATALOG[q.content["kind"]]
            scale = q.content.get("scale", 1)
            if kind == "sit":
                if "seat" not in K:
                    self.errors.append(f'titik "{name}": {q.content["kind"]} tidak bisa diduduki. {choices("", [k for k, v in CATALOG.items() if "seat" in v])}')
                    continue
                if "lie" in K:  # the edge of a bed, on the side with room for the legs
                    side, _ = self._bedside(q)
                    x, z = q.along(side * (q.w / 2 - 0.22), _g(t.get("shift", 0)) * (q.d / 2 - 0.3) + 0.1)
                    result[name] = {"pos": [round(x, 3), 0, round(z, 3)], "kind": "sit", "facing": round(q.facing + 90 * side, 1), "height": round(K["seat"] * scale, 3)}
                    continue
                g = _g(t.get("shift", 0))
                min_offset = min(0.43, q.w / 2 - 0.2)  # two people on one bench: 0.65 m wide heads must not collide
                x, z = q.along((1 if g > 0 else -1) * max(abs(g) * (q.w / 2 - 0.25), min_offset) if g and q.w > 0.7 else 0, 0.04)
                result[name] = {"pos": [round(x, 3), 0, round(z, 3)], "kind": "sit", "facing": round(q.facing, 1), "height": round(K["seat"] * scale, 3)}
            elif kind == "lie":
                if "lie" not in K:
                    self.errors.append(f'titik "{name}": {q.content["kind"]} tidak bisa ditiduri. {choices("", [k for k, v in CATALOG.items() if "lie" in v])}')
                    continue
                side, beside = self._bedside(q)
                if beside is None:
                    self.errors.append(f'titik "{name}": tidak ada tempat berdiri di samping {q.name}. Beri jarak sekitar 0.6 meter di salah satu sisinya')
                    continue
                result[name] = {"pos": [round(q.x, 3), 0, round(q.z, 3)], "kind": "lie", "facing": round(q.facing + 90 * side, 1), "height": round(K["seat"] * scale, 3),
                                "head": round(q.facing + 180, 1), "length": round(q.d, 3), "cover": q.content.get("color", K["lie"]), "beside": [round(v, 3) for v in beside]}
            elif kind == "surface":
                x, z = q.along(_g(t.get("shift", 0)) * max(0, q.w / 2 - 0.12), _g(t.get("shift", 0), 1, 0.4) * max(0, q.d / 2 - 0.1))
                result[name] = {"pos": [round(x, 3), round(q.y + K.get("surface", q.h / scale) * scale, 3), round(z, 3)], "kind": "surface"}
            else:
                result[name] = {"pos": [round(q.x, 3), round(q.y + q.h / 2, 3), round(q.z, 3)], "kind": "look"}
        return result


def _area(b: dict) -> float:
    w, _, d = b.get("size") or CATALOG[b["kind"]]["size"]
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
