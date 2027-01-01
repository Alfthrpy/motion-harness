"""Dari denah menjadi set siap pakai: geometri, tekstur, cahaya panggang, dan set.json."""
import io
import json
import math
import os
import shutil
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
from PIL import Image

from ..environment import AKAR, kunci
from . import textures
from .shapes import Perakit
from .layout import susun
from .catalog import KATALOG, acak_untuk

LAMPU = {"pagi": 0.12, "sore": 0.3, "tegang": 0.3, "malam": 3.2}  # seberapa kuat lampu menyala per suasana
TERANG = {"pagi": 0.8, "sore": 0.72, "tegang": 0.56, "malam": 0.46}  # terang rata-rata yang dituju


class GalatSet(ValueError):
    def __init__(self, daftar):
        super().__init__("\n".join(daftar))
        self.daftar = daftar


def _ke_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _ke_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _heksa(h, netral=0.0):
    c = _ke_linear([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    c = c / c.max()
    return c + (1 - c) * netral


def rakit(denah: dict):
    letak, titik, galat = susun(denah)
    for di, v in (("lantai", denah.get("lantai", "ubin:#d9b48a")), *((f"dinding.{k}", v) for k, v in (denah.get("dinding") or {}).items() if k not in ("tinggi_bawah", "lis"))):
        try:
            textures.urai(v)
        except ValueError as e:
            galat.append(f"{di}: {e}")
    if galat:
        raise GalatSet(galat)
    b = Perakit()
    W, D, H = map(float, denah["ukuran"])
    luar = denah.get("jenis") == "luar"
    lubang = {"dinding_belakang": [], "dinding_kiri": [], "dinding_kanan": [], "dinding_depan": []}
    depan = _isi_depan(denah, letak) if not luar else set()
    lampu = []
    for nama, k in letak.items():
        K = KATALOG[k.isi["jenis"]]
        besar = k.isi.get("besar", 1)
        b.pindah(k.x, k.y, k.z, k.hadap, besar, nama, acak_untuk(denah["id"] + nama))
        try:
            K["gambar"](b, *(v / besar for v in (k.w, k.h, k.d)), k.isi, b.r)
        except ValueError as e:
            raise GalatSet([f'benda "{nama}": {e}']) from e
        if "lampu" in K:
            y, kuat = K["lampu"]
            lampu.append([k.x, k.y + y * besar, k.z + 0.02, kuat])
        if k.isi["jenis"] in ("jendela", "jendela_bulat") and k.isi["letak"]["hub"] == "di_dinding":
            s = k.isi["letak"]["ke"]
            tengah = {"dinding_belakang": k.x + W / 2, "dinding_kiri": D / 2 + 1.5 - k.z, "dinding_kanan": k.z + D / 2, "dinding_depan": W / 2 - k.x}[s]
            t = 0.03 if k.isi["jenis"] == "jendela" else k.w * 0.13
            lubang[s].append((tengah - k.w / 2 + t, k.y + t, tengah + k.w / 2 - t, k.y + k.h - t))
    b.pindah(0, 0, 0, 0, 1, "_lantai", None)
    lantai = denah.get("lantai", "ubin:#d9b48a")
    if luar:
        w, d = W + 1, D + 2
        b.bidang((-w / 2, 0, d / 2), (1, 0, 0), (0, 0, -1), w, d, lantai)
        b.nama = "_luar"
        for x, z, lw, ld in ((-w / 2 - 12, d / 2, 12, d), (w / 2, d / 2, 12, d), (-w / 2 - 12, -d / 2, w + 24, 14), (-w / 2 - 12, d / 2 + 4, w + 24, 4)):
            b.bidang((x, 0, z), (1, 0, 0), (0, 0, -1), lw, ld, lantai, rapat=0.2, geser=(x + w / 2, z - d / 2))
        for p in denah.get("petak", []):
            x0, z0, x1, z1 = p["x"][0] * w / 2, p["z"][0] * d / 2, p["x"][1] * w / 2, p["z"][1] * d / 2
            if abs(p["x"][0]) >= 1:
                x0 = -w / 2 - 12
            if abs(p["x"][1]) >= 1:
                x1 = w / 2 + 12
            b.bidang((x0, 0.012, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, p["bahan"], rapat=0.6)
    else:
        # lantai memanjang ke depan supaya tidak habis di bidikan lebar
        b.bidang((-W / 2, 0, D / 2 + 4.2), (1, 0, 0), (0, 0, -1), W, D + 4.2, lantai)
        dn = denah.get("dinding") or {}
        atas, bawah, tb = dn.get("atas", "cat:#e9c79a"), dn.get("bawah"), float(dn.get("tinggi_bawah", 0.95)) if dn.get("bawah") else 0.0
        b.nama = "_dinding"
        for nama, asal, u, lebar in (("dinding_depan", (W / 2, 0, D / 2), (-1, 0, 0), W), ("dinding_belakang", (-W / 2, 0, -D / 2), (1, 0, 0), W), ("dinding_kiri", (-W / 2, 0, D / 2 + 1.5), (0, 0, -1), D + 1.5), ("dinding_kanan", (W / 2, 0, -D / 2), (0, 0, 1), D + 1.5)):
            L = lubang[nama]
            b.nama = "_depan" if nama == "dinding_depan" else "_dinding"
            b.bidang((asal[0], tb, asal[2]), u, (0, 1, 0), lebar, H - tb, atas, [(q[0], q[1] - tb, q[2], q[3] - tb) for q in L])
            if bawah:
                b.bidang(asal, u, (0, 1, 0), lebar, tb, bawah, [q for q in L if q[1] < tb])
            n = np.cross(u, (0, 1, 0))
            c = np.array(asal, float) + np.array(u, float) * lebar / 2
            for y, t, tebal, bahan in ((0.05, 0.1, 0.022, "kayu:" + dn.get("lis", "#7a4630")), *(((tb, 0.05, 0.035, "kayu:" + dn.get("lis", "#7a4630")),) if bawah else ()), (H - 0.03, 0.06, 0.04, "kayu:" + dn.get("lis", "#7a4630"))):
                q = c + n * tebal / 2
                ukuran = (lebar, t, tebal) if abs(u[0]) else (tebal, t, lebar)
                b.kotak(*ukuran, q[0], y, q[2], bahan, 0.006)
        b.nama = "_atap"
        b.bidang((-W / 2, H, -D / 2), (1, 0, 0), (0, 0, 1), W, D + 1.5, denah.get("langit_langit", "cat:#f4ead6"), rapat=0.5)
    if not lampu:
        lampu = [[0, H - 0.25 if not luar else 3.2, 0, 1.0]]
    for p in b.petak:
        p["depan"] = p["nama"] in depan or p["nama"] == "_depan"
    return b, letak, titik, lampu, lubang


def _isi_depan(denah: dict, letak: dict) -> set[str]:
    """Benda yang menempel di dinding depan, beserta yang berada di atasnya; disembunyikan saat kamera di luar."""
    hasil = {b["nama"] for b in denah["benda"] if b["letak"].get("ke") == "dinding_depan"}
    for _ in letak:
        hasil |= {b["nama"] for b in denah["benda"] if b["letak"]["hub"] == "di_atas" and b["letak"]["ke"] in hasil}
    return hasil


def _arah_matahari(denah, lubang):
    """Matahari masuk lewat jendela bila ada; kalau tidak, dari kiri depan."""
    m = denah.get("matahari")
    if isinstance(m, list) and len(m) == 3:
        return [float(v) for v in m]
    if denah.get("jenis") == "luar":
        return [-4.0, 6.0, 3.5]
    if lubang["dinding_kiri"]:
        return [-6.0, 4.6, 0.8]
    if lubang["dinding_kanan"]:
        return [6.0, 4.6, 0.8]
    return [-2.6, 5.0, -5.2]


def halangan(letak: dict) -> list[list[float]]:
    """Alas benda yang berdiri di lantai, untuk jalan kaki dan kamera."""
    hasil = []
    for k in letak.values():
        K = KATALOG[k.isi["jenis"]]
        if K.get("tembus") or k.h < 0.05:
            continue
        w, d = (v * k.isi.get("besar", 1) for v in K["alas"]) if "alas" in K else (k.w, k.d)
        hasil.append([round(v, 3) for v in (k.x, k.z, k.hadap, w, d, k.y, k.y + k.h)])
    return hasil


def perintah_blender() -> list[str]:
    """Blender milik pengguna bila ada, kalau tidak paket bpy."""
    for c in (kunci("BLENDER"), shutil.which("blender"), *sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True), "/Applications/Blender.app/Contents/MacOS/Blender"):
        if c and Path(c).exists():
            return [str(c), "-b", "--factory-startup", "-P"]
    try:
        import importlib.util
        if importlib.util.find_spec("bpy"):
            return [sys.executable]
    except ImportError:
        pass
    raise GalatSet(["Blender tidak ditemukan. Pasang Blender, isi BLENDER di .env dengan jalurnya, atau jalankan: uv sync --extra blender"])


def panggang(J, warna, lampu, matahari, isi, sampel, kerja: Path) -> dict:
    np.savez(kerja / "jala.npz", P=J["P"], N=J["N"], uc=J["uc"], F=J["F"][J["kena"]], B=J["B"][J["kena"]], depan=J["depan"][J["kena"]], warna=warna, tembus=np.array([n.startswith("pancar") for n in J["bahan"]]), lampu=np.array(lampu, float).reshape(-1, 4), matahari=np.array(matahari, float), isi=np.array(isi, float))
    cmd = perintah_blender()
    gpu = os.environ.get("PANGGUNG_GPU", "1")
    p = subprocess.run([*cmd, str(Path(__file__).with_name("bake.py")), *(["--"] if len(cmd) > 1 else []), str(kerja / "jala.npz"), str(kerja), str(J["atlas"]), str(sampel), gpu], capture_output=True, text=True)
    baris = [q for q in p.stdout.splitlines() if q.startswith("HASIL ")]
    if p.returncode or not baris:
        raise GalatSet(["Blender gagal memanggang: " + (p.stderr or p.stdout)[-800:]])
    hasil = json.loads(baris[-1][6:])
    q = subprocess.run([*cmd, str(Path(__file__).with_name("bake.py")), *(["--"] if len(cmd) > 1 else []), "redam", str(kerja), ",".join(hasil["waktu"]), str(J["atlas"])], capture_output=True, text=True)
    hasil["redam"] = "OIDN" if "HASIL" in q.stdout and q.returncode == 0 else "cadangan: " + " ".join((q.stderr or q.stdout).split())[-200:]
    return hasil


def _haluskan(a, J, ulang=2):
    """Kurangi bintik dalam tiap tempat di peta, tanpa membocorkan warna ke tetangganya: penghalusan peka tepi 3x3."""
    a = np.maximum(a, 0)
    for _ in range(ulang):
        L = np.log(a.mean(-1) + 0.02)
        jml, bobot = a.copy(), np.ones(a.shape[:2])
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            g, l = np.roll(a, (dy, dx), (0, 1)), np.roll(L, (dy, dx), (0, 1))
            w = np.exp(-((l - L) / 0.16) ** 2) * (1 if dx * dy == 0 else 0.7)
            jml += g * w[..., None]
            bobot += w
        a = jml / bobot[..., None]
    return a


def campur(peta: dict[str, np.ndarray], suasana: str, S: dict, pakai) -> tuple[np.ndarray, float]:
    """Peta cahaya satu suasana. Mengembalikan gambar 0..1 dan skala pengalinya."""
    def rata(a):
        return max(float(a[pakai].mean()), 1e-5)
    gelap = suasana == "malam"
    q = 0.15 if gelap else 0.45  # bahan sudah berwarna hangat; cahaya berwarna penuh membuat semuanya oranye
    bobot = {"langit": _heksa(S["langit"], q) * S["isi"] * (0.3 if gelap else 0.5), "isi": (_heksa(S["langit"], q) * 0.6 + _heksa(S["matahari"], q) * 0.4) * S["isi"] * (0.12 if gelap else 0.42),
             "matahari": _heksa(S["matahari"], 0.25) * S["kuat"] * (0.1 if gelap else 0.24), "lampu": _heksa("#ffca85", 0.1) * LAMPU.get(suasana, 0.3) * 0.5}
    total = sum(a / rata(a) * bobot[n] for n, a in peta.items())
    total *= TERANG.get(suasana, 0.75) / rata(total)
    # bahu lembut supaya bercak matahari tidak putih rata
    total = np.where(total > 0.9, 0.9 + (1 - np.exp(-(total - 0.9) / 0.9)) * 0.9, total)
    skala = float(np.percentile(total[pakai], 99.8))
    return np.clip(total / skala, 0, 1), skala


def _glb(J, folder_tekstur: Path) -> bytes:
    isi, pandangan, akses, material, gambar, tek = bytearray(), [], [], [], [], []

    def simpan(a, sasaran=None):
        while len(isi) % 4:
            isi.append(0)
        pandangan.append({"buffer": 0, "byteOffset": len(isi), "byteLength": len(a), **({"target": sasaran} if sasaran else {})})
        isi.extend(a)
        return len(pandangan) - 1

    def aksesor(a, jenis, tipe, **lain):
        akses.append({"bufferView": simpan(a.tobytes(), 34963 if jenis == 5125 else 34962), "componentType": jenis, "count": len(a), "type": tipe, **lain})
        return len(akses) - 1

    pisah, tek_lalu = {0: [], 1: []}, {}
    for i, nama, sisi in [(i, n, s) for s in (0, 1) for i, n in enumerate(J["bahan"])]:
        m = (J["B"] == i) & (J["depan"] == bool(sisi))
        if not m.any():
            continue
        F = J["F"][m]
        pakai, balik = np.unique(F, return_inverse=True)
        P = J["P"][pakai].astype(np.float32)
        prim = {"attributes": {"POSITION": aksesor(P, 5126, "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), "NORMAL": aksesor(J["N"][pakai].astype(np.float32), 5126, "VEC3"), "TEXCOORD_0": aksesor(J["uv"][pakai].astype(np.float32), 5126, "VEC2"), "TEXCOORD_1": aksesor(J["uc"][pakai].astype(np.float32), 5126, "VEC2")},
                "indices": aksesor(balik.reshape(-1).astype(np.uint32), 5125, "SCALAR"), "material": len(material)}
        pisah[sisi].append(prim)
        if nama in tek_lalu:
            prim["material"] = tek_lalu[nama]
            continue
        tek_lalu[nama] = len(material)
        if nama == "!kaca":
            material.append({"name": "kaca", "alphaMode": "BLEND", "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [0.85, 0.95, 0.95, 0.14]}})
            continue
        f = folder_tekstur / (nama.split(":")[-1].lstrip("!") if nama[0] == "!" else textures.nama_file(nama))
        k = io.BytesIO()
        Image.open(f).convert("RGB").save(k, "JPEG", quality=90)
        gambar.append({"bufferView": simpan(k.getvalue()), "mimeType": "image/jpeg"})
        tek.append({"source": len(gambar) - 1, "sampler": 0})
        material.append({"name": nama, "doubleSided": nama.startswith("daun"), "pbrMetallicRoughness": {"baseColorTexture": {"index": len(tek) - 1}, "metallicFactor": 0}})
    while len(isi) % 4:
        isi.append(0)
    ada = [s for s in (0, 1) if pisah[s]]
    G = {"asset": {"version": "2.0", "generator": "panggung"}, "scene": 0, "scenes": [{"nodes": list(range(len(ada)))}], "nodes": [{"mesh": n, "name": "depan" if s else "set"} for n, s in enumerate(ada)], "meshes": [{"primitives": pisah[s]} for s in ada], "materials": material, "textures": tek, "images": gambar, "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}], "accessors": akses, "bufferViews": pandangan, "buffers": [{"byteLength": len(isi)}]}
    j = json.dumps(G, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(isi)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(isi), b"BIN\0") + bytes(isi)


def _kisi(a, skala, J, n=12):
    """Warna cahaya di atas lantai untuk mewarnai tokoh sesuai tempat berdirinya."""
    uc, P = J["lantai"]
    x0, x1, z0, z1 = P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max()
    ia, ib = int(np.argmin(P[:, 0] + P[:, 2])), int(np.argmax(P[:, 0] + P[:, 2]))
    ic = int(np.argmax(P[:, 0] - P[:, 2]))
    asal, sx, sz = uc[ia], uc[ic] - uc[ia], uc[ib] - uc[ic]
    isi = []
    for v in np.linspace(0.06, 0.94, n):
        for u in np.linspace(0.06, 0.94, n):
            kumpul = []
            for dv in np.linspace(-0.07, 0.07, 5):
                for du in np.linspace(-0.07, 0.07, 5):
                    q = asal + sx * np.clip(u + du, 0.01, 0.99) + sz * np.clip(v + dv, 0.01, 0.99)
                    kumpul.append(a[int(q[1] * a.shape[0]) % a.shape[0], int(q[0] * a.shape[1]) % a.shape[1]])
            isi.append(np.percentile(kumpul, 70, axis=0) * skala)  # persentil: bawah meja yang gelap tidak ikut menggelapkan
    isi = np.array(isi)
    rata = isi.mean(0).mean()
    w = 1 + (isi / rata - 1) * 0.5
    return {"n": n, "x": [float(x0), float(x1)], "z": [float(z0), float(z1)], "isi": np.clip(w, 0.55, 1.3).round(3).reshape(-1).tolist()}


def bangun(denah: dict, gaya: str = "utama@1", sampel: int = 96, atlas: int = 2048, tujuan: Path | None = None) -> dict:
    """Bangun satu set ke set/<id>/. Set lama dengan id sama ditimpa."""
    b, letak, titik, lampu, lubang = rakit(denah)
    J = b.jala(atlas)
    G = json.loads((AKAR / "styles" / f"{gaya}.json").read_text("utf8"))
    W, D, H = map(float, denah["ukuran"])
    luar = denah.get("jenis") == "luar"
    matahari = _arah_matahari(denah, lubang)
    kaca = [i for i, n in enumerate(J["bahan"]) if n == "!kaca"]
    J["kena"] = ~np.isin(J["B"], kaca)
    tujuan = tujuan or AKAR / "set" / denah["id"]
    with tempfile.TemporaryDirectory() as k:
        kerja = Path(k)
        warna = []
        for n in J["bahan"]:
            if n == "!kaca":
                warna.append([0.8] * 3)
                continue
            if n[0] == "!":
                nama = n.split(":")[-1].lstrip("!")
                im = textures.papan(b.papan_[nama])
                im.save(kerja / nama)
            else:
                im = textures.buat(n)
                im.save(kerja / textures.nama_file(n))
            warna.append(_ke_linear(np.asarray(im.convert("RGB").resize((8, 8))) / 255).mean((0, 1)).clip(0.02, 0.85))
        hasil = panggang(J, np.array(warna), lampu, matahari, [] if luar else [W * 0.12, H * 0.8, D / 2 + 2.2, 2.6], sampel, kerja)
        peta = {n: np.maximum(np.load(kerja / f"{n}.npy"), 0) if hasil["redam"] == "OIDN" else _haluskan(np.load(kerja / f"{n}.npy"), J) for n in ("langit", "matahari", "isi", "lampu") if (kerja / f"{n}.npy").exists()}
        pakai = sum(peta.values()).sum(-1) > 1e-6
        tujuan.mkdir(parents=True, exist_ok=True)
        skala, kisi = {}, {}
        for n, S in G["suasana"].items():
            a, skala[n] = campur(peta, n, S, pakai)
            kisi[n] = _kisi(a, skala[n], J)
            Image.fromarray((_ke_srgb(a) * 255 + 0.5).astype(np.uint8)).save(tujuan / f"light-{n}.webp", quality=88, method=4)
        (tujuan / "set.glb").write_bytes(_glb(J, kerja))
    jarak = 5.0 if not luar else 6.5
    batas = [-W / 2 + 0.15, W / 2 - 0.15, -D / 2 + 0.2, D / 2 + 3.2, H - 0.1] if not luar else [-W / 2 - 3, W / 2 + 3, -D / 2, D / 2 + 5, 9]
    data = {"id": denah["id"], "nama": denah.get("nama", denah["id"]), "jenis": denah.get("jenis", "dalam"), "guna": denah.get("guna", ""), "glb": "set.glb", "gaya": gaya, "batas": [round(v, 2) for v in batas],
            "halang": halangan(letak), "depan": round(D / 2, 2) if not luar else 99,
            "matahari": matahari if matahari[2] > 0 else [-2.5, 5.5, 2.5], "bayangan": 0.34 if luar else 0.2,
            "kamera": denah.get("kamera") or {"arah": 0, "lebar": {"dari": [0, 1.6, round(min(D / 2 + 3.0, jarak + D / 4), 2)], "ke": [0, 1.15, -0.4], "fov": 50}},
            "titik": {**titik, **{f"layar:{q['nama']}": {"pos": q["pos"], "jenis": "pandang", "ukuran": q["ukuran"]} for q in b.layar_}},
            "skala_cahaya": {k: round(v, 4) for k, v in skala.items()}, "kisi": kisi}
    (tujuan / "set.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf8")
    (tujuan / "layout.json").write_text(json.dumps(denah, ensure_ascii=False, indent=2), "utf8")
    return {"id": denah["id"], "segitiga": int(len(J["F"])), "bahan": len(J["bahan"]), "rapat_piksel_per_meter": round(J["rapat"]), "ukuran_mb": round(sum(f.stat().st_size for f in tujuan.iterdir()) / 1e6, 2), "titik": list(titik), **hasil}
