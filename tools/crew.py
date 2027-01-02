"""Kru model murah: tiap peran mengerjakan satu hal, hasilnya disimpan, dan juri boleh menolak (SPEC-009).

  python tools/crew.py <id> [--brief "..."] [--seconds 60] [--model ember] [--limit 30000] [--mode draft]
Urutan: penulis (banyak draf, empat resep alur) <-> juri -> penata posisi -> pengarah akting -> juru kamera <-> pemeriksa -> penonton (melihat gambar) -> render.
Keadaan di video/<id>/crew.json; diulang dengan id sama, lanjut dari tahap terakhir. Jejak di docs/research/model-trials/crew-<id>.jsonl.
"""
import argparse
import base64
import io
import json
import re
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from random import Random

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from tools.model_trial import D, ask_model, extract_json  # noqa: E402
from stage import quality, tools, video  # noqa: E402
from stage.direction import DirectionError, _dialogue, _set_points, check, fill_from_script, library  # noqa: E402
from stage.environment import ROOT  # noqa: E402

REFERENCE = "episode-tiga"  # naskah yang dinilai lucu oleh pemilik; patokan juri dan contoh gaya
STAGING = ("walk", "sit", "stand", "take", "put", "give", "eat")
SCORES = ("funny", "makes_sense", "forward", "clear", "finish")
PASS_MIN, PASS_GAP = 6.0, 0.8  # tiap nilai minimal 6, rata-rata paling jauh 0,8 di bawah naskah patokan
OWNER = {**dict.fromkeys(("terlalu_rapat", "kepala_bertabrakan", "benda_terlalu_jauh", "beri_terlalu_jauh", "pembicara_tidak_ada"), "staging"),
         **dict.fromkeys(("wajah_terpotong", "wajah_membelakangi", "subtitle_di_wajah", "wajah_tertutup", "wajah_kecil", "pembicara_membelakangi", "depan_penuh", "bidikan_berulang", "bidikan_mati", "potongan_kilat", "serah_tak_terlihat"), "camera")}

RECIPES = {
    "trik dibalik": """1. A punya keinginan kecil yang agak memalukan dan memilih satu TRIK yang bisa ditiru (pura-pura sakit, akrab, lupa, tidak dengar, orang baru, dan semacamnya).
2. Trik itu berhasil dua kali dengan cara berbeda, karena A memelintir ucapan B.
3. B sadar tanpa mengatakannya, lalu memasang UMPAN: sesuatu yang A inginkan hanya bisa didapat bila triknya dilepas. A melepasnya sendiri karena tidak tahan.
4. Umpannya ditutup. A rugi.
5. A meminta satu hal yang wajar. B memakai TRIK YANG SAMA dengan kalimat A sendiri.""",
    "salah paham": """1. A dan B membicarakan dua hal berbeda yang kata-katanya mirip. Penonton tahu dalam dua kalimat pertama; mereka tidak.
2. Tiga jawaban berikutnya masuk akal untuk KEDUA arti, dan tiap jawaban membuat B makin kaget atau makin tersinggung.
3. B bertindak berdasarkan arti yang salah, dan tindakan itu merugikan A secara nyata.
4. Salah pahamnya terbuka lewat satu kata biasa, bukan lewat penjelasan panjang.
5. Orang yang tadi paling yakin ternyata masih salah paham satu hal lagi, dan itu kalimat penutupnya.""",
    "bohong berdua": """1. A terlanjur berbohong kecil kepada C. B yang kebetulan ada di situ terpaksa ikut membela.
2. B membela terlalu semangat, sehingga bohongnya membesar dan A sekarang harus membuktikannya.
3. A membuktikan dengan cara yang konyol tetapi hampir berhasil.
4. C ternyata menawarkan sesuatu yang hanya berlaku kalau bohongnya TIDAK benar. A dan B berebut mengaku.
5. C menutup dengan akibat yang adil untuk keduanya, memakai kata yang tadi dipakai B untuk membela.""",
    "termakan omongan": """1. A memberi aturan atau nasihat dengan bangga kepada B.
2. B memakainya dengan sungguh-sungguh pada hal yang merugikan A. A mencari pengecualian.
3. B memakai pengecualian itu juga, dan kerugian A bertambah.
4. A terpaksa melawan aturannya sendiri di depan B, dan pura-pura itu masih aturan yang sama.
5. B mengajarkan aturan itu kembali kepada A tepat saat A paling tidak mau mendengarnya.""",
}
WRITE = """Kamu penulis sitkom. Tulis naskah kartun {seconds} detik yang benar-benar lucu, {low} sampai {high} kata dialog.

Orang bicara seperti orang Indonesia ngobrol: pendek, saling menyambar, kadang salah paham. Setiap giliran mengubah keadaan; kalau dua kalimat isinya sama, buang satu. Jangan menjelaskan leluconnya. Kalimat terakhir tidak boleh sudah terucap sebelumnya.

Contoh naskah yang lucu (tiru iramanya, JANGAN ceritanya, tokohnya, atau leluconnya):
---
{example}
---

Aturan panggung:
- Hanya tokoh yang terdaftar di TOKOH. Yang datang belakangan ditulis (NAMA masuk), yang pergi (NAMA pergi). Yang bicara harus sedang ada di tempat itu.
- Benda yang bisa dipegang hanya: {props}. Tanpa telepon dan tulisan di layar.
- Satu tempat, satu masalah, 2 atau 3 orang. Semua orang yang muncul wajib terdaftar. Tiap orang punya alasan yang wajar; tidak ada yang mendadak bodoh demi lelucon.
- Sudah pernah dibuat, jangan mirip: {done}
- Keterangan gerak di baris sendiri dalam kurung, singkat, 4 sampai 7 buah. Jangan menaruh kurung di dalam baris dialog.

Tokoh yang tersedia:
{cast}
Tempat yang tersedia:
{places}

Jawab persis dengan bentuk ini, tanpa markdown:
JUDUL - ...
SET - id@versi, morning|evening|night
TOKOH - id@versi, id@versi
NASKAH
(keterangan)
NAMA: kalimat
NAMA ditulis seperti id tanpa versi dengan huruf besar, misalnya BU_SARI."""
JUDGE = """Kamu penonton yang mudah bosan dan kritikus komedi yang jujur. Ada dua naskah kartun pendek, A dan B, yang hanya didengar sekali. Nilai masing-masing 0 sampai 10:
- "funny": bikin tertawa, bukan sekadar niat lucu
- "makes_sense": tiap orang bertindak seperti orang sungguhan yang punya alasan
- "forward": tiap giliran mengubah keadaan, tidak mengulang debat yang sama
- "clear": sekali dengar langsung tahu siapa mau apa dan kenapa
- "finish": kalimat penutupnya mengejutkan tetapi pas, dan belum bocor di tengah
Lalu untuk tiap naskah tulis "problems": paling banyak 4, yang paling merusak dulu, dengan kutipan persis.
Jawab hanya JSON: {"A": {"funny": 0, "makes_sense": 0, "forward": 0, "clear": 0, "finish": 0, "problems": [{"quote": "...", "why": "..."}]}, "B": {...}}"""
REVISE = """Penonton yang tidak tahu niatmu memberi nilai {scores} dan keluhan ini:
{problems}

Perbaiki seperti penyunting, bukan penulis baru: pertahankan kalimat yang tidak dikeluhkan, lalu {how}. Tidak boleh ada dua giliran yang isinya sama. Jangan menambal dengan kalimat penjelasan. Kirim ulang semuanya dengan bentuk yang sama."""
HOWS = ("buang semua giliran yang mengulang dan ganti dengan kejadian baru yang mengubah keadaan", "ganti bagian yang tidak wajar sehingga tiap orang punya alasan yang masuk akal, dan tulis kalimat penutup baru yang lebih mengejutkan")

STAGE = """Kamu penata posisi panggung. Tugasmu HANYA: siapa mulai di mana, kapan berpindah, dan benda apa dipegang siapa. Emosi, gerak tangan, dan kamera dikerjakan orang lain.

Set {place}. Titik (meter; x ke kanan penonton, z ke arah penonton):
{points}
Jarak antartitik berdiri dan duduk: {distances}

Aturan:
- Orang yang mengobrol berjarak 0,9 sampai 1,8 meter. Di bawah 0,8 kepala mereka bertumpuk. Jangan semua orang berderet lurus ke belakang; beri beda x.
- Dua orang tidak boleh di titik yang sama, termasuk sebagai tujuan jalan.
- Yang belum datang mulai di "outside", lalu masuk dengan walk ke sebuah titik atau ke tokoh lain. Yang pergi: walk ke "outside".
- Semua keterangan dalam naskah harus terjadi: yang masuk benar-benar masuk, yang diberi benar-benar diberi. Jangan menambah perpindahan yang tidak perlu; 1 sampai 4 kali jalan cukup.
- Jalan butuh waktu sekitar 1,3 detik per meter. Taruh di baris keterangan dengan "pause" yang cukup, atau di baris dialog.
- Beberapa aksi satu orang di baris yang sama dimainkan bergantian menurut urutannya.
- Jangan menyuruh orang di belakang meja atau di kursi bila ia harus berpindah atau bersalaman; perabot akan menutupi wajahnya.
- `take` dulu baru `give` atau `put`. Meraih paling jauh 0,9 m; kalau jauh, walk dulu ke benda atau meja itu di baris sebelumnya. `give` hanya kepada orang dalam 1,2 m; kalau jauh, walk dulu ke orangnya. Satu orang memegang satu benda.
- Benda hanya bila cerita membutuhkannya. Tulis "at" titik taruh, atau "held_by" seorang tokoh sejak awal. Jenis: {props}.
- Aksi yang boleh: {actions}. Waktu aksi di baris dialog boleh diberi "on_word" atau "after_word" (satu kata persis dari kalimatnya), atau "delay" detik.

Jawab hanya JSON:
{{"intent": "siapa mau apa", "positions": {{"raka": "titik atau luar"}}, "props": {{"kopi": {{"kind": "gelas", "at": "on_table"}}}}, "lines": {{"0": {{"pause": 1.6, "actions": [{{"who": "raka", "do": "walk", "to": "middle"}}]}}}}}}
"lines" hanya berisi nomor yang punya aksi posisi atau diam. "pause" hanya untuk baris keterangan, 0.6 sampai 3.5 detik; yang tidak ditulis menjadi 1 detik."""
ACT = """Kamu pengarah akting untuk kartun komedi. Posisi orang dan benda sudah ditetapkan; kamera dikerjakan orang lain. Tugasmu: perasaan, gerak tubuh, tekanan kata, jeda, musik, dan bunyi.

- Reaksi lebih lucu daripada kalimat. Minimal separuh baris dialog memberi reaksi kepada orang yang MENDENGAR: aksi dengan "who" pendengar dan "after_word" yang mengejutkannya, misalnya emotion, glance, shake_head, startle, scratch_head.
- Emosi berubah mengikuti cerita. Jangan satu emosi dipakai terus. Yang berbohong terlihat gugup di saat yang salah.
- Pilih gerak besar untuk 3 sampai 5 momen penting saja (startle, facepalm, hands_on_hips, fold_arms, shrug, point, think, raise_hands). Gerak yang sama paling banyak tiga kali. Ucapan biasa tidak perlu aksi; tangan pembicara, anggukan kecil, dan saling menoleh sudah otomatis.
- Baris keterangan tanpa kata adalah tempat reaksi wajah. Isi dengan emosi baru atau glance.
- Sebelum kalimat paling lucu: "music": [{{"do": "stop"}}] di satu baris saja, lalu "in" di baris sesudahnya.
- "gap" 0.5 sampai 1.0 detik setelah kalimat yang butuh dicerna; kalimat yang saling menyambar memakai "gap" 0.05 sampai 0.15.

Aksi: {actions}
Gerak tambahan: {moves}
Emosi: {emotions}
Musik adegan: {music}. Bunyi: {sounds}.

Jawab hanya JSON:
{{"music": "funny", "emotion": {{"raka": "nervous"}}, "lines": {{"1": {{"emotion": "happy", "tempo": "normal", "stress": ["kata"], "gap": 0.3, "actions": [{{"who": "bu_sari", "do": "emotion", "become": "suspicious", "after_word": "besok"}}], "sounds": [{{"name": "plop", "on_word": "..."}}]}}}}}}
"emotion", "tempo" (slow, normal, fast), "stress", dan "gap" hanya untuk baris dialog dan milik pembicaranya. Di baris keterangan, ubah wajah lewat aksi emotion dengan "who". on_word dan after_word harus kata yang persis ada di kalimat baris itu; di baris keterangan pakai "delay"."""
SHOOT = """Kamu juru kamera kartun vertikal 9:16. Posisi dan akting sudah ditetapkan. Tugasmu: satu bidikan untuk tiap baris.

- Baris 0: "wide" atau "two_a_b" supaya tempat dan jaraknya terbaca, paling lama 2 detik.
- Orang yang bicara biasanya "medium_x" atau "close_x". "extreme_close_x" satu atau dua kali saja, di momen terpenting.
- Baris reaksi tanpa kata: "close_x" pada orang yang BEREAKSI.
- Orang berjalan atau masuk: "full_x" atau "wide". Benda berpindah tangan: "two_a_b" atau "medium_x". "close" memotong tangan.
- "two_a_b" hanya bila keduanya berdekatan. "shoulder_a_b" = dari belakang a melihat b, bagus untuk debat.
- Ukuran berubah saat emosi berubah. Satu bidikan paling banyak tiga kali; jangan bolak-balik dua bidikan yang sama.
- "camera_move": "push_in" mendekat pelan untuk satu momen penting; selain itu kosongkan.
- x, a, b hanya orang yang sedang ada di tempat pada baris itu.

Jawab hanya JSON: {{"lines": {{"0": {{"camera": "wide"}}, "1": {{"camera": "medium_raka", "camera_move": "push_in"}}}}}} untuk SEMUA baris 0 sampai {last}."""
WATCH = """Kamu penonton teliti. Ini potongan gambar berurutan dari satu video kartun; angka kuning adalah nomor baris naskah. Gaya gambarnya sudah ditetapkan, jangan dikomentari. Cari yang membuat adegan terlihat salah atau membosankan:
- staging: orang berdempetan atau saling menutupi, berdiri di tempat aneh, benda tidak terlihat padahal dipegang, orang yang seharusnya datang tidak ada
- acting: wajah tidak cocok dengan kalimatnya, pendengar tidak bereaksi pada kalimat yang mengejutkan
- camera: wajah pembicara tidak terlihat atau terlalu kecil, bidikan yang itu-itu saja, perabot menutupi gambar
Hanya yang benar-benar terlihat di gambar, paling banyak 6, yang paling mengganggu dulu. Jawab hanya JSON: {"problems": [{"line": 0, "role": "staging", "what": "...", "suggestion": "..."}]}"""


def cards() -> dict[str, dict]:
    """Satu kartu per orang: versi terbaru saja, supaya model tidak memilih desain lama."""
    best = {}
    for i, c in tools.search("characters")["characters"].items():
        base, _, v = i.partition("@")
        k = base.split("_")[0] if base.startswith("ayu") else base
        if k not in best or (base == k, int(v)) > best[k][0]:
            best[k] = ((base == k, int(v)), i, c)
    return {i: c for _, i, c in best.values()}


def cast_text() -> str:
    return "\n".join(f"- {i}: {c['name']}, {c['role']}; {c['traits']}; bicaranya {c['speaking_style']}" for i, c in cards().items())


def places() -> dict:
    return {k: v for k, v in tools.search("set")["set"].items() if not k.startswith("uji")}


def places_text() -> str:
    return "\n".join(f"- {k}: {v['name']}; {v['purpose']}" for k, v in places().items())


def done_before() -> str:
    r = []
    for f in sorted((ROOT / "video").glob("*/direction.json")):
        if not f.parent.name.startswith(("uji-", "tes-")):
            A = json.loads(f.read_text("utf8"))
            r.append(f"{A.get('title')} ({A['scenes'][0].get('intent', '')[:90]})")
    return "; ".join(r)


def parse_script(s: str, seconds: int) -> dict:
    """Jawaban penulis menjadi naskah yang sudah pasti bisa dipanggungkan. Semua cacat dilaporkan sekaligus."""
    head = {k: m[1].strip() for k in ("JUDUL", "SET", "TOKOH") if (m := re.search(rf"^\W*{k}\s*[-:]\s*(.+)$", s, re.M))}
    body = re.split(r"^\W*NASKAH\W*$", s, maxsplit=1, flags=re.M)
    if len(head) < 3 or len(body) != 2:
        raise ValueError("bentuk jawaban salah: harus ada JUDUL, SET, TOKOH, dan NASKAH")
    place, _, mood = (x.strip() for x in head["SET"].partition(","))
    cast, bad = [x.strip() for x in re.split(r"[,;]", head["TOKOH"].strip("[]")) if x.strip()], []
    lines = []
    for x in body[1].splitlines():
        x = re.sub(r"[*_`#]{2,}|[*`#]", "", x).strip().strip("-").strip()
        if re.match(r"^\(.*\)$", x):
            lines.append(x)
        elif m := re.match(r"^([A-Za-z_ .]{2,30}?)\s*(\([^)]*\))?\s*:\s*(.+)$", x):
            lines += [m[2]] if m[2] and len(m[2]) > 14 else []
            lines.append(f"{m[1].strip().upper().replace(' ', '_')}: " + re.sub(r"\s+", " ", re.sub(r"\([^)]*\)", "", m[3])).strip())
    script = "\n".join(lines)
    talk = _dialogue(script)
    names = {c.split("@")[0] for c in cast}
    words = sum(len(t.split()) for _, t in talk)
    if place not in places():
        bad.append(f'SET "{place}" tidak ada')
    if bad_cast := [c for c in cast if c not in cards()]:
        bad.append(f"TOKOH tidak ada di daftar: {', '.join(bad_cast)}")
    if not 2 <= len(names) <= 3:
        bad.append("TOKOH harus 2 atau 3 orang")
    if strangers := sorted({n for n, _ in talk} - names):
        bad.append(f"yang bicara tidak terdaftar di TOKOH: {', '.join(strangers)}")
    if silent := sorted(names - {n for n, _ in talk}):
        bad.append(f"terdaftar tetapi tidak pernah bicara: {', '.join(silent)}")
    low, high = round(seconds * 1.35), round(seconds * 2.45)
    if not low <= words <= high:
        bad.append(f"{words} kata dialog; harus {low} sampai {high}")
    if long := [t for _, t in talk if len(t.split()) > 24]:
        bad.append(f'giliran terlalu panjang, pecah atau ringkas: "{long[0]}"')
    if any(not t for _, t in talk):
        bad.append("ada giliran bicara yang kosong")
    grams = Counter(g for _, t in talk for g in {" ".join(w) for w in zip(*[re.findall(r"\w+", t.lower())[i:] for i in range(4)])})
    if again := [g for g, n in grams.items() if n >= 3]:
        bad.append(f'frasa diulang tiga kali: "{again[0]}"')
    if bad:
        raise ValueError("Naskah belum bisa dipakai:\n- " + "\n- ".join(bad))
    return {"title": head["JUDUL"], "place": place, "mood": mood if mood in ("morning", "evening", "night", "tense") else "evening", "cast": cast, "script": script, "words": words}


def passes(s: dict) -> bool:
    return min(s["scores"].values()) >= PASS_MIN and s["mean"] >= s["reference"] - PASS_GAP


def rows_of(script: str) -> list[dict]:
    """Naskah menjadi baris bernomor; keterangan berurutan digabung, dialog menunjuk nomor naskah."""
    rows, n = [], 0
    for x in script.splitlines():
        if x.startswith("("):
            if rows and "note" in rows[-1]:
                rows[-1]["note"] += " " + x
            else:
                rows.append({"note": x})
        elif _dialogue(x):
            n += 1
            rows.append({"n": n, "who": _dialogue(x)[0][0], "text": _dialogue(x)[0][1]})
    return rows


def numbered(rows: list[dict], extra=None) -> str:
    return "\n".join(f"[{i}] {r['note'] if 'note' in r else r['who'] + ': ' + r['text']}" + (f"   <<{extra[i]}>>" if extra and extra.get(i) else "") for i, r in enumerate(rows))


TAKES = {"walk": 1.5, "sit": 0.7, "stand": 0.6, "take": 0.8, "put": 0.7, "give": 1.0, "eat": 2.3}


def in_sequence(moves: list) -> tuple[list, float]:
    """Aksi beruntun satu orang tanpa waktu dimainkan bergantian, bukan serempak. Mengembalikan aksi dan detik selesainya."""
    busy, out = {}, []
    for x in moves:
        if isinstance(x, dict) and not any(k in x for k in ("on_word", "after_word", "before_word")):
            start = max(float(x.get("delay") or 0), busy.get(x.get("who"), 0.0))
            x = {**x, "delay": round(start, 2)} if start else x
            busy[x.get("who")] = start + TAKES.get(x.get("do"), 0.6)
        out.append(x)
    return out, max(busy.values(), default=0.0)


def assemble(S: dict, rows: list[dict], parts: dict) -> dict:
    """Gabungkan hasil peran. Tiap peran hanya bisa mengisi kunci miliknya; yang lain diabaikan."""
    st, ac, ca = parts["staging"], parts.get("acting") or {}, parts.get("camera") or {}
    out = []
    for i, r in enumerate(rows):
        a, b, c = ((p.get("lines") or {}).get(str(i)) or {} for p in (st, ac, ca))
        moves, end = in_sequence([x for x in a.get("actions") or [] if not isinstance(x, dict) or x.get("do") in STAGING])
        row = {"pause": min(6.0, max(0.5, float(a.get("pause") or 1.0), end))} if "note" in r else {"script": r["n"], **{k: b[k] for k in ("emotion", "tempo", "stress", "gap") if b.get(k) not in (None, "", [])}}
        acts = [x for x in b.get("actions") or [] if not isinstance(x, dict) or x.get("do") not in STAGING]
        if moves + acts:
            row["actions"] = moves + acts
        row.update({k: b[k] for k in ("sounds", "music") if b.get(k)})
        row.update({k: c[k] for k in ("camera", "camera_move") if c.get(k)})
        out.append(row)
    return {"title": S["title"], "set": S["place"], "mood": S["mood"], "music": ac.get("music") or "funny", "characters": S["cast"],
            "scenes": [{"intent": st.get("intent") or S["title"], "positions": st.get("positions") or {}, "props": st.get("props") or {}, **({"emotion": ac["emotion"]} if ac.get("emotion") else {}), "lines": out}]}


def check_acting(rows: list[dict], p: dict) -> list[str]:
    B, bad = p.get("lines") or {}, []
    talk = [i for i, r in enumerate(rows) if "n" in r]
    react = sum(any(isinstance(x, dict) and x.get("who") not in (None, rows[i]["who"]) for x in (B.get(str(i)) or {}).get("actions") or []) for i in talk)
    if react < 0.4 * len(talk):
        bad.append(f"pendengar hanya bereaksi di {react} dari {len(talk)} baris dialog; minimal {round(0.4 * len(talk) + 0.5)}")
    used = Counter(x["do"] for b in B.values() for x in (b or {}).get("actions") or [] if isinstance(x, dict) and isinstance(x.get("do"), str) and x["do"] not in ("emotion", "glance", "look"))
    bad += [f"{k} dipakai {n} kali; paling banyak 3" for k, n in used.items() if n > 3]
    moods = {(B.get(str(i)) or {}).get("emotion") for i in talk} - {None}
    if len(moods) < 4:
        bad.append(f"hanya {len(moods)} emosi pembicara yang berbeda; minimal 4")
    return bad


def check_camera(rows: list[dict], p: dict) -> list[str]:
    B, bad = p.get("lines") or {}, []
    if missing := [i for i in range(len(rows)) if not (B.get(str(i)) or {}).get("camera")]:
        bad.append(f"baris tanpa kamera: {missing}")
    shots = [str((B.get(str(i)) or {}).get("camera")) for i in range(len(rows))]
    top = max(3, round(0.25 * len(rows)))
    bad += [f"{k} dipakai {n} kali; paling banyak {top}" for k, n in Counter(shots).items() if n > top]
    if n := sum(s == "wide" for s in shots) > 3:
        bad.append("lebar dipakai lebih dari 3 kali; wajahnya terlalu kecil")
    return bad


def findings_text(H: list[dict]) -> str:
    return "\n".join(f"- baris {re.search(r'lines.([0-9]+)', h['line'] or 'lines[0]')[1]}, detik {h['t']}: {h['content']}. {h['suggestion']}" for h in H[:8])


def weight(H: list[dict]) -> int:
    """Benda melayang dan orang bertumpuk lebih merusak daripada bidikan yang kurang pas."""
    return sum(3 if OWNER.get(h["kind"]) == "staging" else 1 for h in H)


class Crew:
    def __init__(self, a):
        self.a, self.id, self.dir = a, a.id, video.folder(a.id)
        self.dir.mkdir(parents=True, exist_ok=True)
        self.file = self.dir / "crew.json"
        self.S = json.loads(self.file.read_text("utf8")) if self.file.is_file() else {"parts": {}, "cost": 0.0, "calls": 0}
        self.trace = (D / f"crew-{a.id}.jsonl").open("a", encoding="utf8")

    def save(self, **k):
        self.S.update(k)
        video.write(self.file, self.S)

    def log(self, role, **k):
        self.trace.write(json.dumps({"role": role, **k}, ensure_ascii=False) + "\n")
        self.trace.flush()
        print(f"[{role}]", json.dumps(k, ensure_ascii=False)[:420], flush=True)

    def ask(self, messages, parse, tries=4):
        """Satu tugas satu jawaban; galatnya dikembalikan ke peran yang sama sampai benar."""
        m = list(messages)
        for k in range(tries):
            s, u = ask_model(self.a.model, m, self.a.limit, 24000, "medium")
            self.S["cost"], self.S["calls"] = round(self.S["cost"] + u["rupiah"], 2), self.S["calls"] + 1
            try:
                return parse(s), s
            except (ValueError, KeyError, TypeError, AttributeError) as e:
                err = str(e) or type(e).__name__
                m = [*messages, {"role": "assistant", "content": s or "(kosong)"}, {"role": "user", "content": f"{err}\n\nPerbaiki dan kirim ulang seluruh jawaban dengan bentuk yang sama."}]
        raise RuntimeError(f"peran gagal {tries} kali: {err[:600]}")

    # ---------------------------------------------------------------- cerita
    def judge(self, S: dict) -> dict:
        """Dinilai dua kali berdampingan dengan naskah patokan, urutannya ditukar, tanpa tahu mana yang mana."""
        ref = (ROOT / "video" / REFERENCE / "script.txt").read_text("utf8").split("\n", 1)[1]

        def one(swap):
            pair = (S["script"], ref) if swap else (ref, S["script"])

            def parse(s):
                j = extract_json(s)
                mine, other = (j["A"], j["B"]) if swap else (j["B"], j["A"])
                return [float(mine[k]) for k in SCORES], [float(other[k]) for k in SCORES], mine.get("problems") or []
            return self.ask([{"role": "system", "content": JUDGE}, {"role": "user", "content": f"### A\n{pair[0]}\n\n### B\n{pair[1]}"}], parse)[0]
        with ThreadPoolExecutor(2) as x:
            R = list(x.map(one, (True, False)))
        scores = {k: (R[0][0][i] + R[1][0][i]) / 2 for i, k in enumerate(SCORES)}
        return {**S, "scores": scores, "mean": round(sum(scores.values()) / 5, 2), "reference": round(sum(sum(r[1]) for r in R) / 10, 2), "problems": R[0][2] + R[1][2]}

    def story(self) -> None:
        if self.S.get("story"):
            return
        sec = self.a.seconds
        example = (ROOT / "video" / REFERENCE / "script.txt").read_text("utf8").split("\n", 1)[1]
        system = {"role": "system", "content": WRITE.format(seconds=sec, low=round(sec * 1.5), high=round(sec * 2.2), example=example, done=done_before(), props=", ".join(tools.search("props")["props"]), cast=cast_text(), places=places_text())}

        def parse(s):
            return parse_script(s, sec)

        def attempt(m, **more):
            try:
                S, raw = self.ask(m, parse)
                return self.judge({**S, **more, "messages": [*m[:2], {"role": "assistant", "content": raw}]})
            except RuntimeError as e:
                self.log("writer", failed=str(e)[:300])

        def write(job):
            recipe, place, cast = job
            return attempt([system, {"role": "user", "content": f"Rancang dulu alurnya dengan resep ini, lalu tulis naskahnya:\n{RECIPES[recipe]}\n\nPakai tempat {place} dan pilih tokoh yang wajar ada di sana" + (f"; salah satunya {cast}" if cast else "") + "." + (f"\n{self.a.brief}" if self.a.brief else "") + faults}], recipe=recipe)

        def revise(job):
            S, how = job
            return attempt([*S["messages"], {"role": "user", "content": REVISE.format(scores=S["scores"], how=how, problems=json.dumps(S["problems"], ensure_ascii=False, indent=1))}], recipe=S["recipe"])

        def again(S):
            """Nilai ulang dan rata-ratakan, supaya yang menang bukan karena juri sedang murah hati."""
            N = self.judge(S)
            scores = {k: (S["scores"][k] + N["scores"][k]) / 2 for k in SCORES}
            return {**S, "scores": scores, "mean": round(sum(scores.values()) / 5, 2), "reference": round((S["reference"] + N["reference"]) / 2, 2), "problems": S["problems"] + N["problems"]}

        def show(stage, S):
            self.log("judge", stage=stage, title=S["title"], recipe=S["recipe"], mean=S["mean"], reference=S["reference"], scores=S["scores"], words=S["words"], passed=passes(S))
            self.trace.write(json.dumps({"script": S["script"], "problems": S["problems"]}, ensure_ascii=False) + "\n")
        key = lambda S: (passes(S), S["mean"] + 0.5 * min(S["scores"].values()))  # noqa: E731
        best, faults, dice = None, "", Random(self.id)
        for batch in range(1, self.a.batches + 1):
            spots = dice.sample(sorted(places()), len(places()))
            people = dice.sample(sorted(cards()), len(cards()))
            jobs = [(r, spots[(4 * k + n) % len(spots)], people[(4 * k + n) % len(people)]) for k in range(self.a.drafts // 4) for n, r in enumerate(RECIPES)]
            with ThreadPoolExecutor(8) as x:
                C = [S for S in x.map(write, jobs) if S]
                for S in C:
                    show(f"batch {batch} draft", S)
                C = sorted(x.map(again, sorted(C, key=key, reverse=True)[:5]), key=key, reverse=True)[:3]
                for k in range(1, self.a.revisions + 1):
                    if C and passes(C[0]) and C[0]["mean"] >= C[0]["reference"]:
                        break
                    N = [S for S in x.map(revise, [(S, how) for S in C for how in HOWS]) if S]
                    N = list(x.map(again, sorted(N, key=key, reverse=True)[:3]))
                    for S in N:
                        show(f"batch {batch} revision {k}", S)
                    C = sorted([*C, *N], key=key, reverse=True)[:3]
            if C and (best is None or key(C[0]) > key(best)):
                best = C[0]
            if best and passes(best):
                break
            faults = "\n\nNaskah sebelumnya ditolak penonton karena: " + "; ".join(p["why"] for S in C[:2] for p in S["problems"][:3] if p.get("why"))
        if not best:
            raise RuntimeError("tidak ada naskah yang sah")
        best.pop("messages", None)
        best["passed"] = passes(best)
        (self.dir / "script.txt").write_text(f"ADEGAN 1 - {best['place']}, {best['mood']} - {best['title']}\n{best['script']}\n", "utf8")
        self.save(story=best)
        self.log("story", title=best["title"], passed=best["passed"], mean=best["mean"], reference=best["reference"], cost=self.S["cost"])

    # ---------------------------------------------------------------- panggung
    def role(self, name: str, complaint: str = "") -> None:
        """Jalankan satu peran; bila ada keluhan, ia memperbaiki jawaban terakhirnya sendiri."""
        S, rows, parts = self.S["story"], self.rows, self.S["parts"]
        P = library()
        names = [c.split("@")[0] for c in S["cast"]]
        if name == "staging":
            T = _set_points(S["place"])
            spots = [n for n, v in T.items() if v["kind"] in ("stand", "sit")]
            dist = ", ".join(f"{a}-{b} {((T[a]['pos'][0] - T[b]['pos'][0]) ** 2 + (T[a]['pos'][2] - T[b]['pos'][2]) ** 2) ** 0.5:.1f}" for i, a in enumerate(spots) for b in spots[i + 1:])
            system = STAGE.format(place=S["place"], points="\n".join(f"- {n}: {v['kind']}, x {v['pos'][0]:.1f}, z {v['pos'][2]:.1f}" for n, v in T.items() if v["kind"] != "look"), distances=dist, props=", ".join(P["props"]), actions=json.dumps({k: P["actions"][k].get("content", {}) for k in STAGING}, ensure_ascii=False))
            user = f"Tokoh: {', '.join(names)}\n\nNaskah:\n{numbered(rows)}"
        elif name == "acting":
            system = ACT.format(actions=json.dumps({k: [v["purpose"], v.get("content") or {}] for k, v in P["actions"].items() if k not in STAGING}, ensure_ascii=False), moves=json.dumps({k: v.get("purpose") for k, v in P["motion"].items()}, ensure_ascii=False), emotions=", ".join(P["emotion"]), music="lucu, santai, riang, tegang, sedih, haru, misteri", sounds=", ".join(P["sounds"]))
            user = f"Judul: {S['title']}\nTokoh: {', '.join(names)}\n\nNaskah dengan gerak panggungnya:\n{numbered(rows, self.notes('staging'))}"
        else:
            system = SHOOT.format(last=len(rows) - 1)
            user = f"Tokoh: {', '.join(names)}\nPosisi awal: {json.dumps(parts['staging'].get('positions'), ensure_ascii=False)}\n\nNaskah dengan gerak dan akting:\n{numbered(rows, self.notes('staging', 'acting'))}"

        def parse(s):
            p = extract_json(s)
            if not isinstance(p.get("lines"), dict):
                raise ValueError('"baris" harus objek dengan kunci nomor baris, misalnya {"0": {...}}')
            if unknown := [k for k in p["lines"] if not k.isdigit() or int(k) >= len(rows)]:
                raise ValueError(f"nomor baris tidak ada: {unknown}")
            bad = check_acting(rows, p) if name == "acting" else check_camera(rows, p) if name == "camera" else []
            if bad:
                raise ValueError("\n- ".join(["Belum memenuhi syarat:", *bad]))
            keep = {"staging": {"staging": p}, "acting": {**parts, "acting": p, "camera": None}, "camera": {**parts, "camera": p}}[name] if not complaint else {**parts, name: p}
            A = {**assemble(S, rows, keep), "id": self.id, "script": (self.dir / "script.txt").read_text("utf8")}
            if bad := fill_from_script(A) or check(A):
                raise DirectionError(bad)
            return p
        m = [{"role": "system", "content": system}, {"role": "user", "content": user}]
        if complaint:
            m += [{"role": "assistant", "content": json.dumps(parts[name], ensure_ascii=False)}, {"role": "user", "content": complaint + "\n\nPerbaiki hanya yang dikeluhkan, pertahankan sisanya, lalu kirim ulang JSON lengkap."}]
        if name == "staging" and not complaint:  # beberapa rancangan; yang paling sedikit cacatnya dipakai
            with ThreadPoolExecutor(self.a.takes) as x:
                P_ = list(x.map(lambda _: self.ask(m, parse, 6)[0], range(self.a.takes)))
            tried = []
            for p in P_:
                self.store(assemble(S, rows, {"staging": p}))
                H = self.inspect()
                tried.append((weight(H), len(tried), p))
            self.log("staging", tried=[t[0] for t in tried])
            parts[name] = min(tried, key=lambda t: t[:2])[2]
        else:
            parts[name] = self.ask(m, parse, 6)[0]
        self.store(assemble(S, rows, parts))
        self.save()
        self.log(name, fixed=bool(complaint), cost=self.S["cost"])

    def notes(self, *roles) -> dict[int, str]:
        r = {}
        for i in range(len(self.rows)):
            x = []
            for role in roles:
                b = (self.S["parts"][role].get("lines") or {}).get(str(i)) or {}
                x += [f"{a.get('who') or self.rows[i].get('who')} {a['do'] if isinstance(a['do'], str) else 'gerak'} {a.get('to') or a.get('become') or a.get('prop') or ''}".strip() for a in b.get("actions") or []] + ([b["emotion"]] if isinstance(b.get("emotion"), str) else [])
            r[i] = "; ".join(x)
        return r

    def store(self, A: dict) -> None:
        video.save_direction(self.id, A)

    def inspect(self) -> list[dict]:
        video.prepare(self.id)
        return quality.check(self.id)["findings"] and json.loads((self.dir / "findings.json").read_text("utf8"))

    def try_fix(self, name: str, complaint: str, before: list[dict]) -> list[dict]:
        """Perbaikan yang menambah temuan dibatalkan."""
        old = json.loads(json.dumps(self.S["parts"]))
        try:
            self.role(name, complaint)
            after = self.inspect()
            if name == "staging" and (mine := [h for h in after if OWNER.get(h["kind"], "camera") == "camera"]):  # posisi baru butuh bidikan baru sebelum dinilai
                self.role("camera", "Posisi tokoh berubah. Pemeriksa menemukan cacat ini pada bidikan lama:\n" + findings_text(mine))
                after = self.inspect()
        except (RuntimeError, DirectionError) as e:
            self.log("fix", part=name, failed=str(e)[:300])
            after = None
        if after is None or weight(after) > weight(before):
            self.S["parts"] = old
            self.save()
            self.store(assemble(self.S["story"], self.rows, old))
            self.inspect()
            self.log("fix", part=name, kept=False, before=len(before), after=None if after is None else len(after))
            return before
        self.log("fix", part=name, kept=True, before=len(before), after=len(after))
        return after

    def polish(self, rounds: int) -> list[dict]:
        H = self.inspect()
        for k in range(rounds):
            if not H:
                break
            for name in ("staging", "camera"):
                mine = [h for h in H if OWNER.get(h["kind"], "camera") == name or (name == "staging" and k and h["kind"] in ("wajah_tertutup", "depan_penuh"))]
                if mine:
                    H = self.try_fix(name, "Pemeriksa menemukan cacat ini di hasilmu:\n" + findings_text(mine), H)
        self.log("inspector", left=[(h["kind"], h["t"]) for h in H])
        return H

    def sheet(self) -> str:
        """Lembar gambar berlabel nomor baris, satu atau dua potong per baris."""
        from PIL import Image, ImageDraw

        from stage.factory.textures import font
        R = video.load(self.id, "plan.json")
        want = [(i, b["start"] + (b["end"] - b["start"]) * u) for i, b in enumerate(R["lines"]) for u in ((0.3, 0.9) if b["end"] - b["start"] > 2.4 else (0.7,))]
        want = want if len(want) <= 30 else [want[round(k * (len(want) - 1) / 29)] for k in range(30)]
        F = video.preview(self.id, [t for _, t in want], sheet=False)["frame"]
        w, h, col = 250, 444, 8
        im = Image.new("RGB", (col * w, -(-len(F) // col) * h), "#1d1a22")
        d = ImageDraw.Draw(im)
        for k, (f, (i, _)) in enumerate(zip(F, want)):
            x, y = k % col * w, k // col * h
            im.paste(Image.open(f).convert("RGB").resize((w - 4, h - 4)), (x, y))
            d.rectangle([x, y, x + 46, y + 34], fill="#1d1a22")
            d.text((x + 6, y + 2), str(i), font=font(24), fill="#ffd05c")
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
        (self.dir / "sheet.jpg").write_bytes(buf.getvalue())
        return base64.b64encode(buf.getvalue()).decode()

    def watch(self, H: list[dict]) -> list[dict]:
        m = [{"role": "system", "content": WATCH}, {"role": "user", "content": [{"type": "text", "text": f"Naskah:\n{numbered(self.rows)}"}, {"type": "image_url", "image_url": {"url": "data:image/jpeg;base64," + self.sheet()}}]}]
        seen = [x for x in self.ask(m, lambda s: extract_json(s)["problems"])[0] if x.get("role") in ("staging", "acting", "camera")]
        self.log("viewer", problems=seen)
        for name in ("staging", "acting", "camera"):
            if mine := [x for x in seen if x["role"] == name]:
                H = self.try_fix(name, "Penonton yang melihat gambarnya mengeluh:\n" + "\n".join(f"- baris {x.get('line')}: {x.get('what')}. {x.get('suggestion', '')}" for x in mine), H)
        return H

    def run(self) -> None:
        start = time.time()
        self.story()
        self.rows = rows_of(self.S["story"]["script"])
        for name in ("staging", "acting", "camera"):
            if name not in self.S["parts"]:
                self.role(name)
        if not self.S.get("reviewed"):
            H = self.polish(3)
            for _ in range(self.a.viewings):
                H = self.watch(H)
            self.save(reviewed=True, left=self.polish(1) if H else [])
        if not self.a.no_render:
            video.render(self.id, self.a.mode)
        self.log("done", title=self.S["story"]["title"], passed=self.S["story"]["passed"], findings=len(self.S["left"] or []), cost=self.S["cost"], calls=self.S["calls"], minutes=round((time.time() - start) / 60, 1))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("id"), a.add_argument("--brief", default=""), a.add_argument("--seconds", type=int, default=60), a.add_argument("--model", default="ember")
    a.add_argument("--limit", type=float, default=30000, help="batas biaya kumulatif di biaya.json, rupiah")
    a.add_argument("--takes", type=int, default=4), a.add_argument("--drafts", type=int, default=16), a.add_argument("--batches", type=int, default=2), a.add_argument("--revisions", type=int, default=3), a.add_argument("--viewings", type=int, default=2)
    a.add_argument("--mode", default="draft", choices=["draft", "final"]), a.add_argument("--no-render", action="store_true")
    Crew(a.parse_args()).run()


if __name__ == "__main__":
    main()
