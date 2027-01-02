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
    b = next((b for b in reversed(R["lines"]) if b["start"] - 0.1 <= t <= b["end"] + 0.3), None)
    return b["at"] if b else None


def _camera_at(R, t):
    r = next((r for r in R["rooms"] if t < r["until"]), R["rooms"][-1])
    return r, next((k for k in reversed(r["camera"]) if k["t"] <= t + 1e-6), r["camera"][0])


def check_layout(R: dict, L: dict) -> list[dict]:
    """From layout data: cut-off faces, subtitles over faces, characters covering each other, sliding feet, camera inside a prop."""
    result = []
    ratio = R["size"][0] / R["size"][1]
    prev = {}

    def record(kind, t, content, suggestion):
        result.append({"kind": kind, "t": round(t, 2), "line": _line_at(R, t), "content": content, "suggestion": suggestion})
    for f in L["screen"]:
        t = f["t"]
        r, k = _camera_at(R, t)
        sub = next((s for s in r["subtitle"] if s["t"] <= t < s["until"]), None)
        speaker = next((b["character"] for b in R["lines"] if b["start"] <= t <= b["end"] and b["text"] and b["character"] != "narrator"), None)
        focus = k.get("who") or ([speaker] if speaker and k["shot"] == "wide" else [])
        focus = [focus] if isinstance(focus, str) else focus
        broken = [n for n, o in f["characters"].items() if o["distance_apart"] is None or None in o["head"]]
        if broken:
            raise RuntimeError(f"letak {', '.join(broken)} bukan angka pada detik {t}. Ini cacat mesin gerak, bukan arahan. Laporkan beserta direction.json")
        for n, o in f["characters"].items():
            x, y = o["head"]
            jx, jy = o["radius"], o["radius"] * ratio
            outside = max(-(x - jx), x + jx - 1) / (2 * jx)
            if n in (focus[1:2] if k["shot"] == "shoulder" else focus[:2]) and k["shot"] != "prop" and k.get("motion") != "pan":
                if o["distance_apart"] < 0 or outside > 0.3 or y - jy * 0.9 < -0.02 or y + jy > 1:
                    record("wajah_terpotong", t, f"wajah {n} keluar bingkai", "ganti ukuran bidikan, atau pakai two_<a>_<b> atau wide bila tokoh berpindah")
                elif abs(o["turn"]) > 2.2 and n == speaker:
                    record("wajah_membelakangi", t, f"{n} bicara sambil membelakangi kamera", "pakai shoulder_<lawan>_<pembicara>, atau beri aksi look ke camera")
                if sub and o["distance_apart"] > 0 and abs(x - 0.5) < jx + 0.25 and y + jy * 0.72 > 0.655 and y - jy * 0.6 < 0.735:
                    record("subtitle_di_wajah", t, f"subtitle menutupi wajah {n}", "pakai bidikan yang lebih luas, misalnya medium atau full")
                if o.get("covered", {}).get("fraction", 0) >= 0.3 and o["covered"]["by"] != "tepi gambar":
                    record("wajah_tertutup", t, f"wajah {n} tertutup {o['covered']['by']}", "pindahkan posisi salah satu tokoh, pindahkan bendanya, atau ganti bidikan")
            p = prev.get(n)
            if p and p[0] == f["rooms"] and t - p[1] < 0.06 and p[3] == f["camera"]:
                for i, foot in enumerate(o["feet"]):
                    if foot["grounded"] and p[2][i]["grounded"] and abs(foot["x"] - p[2][i]["x"]) > 0.03:
                        record("kaki_meluncur", t, f"telapak {n} bergeser {abs(foot['x'] - p[2][i]['x']) * 100:.0f} cm saat menapak", "laporkan; ini cacat mesin, bukan arahan")
            prev[n] = (f["rooms"], t, o["feet"], f["camera"])
        if speaker and speaker not in f["characters"]:
            record("pembicara_tidak_ada", t, f"{speaker} bicara tetapi tidak ada di panggung", "mulai dia di titik di dalam ruangan, atau suruh jalan masuk sebelum bicara")
        o = f["characters"].get(speaker)
        if o and o["distance_apart"] > 0 and o["radius"] < 0.085 and k["shot"] in ("wide", "two"):
            record("wajah_kecil", t, f"wajah {speaker} terlalu kecil saat bicara", "pakai medium atau close untuk pembicaranya; wide cukup untuk membuka adegan")
        if o and k["shot"] in ("wide", "two") and abs(o["turn"]) > 2.0:
            record("pembicara_membelakangi", t, f"{speaker} bicara tetapi yang terlihat punggungnya", "pakai medium_<pembicara>, atau ubah posisi supaya ia tidak berdiri di antara kamera dan lawan bicaranya")
        if f.get("front", 0) > 0.34 and k["shot"] not in ("wide", "prop"):
            record("depan_penuh", t, "perabot di dekat kamera memenuhi gambar", "ganti bidikan atau pindahkan tokohnya")
        found = [(n, o) for n, o in f["characters"].items() if o["distance_apart"] > 0 and -0.1 < o["head"][0] < 1.1]
        for i, (n, o) in enumerate(found):
            for m, q in found[i + 1:]:
                if (j := float(np.hypot(o["position"][0] - q["position"][0], o["position"][2] - q["position"][2]))) < 0.74:
                    record("terlalu_rapat", t, f"{n} dan {m} berdiri terlalu rapat", "pindahkan salah satunya ke titik lain, atau suruh jalan menjauh; jarak ngobrol 0,9 sampai 1,6 m")
                d = np.hypot(q["head"][0] - o["head"][0], (q["head"][1] - o["head"][1]) / ratio)
                if abs(q["distance_apart"] - o["distance_apart"]) < 0.3 and d < 0.8 * (q["radius"] + o["radius"]):
                    record("kepala_bertabrakan", t, f"kepala {n} dan {m} saling menembus", "beri jarak: pindahkan salah satu ke titik lain")
    result = _merge(result)
    minimum = {"wajah_kecil": 1.6, "depan_penuh": 0.6, "wajah_tertutup": 0.35, "pembicara_membelakangi": 0.8, "terlalu_rapat": 1.0}  # a brief moment does not disturb
    return [x for x in result if x["until"] - x["t"] >= minimum.get(x["kind"], 0) - 1e-6]


def check_painted(R: dict, L: dict) -> list[dict]:
    """Words and use of the frame in screen modules. The agent that wrote them cannot see the picture."""
    h, high = [], 1080 * R["size"][1] / R["size"][0]

    def record(kind, t, content, suggestion):
        h.append({"kind": kind, "t": round(t, 2), "line": _line_at(R, t), "content": content, "suggestion": suggestion})
    for f in L["screen"]:
        if not (p := f.get("painted")):
            continue
        t, T = f["t"], p["texts"]
        for x in T:
            a, b, c, d = x["box"]
            if min(a, b) < -4 or c > 1084 or d > high + 4:
                record("teks_keluar", t, f'tulisan modul {x["module"]} terpotong tepi layar', f'"{x["text"]}" ada di x {a}..{c}, y {b}..{d}; layar 1080 x {high:.0f}. Kecilkan, pecah jadi dua baris, atau geser')
            elif x["size"] and x["size"] < 30:
                record("teks_kecil", t, f'tulisan modul {x["module"]} terlalu kecil', f'"{x["text"]}" {x["size"]} piksel; paling kecil 44')
        for i, x in enumerate(T):
            for y in T[i + 1:]:
                a, b = x["box"], y["box"]
                w, v = min(a[2], b[2]) - max(a[0], b[0]), min(a[3], b[3]) - max(a[1], b[1])
                area = lambda q: max(1, (q[2] - q[0]) * (q[3] - q[1]))  # noqa: E731
                if x["text"] != y["text"] and w > 0 and v > 0 and w * v > 0.25 * min(area(a), area(b)):
                    record("teks_bertumpuk", t, f'tulisan modul {x["module"]} saling menimpa', f'"{x["text"]}" (x {a[0]}..{a[2]}, y {a[1]}..{a[3]}) menimpa "{y["text"]}" (x {b[0]}..{b[2]}, y {b[1]}..{b[3]}). Ukur dengan measureText sebelum menaruh')
        u = p["used"]
        if u and not f["characters"] and (u[3] - u[1] < 0.45 or u[2] - u[0] < 0.45):
            record("layar_kosong", t, "gambar modul hanya mengisi sebagian kecil layar", f"terpakai x {u[0]:.0%}..{u[2]:.0%}, y {u[1]:.0%}..{u[3]:.0%}. Perbesar atau sebar, kecuali kosongnya disengaja")
    minimum = {"teks_keluar": 0.6, "teks_bertumpuk": 0.5, "teks_kecil": 1.0, "layar_kosong": 3.0}  # words may fly in and out
    return [x for x in _merge(h) if x["until"] - x["t"] >= minimum[x["kind"]] - 1e-6]


def _merge(h: list[dict], gap=0.5) -> list[dict]:
    """Identical findings close together become one span."""
    result = []
    for x in h:
        q = next((q for q in reversed(result) if q["kind"] == x["kind"] and q["content"] == x["content"] and x["t"] - q["until"] <= gap), None)
        if q:
            q["until"] = x["t"]
        else:
            result.append({**x, "until": x["t"]})
    return result


def check_rhythm(R: dict) -> list[dict]:
    h = []
    for r in R["rooms"]:
        K = r["camera"]
        used = {}
        for k in K:
            if k["shot"] not in ("wide", "prop", "free"):
                used.setdefault((k["shot"], str(k.get("who"))), []).append(k)
        for (b, _), shots in used.items():
            if len(shots) > max(3, 0.34 * len(K)):
                n = "_".join([b, *([shots[0]["who"]] if isinstance(shots[0]["who"], str) else shots[0]["who"])])
                h.append({"kind": "bidikan_berulang", "t": shots[3]["t"], "until": shots[-1]["t"], "line": _line_at(R, shots[3]["t"] + 0.2), "content": f"{n} dipakai {len(shots)} kali di adegan ini", "suggestion": "selingi dengan dekat, sangat_dekat, bahu, dua, atau benda supaya tidak bolak-balik"})
        for a, b in zip(K, K[1:] + [{"t": r["until"], "motion": ""}]):
            if b["t"] - a["t"] < 0.35:
                h.append({"kind": "potongan_kilat", "t": a["t"], "until": b["t"], "line": _line_at(R, a["t"]), "content": f"bidikan hanya {b['t'] - a['t']:.2f} detik", "suggestion": "gabungkan dengan bidikan sebelumnya"})
            busy = any(a["t"] <= e["t"] < b["t"] and e["do"] not in ("look", "_listen") for x in r["characters"] for e in x["events"])
            if b["t"] - a["t"] > 7.5 and not busy and not r.get("modules"):
                h.append({"kind": "bidikan_mati", "t": a["t"], "until": b["t"], "line": _line_at(R, a["t"] + 0.2), "content": f"{b['t'] - a['t']:.1f} detik satu bidikan tanpa aksi", "suggestion": "tambah reaksi atau potong ke lawan bicara"})
    return h


def video(R: dict, f: Path) -> list[dict]:
    """From the MP4: blank frames, frozen picture, audio length, loudness."""
    from .sound import measure
    h = []
    p = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-vf", f"fps=5,scale={TILE}:160,format=gray", "-f", "rawvideo", "-"], capture_output=True)
    g = np.frombuffer(p.stdout, np.uint8).reshape(-1, 160, TILE).astype(float)
    if not len(g):
        return [{"kind": "video_rusak", "t": 0, "content": "video tidak bisa dibaca", "suggestion": "render ulang"}]
    for i in np.flatnonzero(g.std((1, 2)) < 4):
        h.append({"kind": "frame_kosong", "t": i / 5, "line": _line_at(R, i / 5), "content": "gambar hampir satu warna", "suggestion": "periksa kamera pada waktu ini"})
    still = np.abs(np.diff(g, axis=0)).mean((1, 2)) < 0.004
    n = 0
    for i, d in enumerate([*still, False]):
        n = n + 1 if d else 0
        if n == 8:
            h.append({"kind": "gambar_macet", "t": (i - 7) / 5, "line": _line_at(R, i / 5), "content": "gambar tidak berubah lebih dari 1,5 detik", "suggestion": "render ulang; tokoh seharusnya selalu bernapas"})
    d = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type,duration", "-of", "json", str(f)], capture_output=True, text=True).stdout)["streams"]
    durations = {s["codec_type"]: float(s.get("duration", 0)) for s in d}
    if "audio" not in durations:
        h.append({"kind": "tanpa_suara", "t": 0, "content": "video tidak punya suara", "suggestion": "jalankan suara lalu render ulang"})
    else:
        if abs(durations["audio"] - durations["video"]) > 0.15:
            h.append({"kind": "panjang_beda", "t": 0, "content": f"gambar {durations['video']:.2f} detik, suara {durations['audio']:.2f} detik", "suggestion": "render ulang tanpa --from dan --to"})
        u = measure(f)
        if abs(u["lufs"] + 14) > 1.2 or u["peak_db"] > -0.3:
            h.append({"kind": "kenyaringan", "t": 0, "content": f"{u['lufs']} LUFS, puncak {u['peak_db']} dB; target -14 dan di bawah -0,3", "suggestion": "render ulang sekali; bila tetap ada, lanjutkan dan sebutkan ke pemilik"})
    return _merge([{"line": None, **x} for x in h])


def check_reach(R: dict, L: dict) -> list[dict]:
    """Props taken or handed over from an implausible distance."""
    h = []
    for g in L.get("error") or []:
        m = re.search(r"(\S+: .*terlalu jauh .*) pada detik (-?[\d.]+)", g)
        if m:
            t = float(m[2])
            h.append({"kind": "benda_terlalu_jauh", "t": t, "until": t, "line": _line_at(R, t), "content": m[1], "suggestion": "tambahkan aksi jalan yang tertulis di atas pada baris sebelumnya; mesin mencari sendiri tempat berdirinya. Jangan menghapus aksi yang dibutuhkan cerita"})
    for r in R["rooms"]:
        for x in r["characters"]:
            for e in x["events"]:
                if e["do"] != "give":
                    continue
                f = min((f for f in L["screen"] if r["start"] <= f["t"] < r["until"]), key=lambda f: abs(f["t"] - e["t"]), default=None)
                if f and {x["name"], e["to"]} <= set(f["characters"]):
                    a, b = f["characters"][x["name"]]["position"], f["characters"][e["to"]]["position"]
                    j = float(np.hypot(a[0] - b[0], a[2] - b[2]))
                    visible = min((q for q in L["screen"] if r["start"] <= q["t"] < r["until"]), key=lambda q: abs(q["t"] - e["t"] - 0.35))["characters"][x["name"]]["hand"]
                    if not any(0.02 < hx < 0.98 and hy < 0.9 for hx, hy in visible):
                        h.append({"kind": "serah_tak_terlihat", "t": e["t"], "until": e["t"], "line": _line_at(R, e["t"]), "content": f"{x['name']} menyerahkan {e['prop']} di luar gambar", "suggestion": f"pakai two_{x['name']}_{e['to']} atau medium di baris ini"})
                    if j > 1.2:
                        h.append({"kind": "beri_terlalu_jauh", "t": e["t"], "until": e["t"], "line": _line_at(R, e["t"]), "content": f"{x['name']} menyerahkan {e['prop']} ke {e['to']} dari jarak {j:.1f} m", "suggestion": "suruh salah satu jalan ke yang lain di baris sebelumnya"})
    return h


def check(id_: str) -> dict:
    R, d = load(id_, "plan.json"), folder(id_)
    node(d, "--report", "--every", "0.1")
    L = json.loads((d / "report.json").read_text("utf8"))
    h = check_layout(R, L) + check_painted(R, L) + check_reach(R, L) + check_rhythm(R)
    f = next((d / n for n in ("final.mp4", "draft.mp4") if (d / n).is_file()), None)
    if f:
        h += video(R, f)
    h.sort(key=lambda x: x["t"])
    (d / "findings.json").write_text(json.dumps(h, ensure_ascii=False, indent=1), "utf8")
    return {"findings": h[:12], "count": len(h), "video": f.name if f else "belum dirender; hanya tata letak yang diperiksa", "notes": "Bersih di sini berarti tidak ada cacat teknis yang terukur, bukan berarti videonya bagus."}
