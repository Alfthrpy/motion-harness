"""Story notes (SPEC-008): repeating patterns and important lines without a reaction. Notes only, never blocking."""
import json
from collections import Counter

from .environment import ROOT
from .voice.timing import plain


def _traits(A: dict) -> dict:
    b = [x for s in A["scenes"] for x in s["lines"]]
    words = [x["text"] for x in b if x.get("text")]
    return {"opener": tuple(plain(w) for w in (words[0].split()[:4] if words else [])), "finish": tuple(plain(w) for w in (words[-1].split()[-3:] if words else [])),
            "camera": tuple(_kind(x.get("camera")) for x in b[:6]), "characters": tuple(sorted(str(t) for t in A.get("characters") or [])), "set": tuple(s.get("set") or A.get("set") for s in A["scenes"])}


def _kind(k):
    k = k.get("shot") if isinstance(k, dict) else k
    return next((x for x in ("extreme_close", "close", "medium", "full", "two", "shoulder", "wide", "prop") if str(k or "").startswith(x)), "bawaan")


def notes(A: dict) -> list[str]:
    A = {**A, "characters": A.get("characters") or []}
    if not A["characters"]:
        return []  # these notes are about people talking; other forms have their own rhythm
    c, B = [], [(f"scenes[{i}].lines[{j}]", b) for i, s in enumerate(A["scenes"]) for j, b in enumerate(s["lines"])]
    K = [_kind(b.get("camera")) for _, b in B]
    n, top = Counter(K).most_common(1)[0][::-1]
    if len(K) >= 6 and n / len(K) > 0.7 and top != "bawaan":
        c.append(f"{n} dari {len(K)} baris memakai bidikan {top}. Ganti ukuran saat emosinya berubah")
    run_length = 1
    for (_, a), (where, b) in zip(B, B[1:]):
        run_length = run_length + 1 if a.get("text") and b.get("text") and not b.get("actions") and not a.get("actions") else 1
        if run_length == 4:
            c.append(f"{where}: empat baris bicara berturut-turut tanpa aksi. Beri tokoh kesibukan atau reaksi")
    people = len(A["characters"])
    for i, (where, b) in enumerate(B):
        if b.get("stress") and people > 1:
            reacted = any(a.get("who", b.get("character")) != b.get("character") for a in b.get("actions") or []) or (i + 1 < len(B) and (B[i + 1][1].get("character") != b.get("character")))
            if not reacted:
                c.append(f"{where}: baris penting tanpa reaksi lawan. Tambah aksi tokoh lain sesudah_kata, atau baris diam untuk reaksinya")
    if len(B) > 4 and not any("pause" in b for _, b in B):
        c.append("tidak ada jeda tanpa kata. Satu reaksi diam sebelum punchline biasanya membuatnya lebih terasa")
    text = [b["text"] for _, b in B if b.get("text")]
    long_lines = [t for t in text if len(t.split()) > 18]
    if long_lines:
        c.append(f"{len(long_lines)} baris lebih dari 18 kata, misalnya \"{long_lines[0][:50]}...\". Pecah supaya mudah diikuti")
    mine = _traits(A)
    for f in sorted((ROOT / "video").glob("*/direction.json")):
        if f.parent.name == A.get("id") or f.parent.name.startswith("uji-"):
            continue
        try:
            theirs = _traits(json.loads(f.read_text("utf8")))
        except (ValueError, KeyError, IndexError):
            continue
        same = [k for k in ("opener", "finish") if mine[k] and mine[k] == theirs[k]] + (["urutan kamera"] if len(mine["camera"]) >= 5 and mine["camera"] == theirs["camera"] else []) + (["tokoh dan set"] if mine["characters"] == theirs["characters"] and mine["set"] == theirs["set"] else [])
        if same:
            c.append(f"sama dengan video {f.parent.name}: {', '.join(same)}")
    return c[:8]
