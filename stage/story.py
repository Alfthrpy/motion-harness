"""Story notes (SPEC-008): repeating patterns and important lines without a reaction. Notes only, never blocking."""
import json
from collections import Counter

from .environment import ROOT
from .voice.timing import plain


def _traits(A: dict) -> dict:
    b = [x for s in A["adegan"] for x in s["baris"]]
    words = [x["teks"] for x in b if x.get("teks")]
    return {"pembuka": tuple(plain(w) for w in (words[0].split()[:4] if words else [])), "akhir": tuple(plain(w) for w in (words[-1].split()[-3:] if words else [])),
            "kamera": tuple(_kind(x.get("kamera")) for x in b[:6]), "tokoh": tuple(sorted(str(t) for t in A["tokoh"])), "set": tuple(s.get("set") or A.get("set") for s in A["adegan"])}


def _kind(k):
    k = k.get("bidik") if isinstance(k, dict) else k
    return next((x for x in ("sangat_dekat", "dekat", "sedang", "penuh", "dua", "bahu", "lebar", "benda") if str(k or "").startswith(x)), "bawaan")


def notes(A: dict) -> list[str]:
    c, B = [], [(f"adegan[{i}].baris[{j}]", b) for i, s in enumerate(A["adegan"]) for j, b in enumerate(s["baris"])]
    K = [_kind(b.get("kamera")) for _, b in B]
    n, top = Counter(K).most_common(1)[0][::-1]
    if len(K) >= 6 and n / len(K) > 0.7 and top != "bawaan":
        c.append(f"{n} dari {len(K)} baris memakai bidikan {top}. Ganti ukuran saat emosinya berubah")
    run_length = 1
    for (_, a), (where, b) in zip(B, B[1:]):
        run_length = run_length + 1 if a.get("teks") and b.get("teks") and not b.get("aksi") and not a.get("aksi") else 1
        if run_length == 4:
            c.append(f"{where}: empat baris bicara berturut-turut tanpa aksi. Beri tokoh kesibukan atau reaksi")
    people = len(A["tokoh"])
    for i, (where, b) in enumerate(B):
        if b.get("tekan") and people > 1:
            reacted = any(a.get("siapa", b.get("tokoh")) != b.get("tokoh") for a in b.get("aksi") or []) or (i + 1 < len(B) and (B[i + 1][1].get("tokoh") != b.get("tokoh")))
            if not reacted:
                c.append(f"{where}: baris penting tanpa reaksi lawan. Tambah aksi tokoh lain sesudah_kata, atau baris diam untuk reaksinya")
    if len(B) > 4 and not any("diam" in b for _, b in B):
        c.append("tidak ada jeda tanpa kata. Satu reaksi diam sebelum punchline biasanya membuatnya lebih terasa")
    text = [b["teks"] for _, b in B if b.get("teks")]
    long_lines = [t for t in text if len(t.split()) > 18]
    if long_lines:
        c.append(f"{len(long_lines)} baris lebih dari 18 kata, misalnya \"{long_lines[0][:50]}...\". Pecah supaya mudah diikuti")
    mine = _traits(A)
    for f in sorted((ROOT / "video").glob("*/arahan.json")):
        if f.parent.name == A.get("id") or f.parent.name.startswith("uji-"):
            continue
        try:
            theirs = _traits(json.loads(f.read_text("utf8")))
        except (ValueError, KeyError, IndexError):
            continue
        same = [k for k in ("pembuka", "akhir") if mine[k] and mine[k] == theirs[k]] + (["urutan kamera"] if len(mine["kamera"]) >= 5 and mine["kamera"] == theirs["kamera"] else []) + (["tokoh dan set"] if mine["tokoh"] == theirs["tokoh"] and mine["set"] == theirs["set"] else [])
        if same:
            c.append(f"sama dengan video {f.parent.name}: {', '.join(same)}")
    return c[:8]
