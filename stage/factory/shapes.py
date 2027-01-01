"""Perakit geometri: setiap bentuk tersusun dari petak (kisi titik) yang langsung punya tempat di peta cahaya."""
import math

import numpy as np

from .textures import SKALA, nama_papan, urai


def putaran(rx=0.0, ry=0.0, rz=0.0):
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    X = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    Y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    Z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return Z @ Y @ X


class Perakit:
    def __init__(self):
        self.petak: list[dict] = []
        self.papan_: dict[str, dict] = {}
        self.layar_: list[dict] = []
        self.M, self.T, self.besar = np.eye(3), np.zeros(3), 1.0
        self.r = None
        self.nama = ""

    def pindah(self, x, y, z, hadap, besar, nama, r):
        self.M, self.T, self.besar, self.nama, self.r = putaran(0, math.radians(hadap), 0), np.array([x, y, z], float), besar, nama, r

    def tambah(self, P, N, bahan, uv, ukuran, rapat=1.0, buang=None, dua_sisi=False, R=None, pusat=None):
        """P, N: (baris, kolom, 3). uv dalam meter; ukuran = (lebar, tinggi) chart dalam meter."""
        P, N = np.asarray(P, float), np.asarray(N, float)
        if R is not None:
            P, N = (P - pusat) @ R.T + pusat, N @ R.T
        P = (P * self.besar) @ self.M.T + self.T
        N = N @ self.M.T
        N /= np.maximum(np.linalg.norm(N, axis=-1, keepdims=True), 1e-9)
        uv = np.asarray(uv, float) * (self.besar if bahan[0] != "!" else 1)
        if bahan[0] != "!":
            jenis, _ = urai(bahan)
            uv = uv / SKALA.get(jenis, 1.0)
        self.petak.append({"P": P, "N": N, "uv": uv, "bahan": bahan, "ukuran": (max(ukuran[0] * self.besar, 1e-3), max(ukuran[1] * self.besar, 1e-3)), "rapat": rapat, "buang": buang, "dua": dua_sisi, "nama": self.nama})

    def _geser(self):
        return (self.r.random() * 3, self.r.random() * 3) if self.r else (0, 0)

    # --- bentuk dasar
    def kotak(self, w, h, d, x, y, z, bahan, bulat=0.0, putar=None):
        H = np.array([w, h, d]) / 2
        r = min(bulat, *(H * 0.98))
        s = 0 if r <= 0.0015 else 1 if r < 0.028 else 3
        c, R = np.array([x, y, z], float), putaran(*putar) if putar else None
        gu, gv = self._geser()
        serat = urai(bahan)[0] == "kayu"
        for a, b, n, tanda in ((0, 1, 2, 1), (0, 1, 2, -1), (2, 1, 0, -1), (2, 1, 0, 1), (0, 2, 1, 1), (0, 2, 1, -1)):
            def garis(i):
                if not s:
                    return np.array([-H[i], H[i]])
                k = H[i] - r + r * np.arange(s + 1) / s
                return np.concatenate([-k[::-1], k])
            U, V = np.meshgrid(garis(a), garis(b))
            P = np.zeros((*U.shape, 3))
            P[..., a], P[..., b], P[..., n] = U, V, tanda * H[n]
            if s:
                dalam = np.clip(P, -(H - r), H - r)
                N = P - dalam
                N /= np.linalg.norm(N, axis=-1, keepdims=True)
                P = dalam + N * r
            else:
                N = np.zeros_like(P)
                N[..., n] = tanda
            u, v = U, -V if b == 1 else V
            if serat and H[b] > H[a]:
                u, v = v, u
            self.tambah(P + c, N, bahan, np.stack([u + gu, v + gv], -1), (2 * H[a], 2 * H[b]), R=R, pusat=c)

    def putar(self, profil, x, y, z, bahan, sisi=24, R=None):
        """Benda putar dari profil [(jari, tinggi)] dari bawah luar ke atas."""
        p = np.array(profil, float)
        d = np.diff(p, axis=0)
        L = np.maximum(np.hypot(*d.T), 1e-9)
        n = np.stack([d[:, 1], -d[:, 0]], -1) / L[:, None]
        baris, normal, pecah = [p[0]], [n[0]], []
        for i in range(1, len(p) - 1):
            if n[i - 1] @ n[i] > 0.72:
                baris.append(p[i])
                normal.append(n[i - 1] + n[i])
            else:
                baris += [p[i], p[i]]
                normal += [n[i - 1], n[i]]
                pecah.append(len(baris) - 2)
        baris.append(p[-1])
        normal.append(n[-1])
        B, Nn = np.array(baris), np.array(normal)
        a = np.linspace(0, math.tau, sisi + 1)
        sn, cs = np.sin(a), np.cos(a)
        P = np.stack([B[:, :1] * sn, np.repeat(B[:, 1:], sisi + 1, 1), B[:, :1] * cs], -1)
        N = np.stack([Nn[:, :1] * sn, np.repeat(Nn[:, 1:], sisi + 1, 1), Nn[:, :1] * cs], -1)
        jauh = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(B, axis=0).T))])
        rm = float(p[:, 0].max())
        keliling = math.tau * rm
        ulang = max(1, round(keliling / SKALA.get(urai(bahan)[0], 1.0))) * SKALA.get(urai(bahan)[0], 1.0)
        uv = np.stack(np.broadcast_arrays((a / math.tau * ulang)[None], -jauh[:, None]), -1)
        c = np.array([x, y, z], float)
        self.tambah(P + c, N, bahan, uv, (keliling, jauh[-1]), buang=[(i, None) for i in pecah], R=R, pusat=c)

    def tabung(self, r, h, x, y, z, bahan, putar=None, bulat=0.0, sisi=None):
        b = min(bulat, r * 0.9, h * 0.45)
        t = h / 2
        profil = [(0, -t), (r - b, -t), (r, -t + b), (r, t - b), (r - b, t), (0, t)] if b > 0 else [(0, -t), (r, -t), (r, t), (0, t)]
        self.putar(profil, x, y, z, bahan, sisi or (12 if r < 0.05 else 20 if r < 0.2 else 32), putaran(*putar) if putar else None)

    def bola(self, r, x, y, z, bahan, gepeng=1.0, kasar=0.0):
        n, m = (8, 12) if r < 0.06 else (14, 22)
        t, a = np.linspace(-math.pi / 2, math.pi / 2, n + 1), np.linspace(0, math.tau, m + 1)
        N = np.stack([np.cos(t)[:, None] * np.sin(a), np.repeat(np.sin(t)[:, None], m + 1, 1), np.cos(t)[:, None] * np.cos(a)], -1)
        jenis = urai(bahan)[0]
        kasar = kasar or (0.09 if jenis == "semak" else 0)
        k = 1.0
        if kasar and self.r:
            f = [self.r.uniform(0, 6) for _ in range(3)]
            k = 1 + kasar * (np.sin(N[..., 0] * 7 + f[0]) * np.sin(N[..., 1] * 6 + f[1]) + np.sin(N[..., 2] * 8 + f[2]))[..., None]
        P = N * r * k * np.array([1, gepeng, 1]) + np.array([x, y, z])
        gu, gv = self._geser()
        uv = np.stack(np.broadcast_arrays(a[None] * r + gu, -t[:, None] * r + gv), -1)
        self.tambah(P, N * np.array([1, 1 / gepeng, 1]), bahan, uv, (math.tau * r, math.pi * r))

    def _pipa(self, titik, r, bahan, sisi=10, tutup=True):
        q = np.array(titik, float)
        arah = np.gradient(q, axis=0)
        arah /= np.linalg.norm(arah, axis=1, keepdims=True)
        acu = np.array([0, 0, 1.0]) if abs(arah[0][2]) < 0.9 else np.array([1.0, 0, 0])
        a = np.linspace(0, math.tau, sisi + 1)
        P, N = [], []
        for c, t in zip(q, arah):
            u = np.cross(t, acu)
            u /= np.linalg.norm(u)
            w = np.cross(t, u)
            n = np.cos(-a)[:, None] * u + np.sin(-a)[:, None] * w
            P.append(c + n * r)
            N.append(n)
        buang = []
        if tutup:
            P = [np.repeat(q[:1], sisi + 1, 0), P[0], *P, P[-1], np.repeat(q[-1:], sisi + 1, 0)]
            N = [np.tile(-arah[0], (sisi + 1, 1))] * 2 + N + [np.tile(arah[-1], (sisi + 1, 1))] * 2
            buang = [(1, None), (len(P) - 3, None)]
        P = np.array(P)
        jauh = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P[:, 0], axis=0), axis=1))])
        uv = np.stack(np.broadcast_arrays(jauh[:, None], (a * r)[None]), -1)
        self.tambah(P, N, bahan, uv, (math.tau * r, float(jauh[-1]) + 1e-6), buang=buang)

    def batang(self, a, b, r, bahan):
        self._pipa([a, b], r, bahan, 8 if r < 0.02 else 12)

    def busur(self, a, b, tinggi, r, bahan):
        a, b = np.array(a, float), np.array(b, float)
        self._pipa([a + (b - a) * t + np.array([0, math.sin(t * math.pi) * tinggi, 0]) for t in np.linspace(0, 1, 13)], r, bahan, 8)

    def cincin(self, R, r, x, y, z, bahan):
        t = np.linspace(0, math.tau, 33)
        a = np.linspace(0, math.tau, 9)
        n = np.stack([np.cos(t)[:, None] * np.cos(a), np.sin(t)[:, None] * np.cos(a), np.repeat(np.sin(a)[None], 33, 0)], -1)
        P = np.stack([np.cos(t), np.sin(t), t * 0], -1)[:, None] * R + n * r + np.array([x, y, z])
        self.tambah(P[::-1], n[::-1], bahan, np.stack(np.broadcast_arrays((t * R)[:, None], (a * r)[None]), -1), (math.tau * r, math.tau * R))

    def daun(self, pangkal, arah, naik, panjang, lebar, bahan):
        s = np.linspace(0, 1, 7)
        w = lebar * np.sin(np.pi * np.clip(s * 0.93 + 0.05, 0, 1)) ** 0.75
        e = naik - s * 1.25  # melengkung turun di ujung
        ds = panjang / 6
        m, t = np.concatenate([[0], np.cumsum(np.cos(e[:-1]) * ds)]), np.concatenate([[0], np.cumsum(np.sin(e[:-1]) * ds)])
        ux, uz = math.cos(arah), math.sin(arah)
        P, N = np.zeros((7, 3, 3)), np.zeros((7, 3, 3))
        for j, k in enumerate((1, 0, -1)):
            P[:, j] = np.stack([pangkal[0] + m * ux - k * w * uz, pangkal[1] + t + abs(k) * w * 0.35, pangkal[2] + m * uz + k * w * ux], -1)
            N[:, j] = np.stack([-np.sin(e) * ux + k * 0.35 * uz, np.cos(e), -np.sin(e) * uz - k * 0.35 * ux], -1)
        self.tambah(P, N, bahan, np.stack(np.broadcast_arrays(s[:, None] * panjang, np.array([[0, lebar, 2 * lebar]])), -1), (2 * lebar, panjang), dua_sisi=True)

    def atap(self, w, h, d, x, y, z, bahan):
        miring = math.hypot(d / 2, h)
        for s in (1, -1):
            P = np.array([[[-w / 2 * s, 0, s * d / 2], [w / 2 * s, 0, s * d / 2]], [[-w / 2 * s, h, 0], [w / 2 * s, h, 0]]]) + np.array([x, y, z])
            self.tambah(P, np.broadcast_to(np.array([0, d / 2, s * h]), P.shape), bahan, [[[0, 0], [w, 0]], [[0, -miring], [w, -miring]]], (w, miring))
            Q = np.array([[[s * (w / 2 - 0.15), 0, s * d / 2], [s * (w / 2 - 0.15), 0, -s * d / 2]], [[s * (w / 2 - 0.15), h, 0], [s * (w / 2 - 0.15), h, 0]]]) + np.array([x, y, z])
            self.tambah(Q, np.broadcast_to(np.array([s, 0, 0]), Q.shape), "plester:#e8b27a", [[[0, 0], [d, 0]], [[d / 2, -h], [d / 2, -h]]], (d, h))

    def bidang(self, asal, u, v, lebar, tinggi, bahan, lubang=(), rapat=1.0, geser=(0, 0)):
        """Bidang datar dengan lubang [(u0, v0, u1, v1)]; normal = u x v."""
        asal, u, v = (np.array(q, float) for q in (asal, u, v))
        def tepi(i, maks):
            k = {0.0, maks, *(min(max(q[j], 0), maks) for q in lubang for j in (i, i + 2))}
            return np.array(sorted(k))
        gu, gv = tepi(0, lebar), tepi(1, tinggi)
        U, V = np.meshgrid(gu, gv)
        P = asal + U[..., None] * u + V[..., None] * v
        buang = [(j, i) for j in range(len(gv) - 1) for i in range(len(gu) - 1) if any(q[0] - 1e-6 <= (gu[i] + gu[i + 1]) / 2 <= q[2] and q[1] <= (gv[j] + gv[j + 1]) / 2 <= q[3] for q in lubang)]
        self.tambah(P, np.broadcast_to(np.cross(u, v), P.shape), bahan, np.stack([U + geser[0], -V + geser[1]], -1), (lebar, tinggi), rapat=rapat, buang=buang)

    def papan(self, w, h, x, y, z, teks, warna, tinta, hias="", pancar=False):
        isi = {"w": round(w, 3), "h": round(h, 3), "teks": list(teks), "warna": warna, "tinta": tinta, "hias": hias}
        nama = nama_papan(isi)
        self.papan_[nama] = isi
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.tambah(P, np.broadcast_to([0, 0, 1], P.shape), ("!pancar:" if pancar else "!") + nama, [[[0, 1], [1, 1]], [[0, 0], [1, 0]]], (w, h))

    def layar(self, w, h, x, y, z):
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.tambah(P, np.broadcast_to([0, 0, 1], P.shape), "pancar:#22343c", P[..., :2], (w, h))
        c = (np.array([x, y, z + 0.004]) * self.besar) @ self.M.T + self.T
        self.layar_.append({"nama": self.nama, "pos": [round(float(v), 4) for v in c], "ukuran": [round(w * self.besar, 4), round(h * self.besar, 4)]})

    def kaca(self, w, h, d, x, y, z):
        P = np.array([[[x - w / 2, y - h / 2, z], [x + w / 2, y - h / 2, z]], [[x - w / 2, y + h / 2, z], [x + w / 2, y + h / 2, z]]])
        self.tambah(P, np.broadcast_to([0, 0, 1], P.shape), "!kaca", P[..., :2], (w, h))

    # --- hasil
    def jala(self, atlas=2048, sela=2):
        """Gabungkan semua petak; susun tempatnya di peta cahaya dengan rak berurut tinggi."""
        kena = [p for p in self.petak if p["bahan"] != "!kaca"]
        kecil, besar = 8.0, 2000.0

        def rak(k):
            x = y = tinggi = 0
            hasil = {}
            daftar = []
            for p in kena:
                w, h = (max(2, math.ceil(v * k * p["rapat"])) for v in p["ukuran"])
                daftar.append((min(h, w), max(h, w), h > w, id(p)))
            for h, w, tegak, i in sorted(daftar, key=lambda q: (-q[0], -q[1])):
                w = min(w, atlas - 2 * sela)
                if x + w + 2 * sela > atlas:
                    x, y, tinggi = 0, y + tinggi, 0
                tinggi = max(tinggi, h + 2 * sela)
                if y + tinggi > atlas:
                    return None
                hasil[i] = (x + sela, y + sela, w, h, tegak)
                x += w + 2 * sela
            return hasil

        for _ in range(24):
            k = math.sqrt(kecil * besar)
            kecil, besar = (k, besar) if rak(k) else (kecil, k)
        tempat = rak(kecil)
        if tempat is None:
            raise ValueError("benda set terlalu banyak untuk peta cahaya; kurangi benda")
        P, N, UV, UC, F, B, Dp, lantai = [], [], [], [], [], [], [], None
        nomor: dict[str, int] = {}
        mulai = 0
        for p in self.petak:
            nv, nu = p["P"].shape[:2]
            gu = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p["P"], axis=1), axis=-1).max(0))])
            gv = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(p["P"], axis=0), axis=-1).max(1))])
            gu, gv = gu / max(gu[-1], 1e-9), gv / max(gv[-1], 1e-9)
            A, Bb = np.meshgrid(gu, gv)
            if id(p) in tempat:
                x, y, w, h, tegak = tempat[id(p)]
                if tegak:
                    A, Bb = Bb, A
                uc = np.stack([(x + 0.5 + A * (w - 1)) / atlas, (y + 0.5 + Bb * (h - 1)) / atlas], -1)
            else:
                uc = np.zeros((nv, nu, 2))
            if p["nama"] == "_lantai":
                lantai = uc.reshape(-1, 2), p["P"].reshape(-1, 3)
            buang = p["buang"] or []
            for j in range(nv - 1):
                if (j, None) in buang:
                    continue
                for i in range(nu - 1):
                    if (j, i) in buang:
                        continue
                    a, b, c, d = (mulai + j * nu + i, mulai + j * nu + i + 1, mulai + (j + 1) * nu + i + 1, mulai + (j + 1) * nu + i)
                    F += [(a, b, c), (a, c, d)]
                    B += [nomor.setdefault(p["bahan"], len(nomor))] * 2
                    Dp += [p.get("depan", False)] * 2
            P.append(p["P"].reshape(-1, 3)); N.append(p["N"].reshape(-1, 3)); UV.append(p["uv"].reshape(-1, 2)); UC.append(uc.reshape(-1, 2))
            mulai += nv * nu
        P, N, F, B = np.concatenate(P), np.concatenate(N), np.array(F), np.array(B)
        # putaran sudut segitiga harus searah normal; buang segitiga gepeng
        g = np.cross(P[F[:, 1]] - P[F[:, 0]], P[F[:, 2]] - P[F[:, 0]])
        luas = np.linalg.norm(g, axis=1)
        balik = (g * N[F].mean(1)).sum(1) < 0
        F[balik] = F[balik][:, ::-1]
        ada = luas > 1e-10
        return {"P": P, "N": N, "uv": np.concatenate(UV), "uc": np.concatenate(UC), "F": F[ada], "B": B[ada], "depan": np.array(Dp)[ada], "bahan": list(nomor), "atlas": atlas, "rapat": kecil, "lantai": lantai}
