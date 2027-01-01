"""Menyusun set dari hubungan antar benda. Agen tidak pernah menulis koordinat.

Sumbu: x ke kanan, y ke atas, z ke arah kamera. Dinding belakang di z = -dalam/2, sisi depan terbuka.
Hadap 0 derajat = menghadap kamera; 90 = menghadap kanan layar.
"""
import math
import random
from dataclasses import dataclass, field

from ..suggest import pilihan
from .catalog import KATALOG

HUBUNGAN = {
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
DINDING = ("dinding_belakang", "dinding_kiri", "dinding_kanan", "dinding_depan")
ARAH = {"kamera": 0, "depan": 0, "kanan": 90, "belakang": 180, "kiri": -90}
JENIS_TITIK = ("berdiri", "duduk", "taruh", "pandang")


@dataclass
class Kotak:
    """Benda yang sudah ditempatkan. x, z titik tengah alas; y dasar; hadap derajat."""
    nama: str
    x: float
    y: float
    z: float
    hadap: float
    w: float
    h: float
    d: float
    isi: dict = field(default_factory=dict)

    def arah(self, samping: float, depan: float) -> tuple[float, float]:
        a = math.radians(self.hadap)
        return self.x + samping * math.cos(a) + depan * math.sin(a), self.z - samping * math.sin(a) + depan * math.cos(a)

    def sudut(self, longgar: float = 0.0) -> list[tuple[float, float]]:
        alas = KATALOG.get(self.isi.get("jenis"), {}).get("alas")  # pohon: yang menghalangi hanya batangnya
        w, d = (v * self.isi.get("besar", 1) / 2 + longgar for v in alas) if alas else (self.w / 2 + longgar, self.d / 2 + longgar)
        return [self.arah(s * w, t * d) for s, t in ((-1, -1), (1, -1), (1, 1), (-1, 1))]


def tindih(a: Kotak, b: Kotak, longgar: float = 0.0) -> float:
    """Kedalaman tindihan dua alas (0 = tidak bersentuhan), dengan uji sumbu pemisah."""
    if a.y >= b.y + b.h - 0.01 or b.y >= a.y + a.h - 0.01:
        return 0.0
    dalam = math.inf
    for k in (a, b):
        for off in (0, 90):
            r = math.radians(k.hadap + off)
            u = (math.cos(r), -math.sin(r))
            pa = [p[0] * u[0] + p[1] * u[1] for p in a.sudut(longgar)]
            pb = [p[0] * u[0] + p[1] * u[1] for p in b.sudut()]
            dalam = min(dalam, min(max(pa), max(pb)) - max(min(pa), min(pb)))
            if dalam <= 0.005:
                return 0.0
    return dalam


def periksa(denah: dict) -> list[str]:
    """Semua galat penulisan sekaligus, sebelum mencari posisi."""
    galat = []
    for k in ("id", "ukuran", "benda", "titik"):
        if k not in denah:
            galat.append(f'denah: bagian "{k}" belum ada')
    if galat:
        return galat
    u = denah["ukuran"]
    if not (isinstance(u, list) and len(u) == 3 and all(isinstance(v, (int, float)) and v > 0 for v in u)):
        galat.append("ukuran: tulis [lebar, dalam, tinggi] dalam meter, misalnya [6, 5, 3]")
    nama = [b.get("nama") for b in denah["benda"]]
    for i, b in enumerate(denah["benda"]):
        di = f"benda[{i}]" + (f' "{b.get("nama")}"' if b.get("nama") else "")
        if not b.get("nama"):
            galat.append(f"{di}: nama belum diisi")
        elif nama.count(b["nama"]) > 1:
            galat.append(f"{di}: nama dipakai dua kali")
        if b.get("jenis") not in KATALOG:
            galat.append(f'{di}.jenis: "{b.get("jenis")}" tidak ada. {pilihan(b.get("jenis"), KATALOG)}')
        galat += _periksa_letak(di, b.get("letak"), nama)
        if "menghadap" in b and b["menghadap"] not in ARAH and b["menghadap"] not in nama and not isinstance(b["menghadap"], (int, float)):
            galat.append(f'{di}.menghadap: "{b["menghadap"]}" tidak ada. {pilihan(b["menghadap"], [*ARAH, *nama])}')
    titik = [t.get("nama") for t in denah["titik"]]
    for i, t in enumerate(denah["titik"]):
        di = f"titik[{i}]" + (f' "{t.get("nama")}"' if t.get("nama") else "")
        if not t.get("nama") or titik.count(t["nama"]) > 1:
            galat.append(f"{di}: nama kosong atau dipakai dua kali")
        if t.get("jenis", "berdiri") not in JENIS_TITIK:
            galat.append(f'{di}.jenis: "{t["jenis"]}" tidak ada. {pilihan(t["jenis"], JENIS_TITIK)}')
        if t.get("jenis") in ("duduk", "taruh", "pandang"):
            if t.get("pada") not in nama:
                galat.append(f'{di}.pada: isi nama benda tempat titik ini berada. {pilihan(t.get("pada"), nama)}')
        else:
            galat += _periksa_letak(di, t.get("letak"), nama)
    if not any(t.get("jenis", "berdiri") == "berdiri" for t in denah["titik"]):
        galat.append("titik: perlu minimal satu titik berjenis berdiri untuk tokoh")
    return galat


def _periksa_letak(di: str, letak, nama: list) -> list[str]:
    if not isinstance(letak, dict) or "hub" not in letak:
        return [f'{di}.letak: tulis hubungan, misalnya {{"hub": "menempel", "ke": "dinding_belakang", "geser": 0}}']
    hub, ke = letak["hub"], letak.get("ke")
    if hub not in HUBUNGAN:
        return [f'{di}.letak.hub: "{hub}" tidak ada. {pilihan(hub, HUBUNGAN)}']
    if hub in ("menempel", "di_dinding") and ke not in DINDING:
        return [f'{di}.letak.ke: "{ke}" bukan dinding. {pilihan(ke, DINDING)}']
    if hub in ("di_atas", "di_depan", "di_belakang", "di_kiri", "di_kanan", "dekat") and ke not in nama:
        return [f'{di}.letak.ke: "{ke}" tidak ada di daftar benda. {pilihan(ke, nama)}']
    return []


def _g(v, i=0, bawaan=0.0):
    if isinstance(v, (list, tuple)):
        return float(v[i]) if i < len(v) else bawaan
    return float(v) if isinstance(v, (int, float)) and i == 0 else bawaan


class Penyusun:
    def __init__(self, denah: dict, seed: int = 0):
        self.denah, self.acak = denah, random.Random(f"{denah['id']}/{seed}")
        self.W, self.D, self.H = map(float, denah["ukuran"])
        self.letak: dict[str, Kotak] = {}
        self.galat: list[str] = []
        self.terbuka = denah.get("jenis") == "luar"

    def _hadap(self, b: dict, x: float, z: float, bawaan: float) -> float:
        m = b.get("menghadap")
        if isinstance(m, (int, float)):
            return float(m)
        if m in ARAH:
            return ARAH[m]
        if m in self.letak:
            q = self.letak[m]
            sudut = math.degrees(math.atan2(q.x - x, q.z - z))
            return round(sudut / 90) * 90 if q.w > 0.9 and abs(sudut - round(sudut / 90) * 90) < 35 else sudut
        return bawaan

    def calon(self, b: dict, w: float, h: float, d: float):
        """Posisi yang mungkin, dari yang paling sesuai permintaan. Hasil: (penalti, Kotak)."""
        L, hub = b["letak"], b["letak"]["hub"]
        nama, isi = b["nama"], b

        def buat(x, z, hadap, y=0.0):
            return Kotak(nama, x, y, z, hadap, w, h, d, isi)

        geseran = [0.0] + [s * i * 0.12 for i in range(1, 14) for s in (1, -1)]
        if hub in ("menempel", "di_dinding"):
            sisi = L["ke"]
            y = 0.0 if hub == "menempel" else float(L.get("tinggi", 1.5))
            rentang = (self.W if sisi in ("dinding_belakang", "dinding_depan") else self.D) / 2 - w / 2 - 0.05
            for g in geseran:
                u = max(-rentang, min(rentang, _g(L.get("geser", 0)) * rentang + g))
                rapat = d / 2 + (0.02 if hub == "menempel" else 0.0)
                if sisi == "dinding_belakang":
                    k = buat(u, -self.D / 2 + rapat, 0, y)
                elif sisi == "dinding_depan":
                    k = buat(u, self.D / 2 - rapat, 180, y)
                else:
                    s = -1 if sisi == "dinding_kiri" else 1
                    k = buat(s * (self.W / 2 - rapat), u, -s * 90, y)
                yield abs(g), k
        elif hub == "di_bawah_atap":
            for g in geseran:
                for g2 in (0, 0.3, -0.3):
                    yield abs(g) + abs(g2), buat(_g(L.get("geser", 0)) * (self.W / 2 - w) + g, _g(L.get("geser", 0), 1) * (self.D / 2 - d) + g2, self._hadap(b, 0, 0, 0), self.H - h)
        elif hub == "area":
            for g in geseran:
                for g2 in geseran[:13]:
                    x, z = _g(L.get("x", 0)) * (self.W / 2 - w / 2 - 0.1) + g, _g(L.get("z", 0)) * (self.D / 2 - d / 2 - 0.1) + g2
                    yield abs(g) + abs(g2), buat(x, z, self._hadap(b, x, z, 0))
        elif hub == "di_atas":
            q = self.letak[L["ke"]]
            atas = q.y + KATALOG[q.isi["jenis"]].get("permukaan", q.h / q.isi.get("besar", 1)) * q.isi.get("besar", 1)
            for g in geseran[:15]:
                for g2 in (0, 0.08, -0.08, 0.16, -0.16):
                    bw, bd = max(0, q.w / 2 - w / 2 - 0.03), max(0, q.d / 2 - d / 2 - 0.03)
                    s, t = max(-bw, min(bw, _g(L.get("geser", 0)) * bw + g)), max(-bd, min(bd, _g(L.get("geser", 0), 1) * bd + g2))
                    x, z = q.arah(s, t)
                    yield abs(g) + abs(g2), buat(x, z, self._hadap(b, x, z, q.hadap), atas)
        else:
            q = self.letak[L["ke"]]
            jarak = float(L.get("jarak", 0.08 if hub != "dekat" else 0.6))
            if hub == "dekat":
                mulai = self.acak.random() * 6.28
                for lebih in (0, 0.15, 0.3, 0.5, 0.8):
                    for i in range(16):
                        a, r = mulai + i * math.pi / 8, max(q.w, q.d) / 2 + max(w, d) / 2 + jarak + lebih
                        x, z = q.x + math.sin(a) * r, q.z + math.cos(a) * r
                        yield lebih + (0.25 if z < q.z else 0), buat(x, z, self._hadap(b, x, z, 0))
            elif hub in ("di_depan", "di_belakang"):
                s = 1 if hub == "di_depan" else -1
                for lebih in (0, 0.1, 0.2, 0.35):
                    for g in geseran[:17]:
                        x, z = q.arah(_g(L.get("geser", 0)) * max(0, q.w / 2 - w / 2) + g, s * (q.d / 2 + d / 2 + jarak + lebih))
                        yield abs(g) + lebih, buat(x, z, self._hadap(b, x, z, q.hadap + (180 if hub == "di_depan" and KATALOG[b["jenis"]].get("dudukan") else 0)))
            else:
                s = -1 if hub == "di_kiri" else 1
                lebar = max(abs(p[0] - q.x) for p in q.sudut())
                for lebih in (0, 0.1, 0.25, 0.45):
                    for g in geseran[:15]:
                        x, z = q.x + s * (lebar + w / 2 + jarak + lebih), q.z + g
                        yield abs(g) + lebih, buat(x, z, self._hadap(b, x, z, 0 if KATALOG[b["jenis"]].get("dudukan") else q.hadap))

    def _nilai(self, k: Kotak) -> tuple[float, str]:
        """Penalti dan penghalang utamanya."""
        tepi = max([abs(p[0]) - self.W / 2 for p in k.sudut()] + [abs(p[1]) - self.D / 2 for p in k.sudut()])
        if tepi > 0.03 and not self.terbuka:
            return 50 + tepi * 10, "dinding"
        alas = KATALOG[k.isi["jenis"]].get("tembus") if k.isi.get("jenis") in KATALOG else False
        buruk, siapa = 0.0, ""
        for q in self.letak.values():
            tumpuan = k.isi.get("letak", {}).get("hub") == "di_atas" and k.isi["letak"]["ke"] == q.nama
            if alas or tumpuan or KATALOG[q.isi["jenis"]].get("tembus"):
                continue
            t = tindih(k, q)
            if t > buruk:
                buruk, siapa = t, q.nama
        return buruk * 40, siapa

    def susun(self) -> dict[str, Kotak]:
        sisa = {b["nama"]: b for b in self.denah["benda"]}
        while sisa:
            siap = [b for b in sisa.values() if b["letak"].get("ke") not in sisa and b.get("menghadap") not in sisa]
            if not siap:
                siap = [b for b in sisa.values() if b["letak"].get("ke") not in sisa]
            if not siap:
                self.galat.append(f"benda {', '.join(sisa)}: saling menunggu. Salah satunya harus menempel dinding atau memakai area")
                break
            # yang besar dulu, supaya benda kecil menyesuaikan
            b = max(siap, key=lambda b: (b["letak"]["hub"] in ("menempel", "di_dinding"), _luas(b)))
            del sisa[b["nama"]]
            K = KATALOG[b["jenis"]]
            w, h, d = (v * b.get("besar", 1) for v in b.get("ukuran") or K["ukuran"])
            terbaik = None
            for penalti, k in self.calon(b, w, h, d):
                tabrak, siapa = self._nilai(k)
                if terbaik is None or penalti + tabrak < terbaik[0]:
                    terbaik = (penalti + tabrak, k, tabrak, siapa)
                if tabrak == 0 and penalti <= 0:
                    break
            if terbaik is None:
                continue
            _, k, tabrak, siapa = terbaik
            if tabrak > 0.4:
                self.galat.append(f'benda "{b["nama"]}": tidak muat {b["letak"]["hub"]} {b["letak"].get("ke", "")}'.rstrip() + f", terhalang {siapa} ({tabrak / 40 * 100:.0f} cm)" * (siapa != "dinding") + " karena keluar ruangan" * (siapa == "dinding") + ". Geser, kecilkan (besar: 0.8), pindahkan salah satunya, atau perbesar ruangan")
            self.letak[b["nama"]] = k
        return self.letak

    def titik(self) -> dict[str, dict]:
        hasil = {}
        for t in self.denah["titik"]:
            jenis, nama = t.get("jenis", "berdiri"), t["nama"]
            if jenis == "berdiri":
                b = {"nama": nama, "jenis": "_orang", "letak": t["letak"], "menghadap": t.get("menghadap", "kamera")}
                if t["letak"].get("ke") in DINDING or t["letak"].get("ke") in self.letak or "ke" not in t["letak"]:
                    terbaik = min(((p + self._nilai(k)[0], k, self._nilai(k)) for p, k in self.calon(b, 0.5, 1.7, 0.4)), key=lambda q: q[0], default=None)
                    if terbaik is None:
                        continue
                    _, k, (tabrak, siapa) = terbaik
                    if tabrak > 1.2:
                        self.galat.append(f'titik "{nama}": tokoh tidak muat berdiri di sana, terhalang {siapa}. Tambah jarak atau pindahkan')
                    hasil[nama] = {"pos": [round(k.x, 3), 0, round(k.z, 3)], "jenis": "berdiri", "hadap": round(k.hadap, 1)}
                continue
            q = self.letak.get(t["pada"])
            if not q:
                continue
            K = KATALOG[q.isi["jenis"]]
            besar = q.isi.get("besar", 1)
            if jenis == "duduk":
                if "dudukan" not in K:
                    self.galat.append(f'titik "{nama}": {q.isi["jenis"]} tidak bisa diduduki. {pilihan("", [k for k, v in KATALOG.items() if "dudukan" in v])}')
                    continue
                g = _g(t.get("geser", 0))
                mepet = min(0.43, q.w / 2 - 0.2)  # dua orang sebangku: kepala selebar 0,65 m tidak boleh bertabrakan
                x, z = q.arah((1 if g > 0 else -1) * max(abs(g) * (q.w / 2 - 0.25), mepet) if g and q.w > 0.7 else 0, 0.04)
                hasil[nama] = {"pos": [round(x, 3), 0, round(z, 3)], "jenis": "duduk", "hadap": round(q.hadap, 1), "tinggi": round(K["dudukan"] * besar, 3)}
            elif jenis == "taruh":
                x, z = q.arah(_g(t.get("geser", 0)) * max(0, q.w / 2 - 0.12), _g(t.get("geser", 0), 1, 0.4) * max(0, q.d / 2 - 0.1))
                hasil[nama] = {"pos": [round(x, 3), round(q.y + K.get("permukaan", q.h / besar) * besar, 3), round(z, 3)], "jenis": "taruh"}
            else:
                hasil[nama] = {"pos": [round(q.x, 3), round(q.y + q.h / 2, 3), round(q.z, 3)], "jenis": "pandang"}
        return hasil


def _luas(b: dict) -> float:
    w, _, d = b.get("ukuran") or KATALOG[b["jenis"]]["ukuran"]
    return w * d


def susun(denah: dict) -> tuple[dict[str, Kotak], dict[str, dict], list[str]]:
    """Coba beberapa urutan acak yang tetap; pakai yang galatnya paling sedikit."""
    galat = periksa(denah)
    if galat:
        return {}, {}, galat[:12]
    terbaik = None
    for seed in range(6):
        p = Penyusun(denah, seed)
        letak = p.susun()
        titik = p.titik()
        if terbaik is None or len(p.galat) < len(terbaik[2]):
            terbaik = (letak, titik, p.galat)
        if not p.galat:
            break
    return terbaik
