"""Story notes (SPEC-008): repeating patterns and important lines without a reaction. Notes only, never blocking."""
import json
import re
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


DEEDS = {"walk", "take", "put", "give", "eat", "sit", "stand", "lie", "jump", "type", "raise_hands", "point", "facepalm", "startle", "tremble", "hold"}
PROMISED = re.compile(r"\b(?:saya|aku|gue|gua|ibu|bapak|mbah)\s+(pegang|ambil\w*|taruh|duduk|pulang|pergi|buka|kasih|bawa\w*|bayar|makan)\b", re.I)

LESSON = re.compile(r"\byang penting (?:kita|itu|jujur|ikhlas|rukun)|\bsama-sama salah\b|\bkita (?:berdua|semua) (?:yang )?salah\b|\bpelajaran(?:nya)? (?:buat|untuk|hari)|\b(?:jadi|akhirnya) (?:aku|saya|kita) (?:sadar|mengerti|paham)\b|\bkejujuran (?:itu|lebih)|\bhadapi (?:\w+ )?bersama\b", re.I)


def acting(A: dict, B: list) -> list[str]:
    """People who only stand and talk, or who feel one thing from beginning to end."""
    c, spoken = [], [(w, b) for w, b in B if b.get("text")]
    deeds = sum(isinstance(a.get("do"), dict) or a.get("do") in DEEDS for _, b in B for a in b.get("actions") or [])
    if len(spoken) >= 6 and deeds < len(spoken) / 3:
        c.append(f"hanya {deeds} perbuatan untuk {len(spoken)} kalimat: tokohnya lebih banyak berdiri dan bicara. Ubah sebagian kalimat jadi perbuatan dengan benda atau tempat (mengambil, menyembunyikan, mendekat, berpaling, duduk)")
    for name in dict.fromkeys(b.get("character") for _, b in spoken):
        felt = [b["emotion"] for _, b in spoken if b.get("character") == name and b.get("emotion")]
        if len(felt) >= 4 and (top := Counter(felt).most_common(1)[0])[1] / len(felt) > 0.6:
            c.append(f"{name} {top[0]} di {top[1]} dari {len(felt)} kalimatnya. Emosinya harus berubah saat keadaannya berubah")
    used = Counter((a.get("who", b.get("character")), a["do"]) for _, b in B for a in b.get("actions") or [] if isinstance(a.get("do"), str) and a["do"] not in ("walk", "take", "put", "give", "emotion", "look", "glance", "face"))
    for (name, deed), n in used.most_common(1):
        if n > 2:
            c.append(f"{name} melakukan {deed} {n} kali. Ganti sebagian dengan gerak lain supaya tidak terasa diulang")
    for i, (where, b) in enumerate(B):
        m = PROMISED.search(b.get("text") or "")
        if m and not any(a.get("who", x.get("character")) == b.get("character") and (isinstance(a.get("do"), dict) or a.get("do") in DEEDS) for _, x in B[i:i + 2] for a in x.get("actions") or []):
            c.append(f'{where}: {b.get("character")} berkata "{m[0]}" tetapi tidak melakukannya. Beri aksinya di baris ini atau sesudahnya')
    return c[:5]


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
    c += acting(A, B)
    for where, b in B[-5:]:
        if m := LESSON.search(b.get("text") or ""):
            c.append(f'{where}: "{m[0]}" mengucapkan pelajaran ceritanya. Ganti dengan kejadian atau buang; penonton sudah melihatnya')
    people = len(A["characters"])
    for i, (where, b) in enumerate(B):
        if b.get("stress") and people > 1:
            reacted = any(a.get("who", b.get("character")) != b.get("character") for a in b.get("actions") or []) or (i + 1 < len(B) and (B[i + 1][1].get("character") != b.get("character")))
            if not reacted:
                c.append(f"{where}: baris penting tanpa reaksi lawan. Tambah aksi tokoh lain dengan after_word, atau baris diam untuk reaksinya")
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
    return c[:9]
