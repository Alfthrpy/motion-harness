"""Technical checks (SPEC-012 layer 1). Only defects that can be measured; whether it is good is judged by people."""
import json
import re
import subprocess
from pathlib import Path

import numpy as np

from .video import folder, load, node

TILE = 90


def _line_at(R, t):
    """The line in progress; in a gap between lines, the nearest. The next line's camera and movement start 0.1 seconds early."""
    b = next((b for b in reversed(R["baris"]) if b["mulai"] - 0.1 <= t <= b["selesai"] + 0.3), None)
    return b["di"] if b else None


def _camera_at(R, t):
    r = next((r for r in R["ruang"] if t < r["sampai"]), R["ruang"][-1])
    return r, next((k for k in reversed(r["kamera"]) if k["t"] <= t + 1e-6), r["kamera"][0])


def check_layout(R: dict, L: dict) -> list[dict]:
    """From layout data: cut-off faces, subtitles over faces, characters covering each other, sliding feet, camera inside a prop."""
    result = []
    ratio = R["ukuran"][0] / R["ukuran"][1]
    prev = {}

    def record(kind, t, content, suggestion):
        result.append({"jenis": kind, "t": round(t, 2), "baris": _line_at(R, t), "isi": content, "saran": suggestion})
    for f in L["layar"]:
        t = f["t"]
        r, k = _camera_at(R, t)
        sub = next((s for s in r["subtitle"] if s["t"] <= t < s["sampai"]), None)
        speaker = next((b["tokoh"] for b in R["baris"] if b["mulai"] <= t <= b["selesai"] and b["teks"]), None)
        focus = k.get("siapa") or ([speaker] if speaker and k["bidik"] == "lebar" else [])
        focus = [focus] if isinstance(focus, str) else focus
        broken = [n for n, o in f["tokoh"].items() if o["jarak"] is None or None in o["kepala"]]
        if broken:
            raise RuntimeError(f"letak {', '.join(broken)} bukan angka pada detik {t}. Ini cacat mesin gerak, bukan arahan. Laporkan beserta arahan.json")
        for n, o in f["tokoh"].items():
            x, y = o["kepala"]
            jx, jy = o["jari"], o["jari"] * ratio
            outside = max(-(x - jx), x + jx - 1) / (2 * jx)
            if n in (focus[1:2] if k["bidik"] == "bahu" else focus[:2]) and k["bidik"] != "benda" and k.get("gerak") != "geser":
                if o["jarak"] < 0 or outside > 0.3 or y - jy * 0.9 < -0.02 or y + jy > 1:
                    record("wajah_terpotong", t, f"wajah {n} keluar bingkai", "ganti ukuran bidikan, atau pakai bidikan dua/lebar bila tokoh berpindah")
                elif abs(o["putar"]) > 2.2 and n == speaker:
                    record("wajah_membelakangi", t, f"{n} bicara sambil membelakangi kamera", "pakai bahu_<lawan>_<pembicara>, atau suruh nengok ke kamera")
                if sub and o["jarak"] > 0 and abs(x - 0.5) < jx + 0.25 and y + jy * 0.72 > 0.655 and y - jy * 0.6 < 0.735:
                    record("subtitle_di_wajah", t, f"subtitle menutupi wajah {n}", "pakai bidikan lebih lebar")
                if o.get("tutup", {}).get("bagian", 0) >= 0.3 and o["tutup"]["oleh"] != "tepi gambar":
                    record("wajah_tertutup", t, f"wajah {n} tertutup {o['tutup']['oleh']}", "pindahkan posisi salah satu tokoh, pindahkan bendanya, atau ganti bidikan")
            p = prev.get(n)
            if p and p[0] == f["ruang"] and t - p[1] < 0.06 and p[3] == f["kamera"]:
                for i, foot in enumerate(o["tapak"]):
                    if foot["menapak"] and p[2][i]["menapak"] and abs(foot["x"] - p[2][i]["x"]) > 0.03:
                        record("kaki_meluncur", t, f"telapak {n} bergeser {abs(foot['x'] - p[2][i]['x']) * 100:.0f} cm saat menapak", "laporkan; ini cacat mesin, bukan arahan")
            prev[n] = (f["ruang"], t, o["tapak"], f["kamera"])
        if speaker and speaker not in f["tokoh"]:
            record("pembicara_tidak_ada", t, f"{speaker} bicara tetapi tidak ada di panggung", "mulai dia di titik di dalam ruangan, atau suruh jalan masuk sebelum bicara")
        o = f["tokoh"].get(speaker)
        if o and o["jarak"] > 0 and o["jari"] < 0.085 and k["bidik"] in ("lebar", "dua"):
            record("wajah_kecil", t, f"wajah {speaker} terlalu kecil saat bicara", "pakai sedang atau dekat untuk pembicaranya; lebar cukup untuk membuka adegan")
        if o and k["bidik"] in ("lebar", "dua") and abs(o["putar"]) > 2.0:
            record("pembicara_membelakangi", t, f"{speaker} bicara tetapi yang terlihat punggungnya", "pakai sedang_<pembicara>, atau ubah posisi supaya ia tidak berdiri di antara kamera dan lawan bicaranya")
        if f.get("depan", 0) > 0.34 and k["bidik"] not in ("lebar", "benda"):
            record("depan_penuh", t, "perabot di dekat kamera memenuhi gambar", "ganti bidikan atau pindahkan tokohnya")
        found = [(n, o) for n, o in f["tokoh"].items() if o["jarak"] > 0 and -0.1 < o["kepala"][0] < 1.1]
        for i, (n, o) in enumerate(found):
            for m, q in found[i + 1:]:
                if (j := float(np.hypot(o["letak"][0] - q["letak"][0], o["letak"][2] - q["letak"][2]))) < 0.74:
                    record("terlalu_rapat", t, f"{n} dan {m} berdiri terlalu rapat", "pindahkan salah satunya ke titik lain, atau suruh jalan menjauh; jarak ngobrol 0,9 sampai 1,6 m")
                d = np.hypot(q["kepala"][0] - o["kepala"][0], (q["kepala"][1] - o["kepala"][1]) / ratio)
                if abs(q["jarak"] - o["jarak"]) < 0.3 and d < 0.8 * (q["jari"] + o["jari"]):
                    record("kepala_bertabrakan", t, f"kepala {n} dan {m} saling menembus", "beri jarak: pindahkan salah satu ke titik lain")
    result = _merge(result)
    minimum = {"wajah_kecil": 1.6, "depan_penuh": 0.6, "wajah_tertutup": 0.35, "pembicara_membelakangi": 0.8, "terlalu_rapat": 1.0}  # a brief moment does not disturb
    return [x for x in result if x["sampai"] - x["t"] >= minimum.get(x["jenis"], 0) - 1e-6]


def _merge(h: list[dict], gap=0.5) -> list[dict]:
    """Identical findings close together become one span."""
    result = []
    for x in h:
        q = next((q for q in reversed(result) if q["jenis"] == x["jenis"] and q["isi"] == x["isi"] and x["t"] - q["sampai"] <= gap), None)
        if q:
            q["sampai"] = x["t"]
        else:
            result.append({**x, "sampai": x["t"]})
    return result


def check_rhythm(R: dict) -> list[dict]:
    h = []
    for r in R["ruang"]:
        K = r["kamera"]
        used = {}
        for k in K:
            if k["bidik"] not in ("lebar", "benda", "bebas"):
                used.setdefault((k["bidik"], str(k.get("siapa"))), []).append(k)
        for (b, _), shots in used.items():
            if len(shots) > max(3, 0.34 * len(K)):
                n = "_".join([b, *([shots[0]["siapa"]] if isinstance(shots[0]["siapa"], str) else shots[0]["siapa"])])
                h.append({"jenis": "bidikan_berulang", "t": shots[3]["t"], "sampai": shots[-1]["t"], "baris": _line_at(R, shots[3]["t"] + 0.2), "isi": f"{n} dipakai {len(shots)} kali di adegan ini", "saran": "selingi dengan dekat, sangat_dekat, bahu, dua, atau benda supaya tidak bolak-balik"})
        for a, b in zip(K, K[1:] + [{"t": r["sampai"], "gerak": ""}]):
            if b["t"] - a["t"] < 0.35:
                h.append({"jenis": "potongan_kilat", "t": a["t"], "sampai": b["t"], "baris": _line_at(R, a["t"]), "isi": f"bidikan hanya {b['t'] - a['t']:.2f} detik", "saran": "gabungkan dengan bidikan sebelumnya"})
            busy = any(a["t"] <= e["t"] < b["t"] and e["lakukan"] not in ("nengok", "_simak") for x in r["tokoh"] for e in x["kejadian"])
            if b["t"] - a["t"] > 7.5 and not busy:
                h.append({"jenis": "bidikan_mati", "t": a["t"], "sampai": b["t"], "baris": _line_at(R, a["t"] + 0.2), "isi": f"{b['t'] - a['t']:.1f} detik satu bidikan tanpa aksi", "saran": "tambah reaksi atau potong ke lawan bicara"})
    return h


def video(R: dict, f: Path) -> list[dict]:
    """From the MP4: blank frames, frozen picture, audio length, loudness."""
    from .sound import measure
    h = []
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"fps=5,scale={TILE}:160,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    g = np.frombuffer(p.stdout, np.uint8).reshape(-1, 160, TILE).astype(float)
    if not len(g):
        return [{"jenis": "video_rusak", "t": 0, "isi": "video tidak bisa dibaca", "saran": "render ulang"}]
    for i in np.flatnonzero(g.std((1, 2)) < 4):
        h.append({"jenis": "frame_kosong", "t": i / 5, "baris": _line_at(R, i / 5), "isi": "gambar hampir satu warna", "saran": "periksa kamera pada waktu ini"})
    still = np.abs(np.diff(g, axis=0)).mean((1, 2)) < 0.004
    n = 0
    for i, d in enumerate([*still, False]):
        n = n + 1 if d else 0
        if n == 8:
            h.append({"jenis": "gambar_macet", "t": (i - 7) / 5, "baris": _line_at(R, i / 5), "isi": "gambar tidak berubah lebih dari 1,5 detik", "saran": "render ulang; tokoh seharusnya selalu bernapas"})
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(f)], capture_output=True, text=True).stdout)["streams"]
    durations = {s["codec_type"]: float(s.get("duration", 0)) for s in d}
    if "audio" not in durations:
        h.append({"jenis": "tanpa_suara", "t": 0, "isi": "video tidak punya suara", "saran": "jalankan suara lalu render ulang"})
    else:
        if abs(durations["audio"] - durations["video"]) > 0.15:
            h.append({"jenis": "panjang_beda", "t": 0, "isi": f"gambar {durations['video']:.2f} detik, suara {durations['audio']:.2f} detik", "saran": "render ulang tanpa --from dan --to"})
        u = measure(f)
        if abs(u["lufs"] + 14) > 1.2 or u["puncak_db"] > -0.3:
            h.append({"jenis": "kenyaringan", "t": 0, "isi": f"{u['lufs']} LUFS, puncak {u['puncak_db']} dB; target -14 dan di bawah -0,3", "saran": "jalankan suara ulang"})
    return _merge([{"baris": None, **x} for x in h])


def check_reach(R: dict, L: dict) -> list[dict]:
    """Props taken or handed over from an implausible distance."""
    h = []
    for g in L.get("galat") or []:
        m = re.search(r"(\S+: .*terlalu jauh .*) pada detik (-?[\d.]+)", g)
        if m:
            t = float(m[2])
            h.append({"jenis": "benda_terlalu_jauh", "t": t, "sampai": t, "baris": _line_at(R, t), "isi": m[1], "saran": "tambahkan aksi jalan yang tertulis di atas pada baris sebelumnya; mesin mencari sendiri tempat berdirinya. Jangan menghapus aksi yang dibutuhkan cerita"})
    for r in R["ruang"]:
        for x in r["tokoh"]:
            for e in x["kejadian"]:
                if e["lakukan"] != "beri":
                    continue
                f = min((f for f in L["layar"] if r["mulai"] <= f["t"] < r["sampai"]), key=lambda f: abs(f["t"] - e["t"]), default=None)
                if f and {x["nama"], e["ke"]} <= set(f["tokoh"]):
                    a, b = f["tokoh"][x["nama"]]["letak"], f["tokoh"][e["ke"]]["letak"]
                    j = float(np.hypot(a[0] - b[0], a[2] - b[2]))
                    visible = min((q for q in L["layar"] if r["mulai"] <= q["t"] < r["sampai"]), key=lambda q: abs(q["t"] - e["t"] - 0.35))["tokoh"][x["nama"]]["tangan"]
                    if not any(0.02 < hx < 0.98 and hy < 0.9 for hx, hy in visible):
                        h.append({"jenis": "serah_tak_terlihat", "t": e["t"], "sampai": e["t"], "baris": _line_at(R, e["t"]), "isi": f"{x['nama']} menyerahkan {e['benda']} di luar gambar", "saran": f"pakai dua_{x['nama']}_{e['ke']} atau sedang di baris ini"})
                    if j > 1.2:
                        h.append({"jenis": "beri_terlalu_jauh", "t": e["t"], "sampai": e["t"], "baris": _line_at(R, e["t"]), "isi": f"{x['nama']} menyerahkan {e['benda']} ke {e['ke']} dari jarak {j:.1f} m", "saran": "suruh salah satu jalan ke yang lain di baris sebelumnya"})
    return h


def check(id_: str) -> dict:
    R, d = load(id_, "rencana.json"), folder(id_)
    node(d, "--report", "--every", "0.1")
    L = json.loads((d / "laporan.json").read_text("utf8"))
    h = check_layout(R, L) + check_reach(R, L) + check_rhythm(R)
    f = next((d / n for n in ("final.mp4", "draf.mp4") if (d / n).is_file()), None)
    if f:
        h += video(R, f)
    h.sort(key=lambda x: x["t"])
    (d / "temuan.json").write_text(json.dumps(h, ensure_ascii=False, indent=1), "utf8")
    return {"temuan": h[:12], "jumlah": len(h), "video": f.name if f else "belum dirender; hanya tata letak yang diperiksa", "catatan": "Bersih di sini berarti tidak ada cacat teknis yang terukur, bukan berarti videonya bagus."}
