"""Catatan cerita (SPEC-008): pola yang berulang dan baris penting tanpa reaksi. Hanya catatan, tidak memblokir."""
import json
from collections import Counter

from .environment import AKAR
from .voice.timing import polos


def _ciri(A: dict) -> dict:
    b = [x for s in A["adegan"] for x in s["baris"]]
    kata = [x["teks"] for x in b if x.get("teks")]
    return {"pembuka": tuple(polos(w) for w in (kata[0].split()[:4] if kata else [])), "akhir": tuple(polos(w) for w in (kata[-1].split()[-3:] if kata else [])),
            "kamera": tuple(_jenis(x.get("kamera")) for x in b[:6]), "tokoh": tuple(sorted(str(t) for t in A["tokoh"])), "set": tuple(s.get("set") or A.get("set") for s in A["adegan"])}


def _jenis(k):
    k = k.get("bidik") if isinstance(k, dict) else k
    return next((x for x in ("sangat_dekat", "dekat", "sedang", "penuh", "dua", "bahu", "lebar", "benda") if str(k or "").startswith(x)), "bawaan")


def catatan(A: dict) -> list[str]:
    c, B = [], [(f"adegan[{i}].baris[{j}]", b) for i, s in enumerate(A["adegan"]) for j, b in enumerate(s["baris"])]
    K = [_jenis(b.get("kamera")) for _, b in B]
    n, atas = Counter(K).most_common(1)[0][::-1]
    if len(K) >= 6 and n / len(K) > 0.7 and atas != "bawaan":
        c.append(f"{n} dari {len(K)} baris memakai bidikan {atas}. Ganti ukuran saat emosinya berubah")
    beruntun = 1
    for (_, a), (di, b) in zip(B, B[1:]):
        beruntun = beruntun + 1 if a.get("teks") and b.get("teks") and not b.get("aksi") and not a.get("aksi") else 1
        if beruntun == 4:
            c.append(f"{di}: empat baris bicara berturut-turut tanpa aksi. Beri tokoh kesibukan atau reaksi")
    orang = len(A["tokoh"])
    for i, (di, b) in enumerate(B):
        if b.get("tekan") and orang > 1:
            balas = any(a.get("siapa", b.get("tokoh")) != b.get("tokoh") for a in b.get("aksi") or []) or (i + 1 < len(B) and (B[i + 1][1].get("tokoh") != b.get("tokoh")))
            if not balas:
                c.append(f"{di}: baris penting tanpa reaksi lawan. Tambah aksi tokoh lain sesudah_kata, atau baris diam untuk reaksinya")
    if len(B) > 4 and not any("diam" in b for _, b in B):
        c.append("tidak ada jeda tanpa kata. Satu reaksi diam sebelum punchline biasanya membuatnya lebih terasa")
    teks = [b["teks"] for _, b in B if b.get("teks")]
    panjang = [t for t in teks if len(t.split()) > 18]
    if panjang:
        c.append(f"{len(panjang)} baris lebih dari 18 kata, misalnya \"{panjang[0][:50]}...\". Pecah supaya mudah diikuti")
    saya = _ciri(A)
    for f in sorted((AKAR / "video").glob("*/arahan.json")):
        if f.parent.name == A.get("id") or f.parent.name.startswith("uji-"):
            continue
        try:
            dia = _ciri(json.loads(f.read_text("utf8")))
        except (ValueError, KeyError, IndexError):
            continue
        sama = [k for k in ("pembuka", "akhir") if saya[k] and saya[k] == dia[k]] + (["urutan kamera"] if len(saya["kamera"]) >= 5 and saya["kamera"] == dia["kamera"] else []) + (["tokoh dan set"] if saya["tokoh"] == dia["tokoh"] and saya["set"] == dia["set"] else [])
        if sama:
            c.append(f"sama dengan video {f.parent.name}: {', '.join(sama)}")
    return c[:8]
