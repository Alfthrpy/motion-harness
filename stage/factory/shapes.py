"""Geometry assembler: every shape is made of patches (point grids) that directly own a place in the light map."""
import math

import numpy as np

from .textures import SCALE, board_name, parse


def rotation(rx=0.0, ry=0.0, rz=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X


class Assembler:
    def __init__(self):
        self.patches: list[dict] = []
        self.boards: dict[str, dict] = {}
        self.screens: list[dict] = []
        self.M, self.T, self.scale = np.eye(3), np.zeros(3), 1.0
        self.r = None
        self.name = ""

    def place(self, x, y, z, facing, scale, name, r):
        self.M, self.T, self.scale, self.name, self.r = rotation(0, math.radians(facing), 0), np.array([x, y, z], float), scale, name, r

    def add(self, P, N, material, uv, size, density=1.0, discard=None, double_sided=False, R=None, center=None):
        """P, N: (rows, columns, 3). uv in metres; size = (width, height) of the chart in metres."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        if R is not None:
            P, N = (P - center) @ R.T + center, N @ R.T
        P = (P * self.scale) @ self.M.T + self.T
        N = N @ self.M.T
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
        uv = np.asarray(uv, float) * (self.scale if material[0] != "!" else 1)
        if material[0] != "!":
            kind, _ = parse(material)
            uv = uv / SCALE.get(kind, 1.0)
        self.patches.append({"P": P, "N": N, "uv": uv, "material": material, "size": (max(size[0] * self.scale, 1e-3), max(size[1] * self.scale, 1e-3)), "density": density, "discard": discard, "two": double_sided, "name": self.name})

    def _shift(self):
        return (self.r.random() * 3, self.r.random() * 3) if self.r else (0, 0)

    # --- basic shapes
    def box(self, w, h, d, x, y, z, material, round=0.0, rotate=None):
        H = np.array([w, h, d]) / 2
        r = min(round, *(H * 0.98))
        s = 0 if r <= 0.0015 else 1 if r < 0.028 else 3
        c, R = np.array([x, y, z], float), rotation(*rotate) if rotate else None
        gu, gv = self._shift()
        grain = parse(material)[0] == "kayu"
        for a, b, n, mark in ((0, 1, 2, 1), (0, 1, 2, -1), (2, 1, 0, -1), (2, 1, 0, 1), (0, 2, 1, 1), (0, 2, 1, -1)):
            def ticks(i):
                if not s:
                    return np.array([-H[i], H[i]])
                k = H[i] - r + r * np.arange(s + 1) / s
                return np.concatenate([-k[::-1], k])
            U, V = np.meshgrid(ticks(a), ticks(b))
            P = np.zeros((*U.shape, 3))
            P[..., a], P[..., b], P[..., n] = U, V, mark * H[n]
            if s:
                inner = np.clip(P, -(H - r), H - r)
                N = P - inner
                N /= np.linalg.norm(N, axis=-1, keepdims=True)
                P = inner + N * r
            else:
                N = np.zeros_like(P)
                N[..., n] = mark
            u, v = U, -V if b == 1 else V
            if grain and H[b] > H[a]:
                u, v = v, u
            self.add(P + c, N, material, np.stack([u + gu, v + gv], -1), (2 * H[a], 2 * H[b]), R=R, center=c)

    def lathe(self, profile, x, y, z, material, sides=24, R=None):
        """Solid of revolution from a profile [(radius, height)] from the outer bottom to the top."""
        p = np.array(profile, float)
        d = np.diff(p, axis=0)
        L = np.maximum(np.hypot(*d.T), 1e-9)
        n = np.stack([d[:, 1], -d[:, 0]], -1) / L[:, None]
        rows, normal, breaks = [p[0]], [n[0]], []
        for i in range(1, len(p) - 1):
            if n[i - 1] @ n[i] > 0.72:
                rows.append(p[i])
                normal.append(n[i - 1] + n[i])
            else:
                rows += [p[i], p[i]]
                normal += [n[i - 1], n[i]]
                breaks.append(len(rows) - 2)
        rows.append(p[-1])
        normal.append(n[-1])
        B, Nn = np.array(rows), np.array(normal)
        a = np.linspace(0, math.tau, sides + 1)
        sn, cs = np.sin(a), np.cos(a)
        P = np.stack([B[:, :1] * sn, np.repeat(B[:, 1:], sides + 1, 1), B[:, :1] * cs], -1)
        N = np.stack([Nn[:, :1] * sn, np.repeat(Nn[:, 1:], sides + 1, 1), Nn[:, :1] * cs], -1)
        travelled = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(B, axis=0).T))])
        rm = float(p[:, 0].max())
        perimeter = math.tau * rm
        repeat = max(1, round(perimeter / SCALE.get(parse(material)[0], 1.0))) * SCALE.get(parse(material)[0], 1.0)
        uv = np.stack(np.broadcast_arrays((a / math.tau * repeat)[None], -travelled[:, None]), -1)
        c = np.array([x, y, z], float)
        self.add(P + c, N, material, uv, (perimeter, travelled[-1]), discard=[(i, None) for i in breaks], R=R, center=c)

    def cylinder(self, r, h, x, y, z, material, rotate=None, round=0.0, sides=None):
        b = min(round, r * 0.9, h * 0.45)
        t = h / 2
        profile = [(0, -t), (r - b, -t), (r, -t + b), (r, t - b), (r - b, t), (0, t)] if b > 0 else [(0, -t), (r, -t), (r, t), (0, t)]
        self.lathe(profile, x, y, z, material, sides or (12 if r < 0.05 else 20 if r < 0.2 else 32), rotation(*rotate) if rotate else None)

    def ball(self, r, x, y, z, material, flatness=1.0, roughness=0.0):
        n, m = (8, 12) if r < 0.06 else (14, 22)
        t, a = np.linspace(-math.pi / 2, math.pi / 2, n + 1), np.linspace(0, math.tau, m + 1)
        N = np.stack([np.cos(t)[:, None] * np.sin(a), np.repeat(np.sin(t)[:, None], m + 1, 1), np.cos(t)[:, None] * np.cos(a)], -1)
        kind = parse(material)[0]
        roughness = roughness or (0.09 if kind == "semak" else 0)
        k = 1.0
        if roughness and self.r:
            f = [self.r.uniform(0, 6) for _ in range(3)]
            k = 1 + roughness * (np.sin(N[..., 0] * 7 + f[0]) * np.sin(N[..., 1] * 6 + f[1]) + np.sin(N[..., 2] * 8 + f[2]))[..., None]
        P = N * r * k * np.array([1, flatness, 1]) + np.array([x, y, z])
        gu, gv = self._shift()
        uv = np.stack(np.broadcast_arrays(a[None] * r + gu, -t[:, None] * r + gv), -1)
        self.add(P, N * np.array([1, 1 / flatness, 1]), material, uv, (math.tau * r, math.pi * r))

    def _pipe(self, points, r, material, sides=10, close_=True):
        q = np.array(points, float)
        direction = np.gradient(q, axis=0)
        direction /= np.linalg.norm(direction, axis=1, keepdims=True)
        ref = np.array([0, 0, 1.0]) if abs(direction[0][2]) < 0.9 else np.array([1.0, 0, 0])
        a = np.linspace(0, math.tau, sides + 1)
        P, N = [], []
        for c, t in zip(q, direction):
            u = np.cross(t, ref)
            u /= np.linalg.norm(u)
            w = np.cross(t, u)
            n = np.cos(-a)[:, None] * u + np.sin(-a)[:, None] * w
            P.append(c + n * r)
            N.append(n)
        discard = []
        if close_:
            P = [np.repeat(q[:1], sides + 1, 0), P[0], *P, P[-1], np.repeat(q[-1:], sides + 1, 0)]
            N = [np.tile(-direction[0], (sides + 1, 1))] * 2 + N + [np.tile(direction[-1], (sides + 1, 1))] * 2
            discard = [(1, None), (len(P) - 3, None)]
        P = np.array(P)
        travelled = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(travelled[:, None], (a * r)[None]), -1)
        self.add(P, N, material, uv, (math.tau * r, float(travelled[-1]) + 1e-6), discard=discard)

    def rod(self, a, b, r, material):
        self._pipe([a, b], r, material, 8 if r < 0.02 else 12)

    def arc(self, a, b, height, r, material):
        a, b = np.array(a, float), np.array(b, float)
        self._pipe([a + (b - a) * t + np.array([0, math.sin(t * math.pi) * height, 0]) for t in np.linspace(0, 1, 13)], r, material, 8)

    def ring(self, R, r, x, y, z, material):
        t = np.linspace(0, math.tau, 33)
        a = np.linspace(0, math.tau, 9)
        n = np.stack([np.cos(t)[:, None] * np.cos(a), np.sin(t)[:, None] * np.cos(a), np.repeat(np.sin(a)[None], 33, 0)], -1)
        P = np.stack([np.cos(t), np.sin(t), t * 0], -1)[:, None] * R + n * r + np.array([x, y, z])
        self.add(P[::-1], n[::-1], material, np.stack(np.broadcast_arrays((t * R)[:, None], (a * r)[None]), -1), (math.tau * r, math.tau * R))

    def leaf(self, base_point, direction, rise, length, width, material):
        s = np.linspace(0, 1, 7)
        w = width * np.sin(np.pi * np.clip(s * 0.93 + 0.05, 0, 1)) ** 0.75
        e = rise - s * 1.25  # curves down at the tip
        ds = length / 6
        m, t = np.concatenate([[0], np.cumsum(np.cos(e[:-1]) * ds)]), np.concatenate([[0], np.cumsum(np.sin(e[:-1]) * ds)])
        ux, uz = math.cos(direction), math.sin(direction)
        P, N = np.zeros((7, 3, 3)), np.zeros((7, 3, 3))
        for j, k in enumerate((1, 0, -1)):
            P[:, j] = np.stack([base_point[0] + m * ux - k * w * uz, base_point[1] + t + abs(k) * w * 0.35, base_point[2] + m * uz + k * w * ux], -1)
            N[:, j] = np.stack([-np.sin(e) * ux + k * 0.35 * uz, np.cos(e), -np.sin(e) * uz - k * 0.35 * ux], -1)
        self.add(P, N, material, np.stack(np.broadcast_arrays(s[:, None] * length, np.array([[0, width, 2 * width]])), -1), (2 * width, length), double_sided=True)

    def roof(self, w, h, d, x, y, z, material):
        tilt = math.hypot(d / 2, h)
        for s in (1, -1):
            P = np.array([[[-w / 2 * s, 0, s * d / 2], [w / 2 * s, 0, s * d / 2]], [[-w / 2 * s, h, 0], [w / 2 * s, h, 0]]]) + np.array([x, y, z])
            self.add(P, np.broadcast_to(np.array([0, d / 2, s * h]), P.shape), material, [[[0, 0], [w, 0]], [[0, -tilt], [w, -tilt]]], (w, tilt))
            Q = np.array([[[s * (w / 2 - 0.15), 0, s * d / 2], [s * (w / 2 - 0.15), 0, -s * d / 2]], [[s * (w / 2 - 0.15), h, 0], [s * (w / 2 - 0.15), h, 0]]]) + np.array([x, y, z])
            self.add(Q, np.broadcast_to(np.array([s, 0, 0]), Q.shape), "plester:#e8b27a", [[[0, 0], [d, 0]], [[d / 2, -h], [d / 2, -h]]], (d, h))

    def plane(self, origin, u, v, width, height, material, holes=(), density=1.0, shift=(0, 0)):
        """Flat plane with holes [(u0, v0, u1, v1)]; normal = u x v."""
        origin, u, v = (np.array(q, float) for q in (origin, u, v))
        def edges(i, limit):
            k = {0.0, limit, *(min(max(q[j], 0), limit) for q in holes for j in (i, i + 2))}
            return np.array(sorted(k))
        gu, gv = edges(0, width), edges(1, height)
        U, V = np.meshgrid(gu, gv)
        P = origin + U[..., None] * u + V[..., None] * v
        discard = [(j, i) for j in range(len(gv) - 1) for i in range(len(gu) - 1) if any(q[0] - 1e-6 <= (gu[i] + gu[i + 1]) / 2 <= q[2] and q[1] <= (gv[j] + gv[j + 1]) / 2 <= q[3] for q in holes)]
        self.add(P, np.broadcast_to(np.cross(u, v), P.shape), material, np.stack([U + shift[0], -V + shift[1]], -1), (width, height), density=density, discard=discard)

    def board(self, w, h, x, y, z, text, color, ink, decoration="", emissive=False):
        content = {"w": round(w, 3), "h": round(h, 3), "text": list(text), "color": color, "ink": ink, "decor": decoration}
        name = board_name(content)
        self.boards[name] = content
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.add(P, np.broadcast_to([0, 0, 1], P.shape), ("!pancar:" if emissive else "!") + name, [[[0, 1], [1, 1]], [[0, 0], [1, 0]]], (w, h))

    def screen(self, w, h, x, y, z):
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.add(P, np.broadcast_to([0, 0, 1], P.shape), "pancar:#22343c", P[..., :2], (w, h))
        c = (np.array([x, y, z + 0.004]) * self.scale) @ self.M.T + self.T
        self.screens.append({"name": self.name, "pos": [round(float(v), 4) for v in c], "size": [round(w * self.scale, 4), round(h * self.scale, 4)]})

    def glass_pane(self, w, h, d, x, y, z):
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.add(P, np.broadcast_to([0, 0, 1], P.shape), "!kaca", P[..., :2], (w, h))

    # --- result
    def mesh(self, atlas=2048, gap=2):
        """Merge all patches; pack their places in the light map with height-sorted shelves."""
        lit = [p for p in self.patches if p["material"] != "!kaca"]
        low, high = 8.0, 2000.0

        def pack(k):
            x = y = height = 0
            result = {}
            items = []
            for p in lit:
                w, h = (max(2, math.ceil(v * k * p["density"])) for v in p["size"])
                items.append((min(h, w), max(h, w), h > w, id(p)))
            for h, w, upright, i in sorted(items, key=lambda q: (-q[0], -q[1])):
                w = min(w, atlas - 2 * gap)
                if x + w + 2 * gap > atlas:
                    x, y, height = 0, y + height, 0
                height = max(height, h + 2 * gap)
                if y + height > atlas:
                    return None
                result[i] = (x + gap, y + gap, w, h, upright)
                x += w + 2 * gap
            return result

        for _ in range(24):
            k = math.sqrt(low * high)
            low, high = (k, high) if pack(k) else (low, k)
        slots = pack(low)
        if slots is None:
            raise ValueError("benda set terlalu banyak untuk peta cahaya; kurangi benda")
        P, N, UV, UC, F, B, Dp, floor = [], [], [], [], [], [], [], None
        numbers: dict[str, int] = {}
        start = 0
        for p in self.patches:
            nv, nu = p["P"].shape[:2]
            gu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p["P"], axis=1), axis=-1).max(0))])
            gv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p["P"], axis=0), axis=-1).max(1))])
            gu, gv = gu / max(gu[-1], 1e-9), gv / max(gv[-1], 1e-9)
            A, Bb = np.meshgrid(gu, gv)
            if id(p) in slots:
                x, y, w, h, upright = slots[id(p)]
                if upright:
                    A, Bb = Bb, A
                uc = np.stack([(x + 0.5 + A * (w - 1)) / atlas, (y + 0.5 + Bb * (h - 1)) / atlas], -1)
            else:
                uc = np.zeros((nv, nu, 2))
            if p["name"] == "_lantai":
                floor = uc.reshape(-1, 2), p["P"].reshape(-1, 3)
            discard = p["discard"] or []
            for j in range(nv - 1):
                if (j, None) in discard:
                    continue
                for i in range(nu - 1):
                    if (j, i) in discard:
                        continue
                    a, b, c, d = (start + j * nu + i, start + j * nu + i + 1, start + (j + 1) * nu + i + 1, start + (j + 1) * nu + i)
                    F += [(a, b, c), (a, c, d)]
                    B += [numbers.setdefault(p["material"], len(numbers))] * 2
                    Dp += [p.get("front", False)] * 2
            P.append(p["P"].reshape(-1, 3)); N.append(p["N"].reshape(-1, 3)); UV.append(p["uv"].reshape(-1, 2)); UC.append(uc.reshape(-1, 2))
            start += nv * nu
        P, N, F, B = np.concatenate(P), np.concatenate(N), np.array(F), np.array(B)
        # the winding of a triangle must agree with the normal; drop degenerate triangles
        g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        areas = np.linalg.norm(g, axis=1)
        flipped = (g * N[F].mean(1)).sum(1) < 0
        F[flipped] = F[flipped][:, ::-1]
        valid = areas > 1e-10
        return {"P": P, "N": N, "uv": np.concatenate(UV), "uc": np.concatenate(UC), "F": F[valid], "B": B[valid], "front": np.array(Dp)[valid], "material": list(numbers), "atlas": atlas, "density": low, "floor": floor}
