"""From layout to a ready set: geometry, textures, baked light, and set.json."""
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

from ..environment import ROOT, env_key
from . import textures
from .shapes import Assembler
from .layout import arrange
from .catalog import CATALOG, random_for

LAMPS = {"pagi": 0.12, "sore": 0.3, "tegang": 0.3, "malam": 3.2}  # how strongly the lamps glow per mood
BRIGHTNESS = {"pagi": 0.8, "sore": 0.72, "tegang": 0.56, "malam": 0.46}  # target average brightness


class SetError(ValueError):
    def __init__(self, items):
        super().__init__("\n".join(items))
        self.items = items


def _ke_linear(c):
    c = np.asarray(c, float)
    return np.where(c <= 0.04045, c / 12.92, ((c + 0.055) / 1.055) ** 2.4)


def _ke_srgb(c):
    c = np.clip(c, 0, 1)
    return np.where(c <= 0.0031308, c * 12.92, 1.055 * c ** (1 / 2.4) - 0.055)


def _hex(h, neutral=0.0):
    c = _ke_linear([int(h[i:i + 2], 16) / 255 for i in (1, 3, 5)])
    c = c / c.max()
    return c + (1 - c) * neutral


def assemble(layout: dict):
    placed, points, errors = arrange(layout)
    for where, v in (("lantai", layout.get("lantai", "ubin:#d9b48a")), *((f"dinding.{k}", v) for k, v in (layout.get("dinding") or {}).items() if k not in ("tinggi_bawah", "lis"))):
        try:
            textures.parse(v)
        except ValueError as e:
            errors.append(f"{where}: {e}")
    if errors:
        raise SetError(errors)
    b = Assembler()
    W, D, H = map(float, layout["ukuran"])
    outdoor = layout.get("jenis") == "luar"
    holes = {"dinding_belakang": [], "dinding_kiri": [], "dinding_kanan": [], "dinding_depan": []}
    front = _front_props(layout, placed) if not outdoor else set()
    lamps = []
    for name, k in placed.items():
        K = CATALOG[k.content["jenis"]]
        scale = k.content.get("besar", 1)
        b.place(k.x, k.y, k.z, k.facing, scale, name, random_for(layout["id"] + name))
        try:
            K["gambar"](b, *(v / scale for v in (k.w, k.h, k.d)), k.content, b.r)
        except ValueError as e:
            raise SetError([f'benda "{name}": {e}']) from e
        if "lampu" in K:
            y, strength = K["lampu"]
            lamps.append([k.x, k.y + y * scale, k.z + 0.02, strength])
        if k.content["jenis"] in ("jendela", "jendela_bulat") and k.content["letak"]["hub"] == "di_dinding":
            s = k.content["letak"]["ke"]
            middle = {"dinding_belakang": k.x + W / 2, "dinding_kiri": D / 2 + 1.5 - k.z, "dinding_kanan": k.z + D / 2, "dinding_depan": W / 2 - k.x}[s]
            t = 0.03 if k.content["jenis"] == "jendela" else k.w * 0.13
            holes[s].append((middle - k.w / 2 + t, k.y + t, middle + k.w / 2 - t, k.y + k.h - t))
    b.place(0, 0, 0, 0, 1, "_lantai", None)
    floor = layout.get("lantai", "ubin:#d9b48a")
    if outdoor:
        w, d = W + 1, D + 2
        b.plane((-w / 2, 0, d / 2), (1, 0, 0), (0, 0, -1), w, d, floor)
        b.name = "_luar"
        for x, z, lw, ld in ((-w / 2 - 12, d / 2, 12, d), (w / 2, d / 2, 12, d), (-w / 2 - 12, -d / 2, w + 24, 14), (-w / 2 - 12, d / 2 + 4, w + 24, 4)):
            b.plane((x, 0, z), (1, 0, 0), (0, 0, -1), lw, ld, floor, density=0.2, shift=(x + w / 2, z - d / 2))
        for p in layout.get("petak", []):
            x0, z0, x1, z1 = p["x"][0] * w / 2, p["z"][0] * d / 2, p["x"][1] * w / 2, p["z"][1] * d / 2
            if abs(p["x"][0]) >= 1:
                x0 = -w / 2 - 12
            if abs(p["x"][1]) >= 1:
                x1 = w / 2 + 12
            b.plane((x0, 0.012, z1), (1, 0, 0), (0, 0, -1), x1 - x0, z1 - z0, p["bahan"], density=0.6)
    else:
        # the floor extends forward so it does not run out in wide shots
        b.plane((-W / 2, 0, D / 2 + 4.2), (1, 0, 0), (0, 0, -1), W, D + 4.2, floor)
        dn = layout.get("dinding") or {}
        upper, lower, tb = dn.get("atas", "cat:#e9c79a"), dn.get("bawah"), float(dn.get("tinggi_bawah", 0.95)) if dn.get("bawah") else 0.0
        b.name = "_dinding"
        for name, origin, u, width in (("dinding_depan", (W / 2, 0, D / 2), (-1, 0, 0), W), ("dinding_belakang", (-W / 2, 0, -D / 2), (1, 0, 0), W), ("dinding_kiri", (-W / 2, 0, D / 2 + 1.5), (0, 0, -1), D + 1.5), ("dinding_kanan", (W / 2, 0, -D / 2), (0, 0, 1), D + 1.5)):
            L = holes[name]
            b.name = "_depan" if name == "dinding_depan" else "_dinding"
            b.plane((origin[0], tb, origin[2]), u, (0, 1, 0), width, H - tb, upper, [(q[0], q[1] - tb, q[2], q[3] - tb) for q in L])
            if lower:
                b.plane(origin, u, (0, 1, 0), width, tb, lower, [q for q in L if q[1] < tb])
            n = np.cross(u, (0, 1, 0))
            c = np.array(origin, float) + np.array(u, float) * width / 2
            for y, t, thickness, material in ((0.05, 0.1, 0.022, "kayu:" + dn.get("lis", "#7a4630")), *(((tb, 0.05, 0.035, "kayu:" + dn.get("lis", "#7a4630")),) if lower else ()), (H - 0.03, 0.06, 0.04, "kayu:" + dn.get("lis", "#7a4630"))):
                q = c + n * thickness / 2
                size = (width, t, thickness) if abs(u[0]) else (thickness, t, width)
                b.box(*size, q[0], y, q[2], material, 0.006)
        b.name = "_atap"
        b.plane((-W / 2, H, -D / 2), (1, 0, 0), (0, 0, 1), W, D + 1.5, layout.get("langit_langit", "cat:#f4ead6"), density=0.5)
    if not lamps:
        lamps = [[0, H - 0.25 if not outdoor else 3.2, 0, 1.0]]
    for p in b.patches:
        p["depan"] = p["nama"] in front or p["nama"] == "_depan"
    return b, placed, points, lamps, holes


def _front_props(layout: dict, placed: dict) -> set[str]:
    """Props attached to the front wall, plus whatever sits on them; hidden while the camera is outside."""
    result = {b["nama"] for b in layout["benda"] if b["letak"].get("ke") == "dinding_depan"}
    for _ in placed:
        result |= {b["nama"] for b in layout["benda"] if b["letak"]["hub"] == "di_atas" and b["letak"]["ke"] in result}
    return result


def _sun_direction(layout, holes):
    """The sun enters through a window if there is one; otherwise from the front left."""
    m = layout.get("matahari")
    if isinstance(m, list) and len(m) == 3:
        return [float(v) for v in m]
    if layout.get("jenis") == "luar":
        return [-4.0, 6.0, 3.5]
    if holes["dinding_kiri"]:
        return [-6.0, 4.6, 0.8]
    if holes["dinding_kanan"]:
        return [6.0, 4.6, 0.8]
    return [-2.6, 5.0, -5.2]


def obstacles(placed: dict) -> list[list[float]]:
    """Bases of props standing on the floor, for walking and the camera."""
    result = []
    for k in placed.values():
        K = CATALOG[k.content["jenis"]]
        if K.get("tembus") or k.h < 0.05:
            continue
        w, d = (v * k.content.get("besar", 1) for v in K["alas"]) if "alas" in K else (k.w, k.d)
        result.append([round(v, 3) for v in (k.x, k.z, k.facing, w, d, k.y, k.y + k.h)])
    return result


def blender_command() -> list[str]:
    """The user's Blender if present, otherwise the bpy package."""
    for c in (env_key("BLENDER"), shutil.which("blender"), *sorted(Path("C:/Program Files/Blender Foundation").glob("*/blender.exe"), reverse=True), "/Applications/Blender.app/Contents/MacOS/Blender"):
        if c and Path(c).exists():
            return [str(c), "-b", "--factory-startup", "-P"]
    try:
        import importlib.util
        if importlib.util.find_spec("bpy"):
            return [sys.executable]
    except ImportError:
        pass
    raise SetError(["Blender tidak ditemukan. Pasang Blender, isi BLENDER di .env dengan jalurnya, atau jalankan: uv sync --extra blender"])


def bake(J, color, lamps, sun, content, samples, work_dir: Path) -> dict:
    np.savez(work_dir / "jala.npz", P=J["P"], N=J["N"], uc=J["uc"], F=J["F"][J["kena"]], B=J["B"][J["kena"]], depan=J["depan"][J["kena"]], warna=color, tembus=np.array([n.startswith("pancar") for n in J["bahan"]]), lampu=np.array(lamps, float).reshape(-1, 4), matahari=np.array(sun, float), isi=np.array(content, float))
    cmd = blender_command()
    gpu = os.environ.get("STAGE_GPU", "1")
    p = subprocess.run([*cmd, str(Path(__file__).with_name("bake.py")), *(["--"] if len(cmd) > 1 else []), str(work_dir / "jala.npz"), str(work_dir), str(J["atlas"]), str(samples), gpu], capture_output=True, text=True)
    line = [q for q in p.stdout.splitlines() if q.startswith("HASIL ")]
    if p.returncode or not line:
        raise SetError(["Blender gagal memanggang: " + (p.stderr or p.stdout)[-800:]])
    result = json.loads(line[-1][6:])
    q = subprocess.run([*cmd, str(Path(__file__).with_name("bake.py")), *(["--"] if len(cmd) > 1 else []), "redam", str(work_dir), ",".join(result["waktu"]), str(J["atlas"])], capture_output=True, text=True)
    result["redam"] = "OIDN" if "HASIL" in q.stdout and q.returncode == 0 else "cadangan: " + " ".join((q.stderr or q.stdout).split())[-200:]
    return result


def _smoothen(a, J, repeat=2):
    """Reduce speckle inside each slot of the map without leaking colour into its neighbours: edge-aware 3x3 smoothing."""
    a = np.maximum(a, 0)
    for _ in range(repeat):
        L = np.log(a.mean(-1) + 0.02)
        total_, weights = a.copy(), np.ones(a.shape[:2])
        for dy, dx in ((0, 1), (1, 0), (0, -1), (-1, 0), (1, 1), (-1, -1), (1, -1), (-1, 1)):
            g, l = np.roll(a, (dy, dx), (0, 1)), np.roll(L, (dy, dx), (0, 1))
            w = np.exp(-((l - L) / 0.16) ** 2) * (1 if dx * dy == 0 else 0.7)
            total_ += g * w[..., None]
            weights += w
        a = total_ / weights[..., None]
    return a


def mix(maps: dict[str, np.ndarray], mood: str, S: dict, used) -> tuple[np.ndarray, float]:
    """Light map for one mood. Returns an image 0..1 and its multiplier."""
    def mean(a):
        return max(float(a[used].mean()), 1e-5)
    dark = mood == "malam"
    q = 0.15 if dark else 0.45  # materials are already warm; fully coloured light turns everything orange
    weights = {"langit": _hex(S["langit"], q) * S["isi"] * (0.3 if dark else 0.5), "isi": (_hex(S["langit"], q) * 0.6 + _hex(S["matahari"], q) * 0.4) * S["isi"] * (0.12 if dark else 0.42),
             "matahari": _hex(S["matahari"], 0.25) * S["kuat"] * (0.1 if dark else 0.24), "lampu": _hex("#ffca85", 0.1) * LAMPS.get(mood, 0.3) * 0.5}
    total = sum(a / mean(a) * weights[n] for n, a in maps.items())
    total *= BRIGHTNESS.get(mood, 0.75) / mean(total)
    # soft shoulder so sun patches do not go flat white
    total = np.where(total > 0.9, 0.9 + (1 - np.exp(-(total - 0.9) / 0.9)) * 0.9, total)
    scale = float(np.percentile(total[used], 99.8))
    return np.clip(total / scale, 0, 1), scale


def _glb(J, texture_folder: Path) -> bytes:
    blob, views, accessors, material, image, texture_list = bytearray(), [], [], [], [], []

    def save(a, target=None):
        while len(blob) % 4:
            blob.append(0)
        views.append({"buffer": 0, "byteOffset": len(blob), "byteLength": len(a), **({"target": target} if target else {})})
        blob.extend(a)
        return len(views) - 1

    def accessor(a, kind, type_, **extra):
        accessors.append({"bufferView": save(a.tobytes(), 34963 if kind == 5125 else 34962), "componentType": kind, "count": len(a), "type": type_, **extra})
        return len(accessors) - 1

    separate, seen_textures = {0: [], 1: []}, {}
    for i, name, side in [(i, n, s) for s in (0, 1) for i, n in enumerate(J["bahan"])]:
        m = (J["B"] == i) & (J["depan"] == bool(side))
        if not m.any():
            continue
        F = J["F"][m]
        used, inverse = np.unique(F, return_inverse=True)
        P = J["P"][used].astype(np.float32)
        prim = {"attributes": {"POSITION": accessor(P, 5126, "VEC3", min=P.min(0).tolist(), max=P.max(0).tolist()), "NORMAL": accessor(J["N"][used].astype(np.float32), 5126, "VEC3"), "TEXCOORD_0": accessor(J["uv"][used].astype(np.float32), 5126, "VEC2"), "TEXCOORD_1": accessor(J["uc"][used].astype(np.float32), 5126, "VEC2")},
                "indices": accessor(inverse.reshape(-1).astype(np.uint32), 5125, "SCALAR"), "material": len(material)}
        separate[side].append(prim)
        if name in seen_textures:
            prim["material"] = seen_textures[name]
            continue
        seen_textures[name] = len(material)
        if name == "!kaca":
            material.append({"name": "kaca", "alphaMode": "BLEND", "doubleSided": True, "pbrMetallicRoughness": {"baseColorFactor": [0.85, 0.95, 0.95, 0.14]}})
            continue
        f = texture_folder / (name.split(":")[-1].lstrip("!") if name[0] == "!" else textures.file_name(name))
        k = io.BytesIO()
        Image.open(f).convert("RGB").save(k, "JPEG", quality=90)
        image.append({"bufferView": save(k.getvalue()), "mimeType": "image/jpeg"})
        texture_list.append({"source": len(image) - 1, "sampler": 0})
        material.append({"name": name, "doubleSided": name.startswith("daun"), "pbrMetallicRoughness": {"baseColorTexture": {"index": len(texture_list) - 1}, "metallicFactor": 0}})
    while len(blob) % 4:
        blob.append(0)
    found = [s for s in (0, 1) if separate[s]]
    G = {"asset": {"version": "2.0", "generator": "panggung"}, "scene": 0, "scenes": [{"nodes": list(range(len(found)))}], "nodes": [{"mesh": n, "name": "depan" if s else "set"} for n, s in enumerate(found)], "meshes": [{"primitives": separate[s]} for s in found], "materials": material, "textures": texture_list, "images": image, "samplers": [{"magFilter": 9729, "minFilter": 9987, "wrapS": 10497, "wrapT": 10497}], "accessors": accessors, "bufferViews": views, "buffers": [{"byteLength": len(blob)}]}
    j = json.dumps(G, separators=(",", ":")).encode()
    j += b" " * (-len(j) % 4)
    return struct.pack("<4sII", b"glTF", 2, 28 + len(j) + len(blob)) + struct.pack("<I4s", len(j), b"JSON") + j + struct.pack("<I4s", len(blob), b"BIN\0") + bytes(blob)


def _grid(a, scale, J, n=12):
    """Light colour above the floor, used to tint characters by where they stand."""
    uc, P = J["lantai"]
    x0, x1, z0, z1 = P[:, 0].min(), P[:, 0].max(), P[:, 2].min(), P[:, 2].max()
    ia, ib = int(np.argmin(P[:, 0] + P[:, 2])), int(np.argmax(P[:, 0] + P[:, 2]))
    ic = int(np.argmax(P[:, 0] - P[:, 2]))
    origin, sx, sz = uc[ia], uc[ic] - uc[ia], uc[ib] - uc[ic]
    content = []
    for v in np.linspace(0.06, 0.94, n):
        for u in np.linspace(0.06, 0.94, n):
            samples = []
            for dv in np.linspace(-0.07, 0.07, 5):
                for du in np.linspace(-0.07, 0.07, 5):
                    q = origin + sx * np.clip(u + du, 0.01, 0.99) + sz * np.clip(v + dv, 0.01, 0.99)
                    samples.append(a[int(q[1] * a.shape[0]) % a.shape[0], int(q[0] * a.shape[1]) % a.shape[1]])
            content.append(np.percentile(samples, 70, axis=0) * scale)  # percentile: the dark under a table must not darken the result
    content = np.array(content)
    mean = content.mean(0).mean()
    w = 1 + (content / mean - 1) * 0.5
    return {"n": n, "x": [float(x0), float(x1)], "z": [float(z0), float(z1)], "isi": np.clip(w, 0.55, 1.3).round(3).reshape(-1).tolist()}


def build(layout: dict, style: str = "utama@1", samples: int = 96, atlas: int = 2048, target_dir: Path | None = None) -> dict:
    """Build one set into set/<id>/. An old set with the same id is overwritten."""
    b, placed, points, lamps, holes = assemble(layout)
    J = b.mesh(atlas)
    G = json.loads((ROOT / "styles" / f"{style}.json").read_text("utf8"))
    W, D, H = map(float, layout["ukuran"])
    outdoor = layout.get("jenis") == "luar"
    sun = _sun_direction(layout, holes)
    glass_pane = [i for i, n in enumerate(J["bahan"]) if n == "!kaca"]
    J["kena"] = ~np.isin(J["B"], glass_pane)
    target_dir = target_dir or ROOT / "set" / layout["id"]
    with tempfile.TemporaryDirectory() as k:
        work_dir = Path(k)
        color = []
        for n in J["bahan"]:
            if n == "!kaca":
                color.append([0.8] * 3)
                continue
            if n[0] == "!":
                name = n.split(":")[-1].lstrip("!")
                im = textures.board(b.boards[name])
                im.save(work_dir / name)
            else:
                im = textures.create(n)
                im.save(work_dir / textures.file_name(n))
            color.append(_ke_linear(np.asarray(im.convert("RGB").resize((8, 8))) / 255).mean((0, 1)).clip(0.02, 0.85))
        result = bake(J, np.array(color), lamps, sun, [] if outdoor else [W * 0.12, H * 0.8, D / 2 + 2.2, 2.6], samples, work_dir)
        maps = {n: np.maximum(np.load(work_dir / f"{n}.npy"), 0) if result["redam"] == "OIDN" else _smoothen(np.load(work_dir / f"{n}.npy"), J) for n in ("langit", "matahari", "isi", "lampu") if (work_dir / f"{n}.npy").exists()}
        used = sum(maps.values()).sum(-1) > 1e-6
        target_dir.mkdir(parents=True, exist_ok=True)
        scale, grid = {}, {}
        for n, S in G["suasana"].items():
            a, scale[n] = mix(maps, n, S, used)
            grid[n] = _grid(a, scale[n], J)
            Image.fromarray((_ke_srgb(a) * 255 + 0.5).astype(np.uint8)).save(target_dir / f"light-{n}.webp", quality=88, method=4)
        (target_dir / "set.glb").write_bytes(_glb(J, work_dir))
    gap = 5.0 if not outdoor else 6.5
    limit = [-W / 2 + 0.15, W / 2 - 0.15, -D / 2 + 0.2, D / 2 + 3.2, H - 0.1] if not outdoor else [-W / 2 - 3, W / 2 + 3, -D / 2, D / 2 + 5, 9]
    data = {"id": layout["id"], "nama": layout.get("nama", layout["id"]), "jenis": layout.get("jenis", "dalam"), "guna": layout.get("guna", ""), "glb": "set.glb", "gaya": style, "batas": [round(v, 2) for v in limit],
            "halang": obstacles(placed), "depan": round(D / 2, 2) if not outdoor else 99,
            "matahari": sun if sun[2] > 0 else [-2.5, 5.5, 2.5], "bayangan": 0.34 if outdoor else 0.2,
            "kamera": layout.get("kamera") or {"arah": 0, "lebar": {"dari": [0, 1.6, round(min(D / 2 + 3.0, gap + D / 4), 2)], "ke": [0, 1.15, -0.4], "fov": 50}},
            "titik": {**points, **{f"layar:{q['nama']}": {"pos": q["pos"], "jenis": "pandang", "ukuran": q["ukuran"]} for q in b.screens}},
            "skala_cahaya": {k: round(v, 4) for k, v in scale.items()}, "kisi": grid}
    (target_dir / "set.json").write_text(json.dumps(data, ensure_ascii=False, indent=1), "utf8")
    (target_dir / "layout.json").write_text(json.dumps(layout, ensure_ascii=False, indent=2), "utf8")
    return {"id": layout["id"], "segitiga": int(len(J["F"])), "bahan": len(J["bahan"]), "rapat_piksel_per_meter": round(J["rapat"]), "ukuran_mb": round(sum(f.stat().st_size for f in target_dir.iterdir()) / 1e6, 2), "titik": list(points), **result}
