"""Checks an agent's direction and turns it into a timed plan (SPEC-008)."""
import json
import re
from pathlib import Path

import numpy as np

from .environment import ROOT
from .music import COMMANDS, music_names
from .suggest import choices
from .voice.timing import split, plain

TEMPO = ("lambat", "normal", "cepat")
SINGLE_SHOTS = ("sangat_dekat", "dekat", "sedang", "penuh")
CAMERA_MOVES = ("potong", "geser", "lembut", "dorong", "tarik", "diam")
FREE_TARGETS = ("kiri", "kanan", "atas", "bawah", "kamera", "depan")
LINE_KEYS = {"tokoh", "teks", "emosi", "kepada", "tempo", "jeda", "diam", "tekan", "ejaan", "kamera", "gerak_kamera", "aksi", "sela", "bunyi", "musik", "kartu"}
SCENE_KEYS = {"niat", "set", "suasana", "posisi", "emosi", "hadap", "benda", "baris", "modul", "musik", "jam"}
TOP_KEYS = {"id", "judul", "gaya", "set", "suasana", "suara", "tokoh", "adegan", "musik", "naskah", "cerita", "subtitle", "ukuran", "jam"}
_CARD_KEYS = {"jenis", "lama", "tunda", "pada_kata", "sebelum_kata", "sesudah_kata", "warna", "sorot", "merek", "logo", "alamat"}
CARD_KEYS = {"ponsel": _CARD_KEYS | {"label", "ketik", "tombol", "hasil", "cap", "tiap"}, "penutup": _CARD_KEYS | {"oleh", "teks", "gambar", "tidur", "catatan"}}
TIMING_KEYS = ("pada_kata", "sebelum_kata", "sesudah_kata")


def _load(path: Path):
    return json.loads(path.read_text("utf8"))


def library() -> dict:
    """Every name that may be used right now."""
    props = re.findall(r"^  ([a-z_]+): \[", (ROOT / "engine/props.js").read_text("utf8"), re.M)
    from .sound import SOUNDS
    return {
        "tokoh": sorted(f.stem for f in (ROOT / "characters").glob("*@*.json")), "set": sorted(f.parent.name for f in (ROOT / "set").glob("*@*/set.json")),
        "gaya": sorted(f.stem for f in (ROOT / "styles").glob("*@*.json")), "modul": sorted(f.stem for f in (ROOT / "modules").glob("*.js")),
        "aksi": _load(ROOT / "library/actions.json"), "emosi": _load(ROOT / "library/emotions.json"), "benda": props, "bunyi": list(SOUNDS),
        "gerak": {f.stem: _load(f) for f in (ROOT / "library/gestures").glob("*.json")}}


class DirectionError(ValueError):
    def __init__(self, errors: list[str], limit: int = 10):
        self.errors = errors
        extra_part = f"\n(dan {len(errors) - limit} lagi; perbaiki ini dulu)" if len(errors) > limit else ""
        super().__init__("Arahan belum bisa dipakai:\n- " + "\n- ".join(errors[:limit]) + extra_part)


def character_name(t) -> tuple[str, str]:
    if isinstance(t, dict):
        k = str(t.get("kartu", ""))
        return t.get("nama") or k.split("@")[0], k
    return str(t).split("@")[0], str(t)


def parse_camera(k, character: list[str], props: list[str]):
    """"dekat_raka" -> {bidik, siapa}. Returns (camera, error)."""
    if isinstance(k, dict):
        b = k.get("bidik")
        if b not in (*SINGLE_SHOTS, "dua", "bahu", "lebar", "benda", "bebas"):
            return None, f'bidik "{b}" tidak ada. {choices(b, [*SINGLE_SHOTS, "dua", "bahu", "lebar", "benda", "bebas"])}'
        for s in [k.get("siapa") or []] if isinstance(k.get("siapa"), str) else [k.get("siapa") or []][0]:
            if s not in character:
                return None, f'siapa "{s}" tidak ada di video ini. {choices(s, character)}'
        return dict(k), None
    k = str(k)
    if k == "lebar":
        return {"bidik": "lebar"}, None
    for b in SINGLE_SHOTS:
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            return ({"bidik": b, "siapa": s}, None) if s in character else (None, f'tokoh "{s}" tidak ada di video ini. {choices(s, character)}')
    for b in ("dua", "bahu"):
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            if len(character) < 2:
                return None, f'"{k}" perlu dua tokoh yang hadir di adegan ini; yang punya posisi: {", ".join(character) or "belum ada. Isi posisi di adegan"}'
            for x in character:
                if s.startswith(x + "_") and s[len(x) + 1:] in character:
                    return {"bidik": b, "siapa": [x, s[len(x) + 1:]]}, None
            return None, f'"{k}" perlu dua tokoh, misalnya {b}_{character[0]}_{character[-1]}'
    if k.startswith("benda_"):
        return ({"bidik": "benda", "benda": k[6:]}, None) if k[6:] in props else (None, f'benda "{k[6:]}" tidak ada di adegan ini. {choices(k[6:], props)}')
    example = ["lebar", *(f"{b}_{t}" for t in character for b in SINGLE_SHOTS), *(f"dua_{a}_{b}" for a in character for b in character if a != b), *(f"bahu_{a}_{b}" for a in character for b in character if a != b)]
    return None, f'"{k}" tidak dikenal. {choices(k, example)}'


def find_word(text: str, word: str) -> int | None:
    """Position of a word in the text; "pulang#2" means the second occurrence. A phrase of several words is represented by its first word."""
    number = 1
    m = re.match(r"^(.*)#(\d+)$", word)
    if m:
        word, number = m[1], int(m[2])
    everything, wanted = [plain(k) for k in split(text)["tampil"]], [plain(k) for k in word.split() if plain(k)]
    if not wanted:
        return None
    matches = [i for i in range(len(everything)) if everything[i:i + len(wanted)] == wanted]
    return matches[number - 1] if len(matches) >= number else None


def check(A: dict, P: dict | None = None) -> list[str]:
    P = P or library()
    g: list[str] = []
    if not isinstance(A, dict):
        return ["arahan harus berupa satu objek JSON"]

    def unknown(where, d, allowed):
        for k in d:
            if k not in allowed:
                g.append(f'{where}: "{k}" tidak dikenal. {choices(k, sorted(allowed), "Yang ada", 20)}')

    unknown("arahan", A, TOP_KEYS)
    for k, items in (("gaya", P["gaya"]),):
        if A.get(k, "utama@1") not in items:
            g.append(f'{k}: "{A.get(k)}" tidak ada. {choices(A.get(k), items)}')
    if not A.get("tokoh"):
        g.append(f'tokoh: isi minimal satu, misalnya ["raka@1"]. {choices("", P["tokoh"])}')
    names = []
    for i, t in enumerate(A.get("tokoh") or []):
        n, k = character_name(t)
        names.append(n)
        if k not in P["tokoh"]:
            g.append(f'tokoh[{i}]: "{k}" tidak ada. {choices(k, P["tokoh"])}. Tokoh baru dibuat dengan alat create tokoh')
    if len(set(names)) < len(names):
        g.append('tokoh: ada nama yang sama. Pakai {"nama": "penjaga2", "kartu": "penjaga@1"}')
    g += _check_music("musik", A.get("musik", "tanpa"))
    if not A.get("adegan"):
        g.append("adegan: isi minimal satu adegan berisi baris")
        return g
    style = _load(ROOT / "styles" / f"{A.get('gaya', 'utama@1')}.json") if A.get("gaya", "utama@1") in P["gaya"] else {"suasana": {}}
    prev_set, prev_props, prev_positions = A.get("set"), {}, {}
    for i, s in enumerate(A["adegan"]):
        where = f"adegan[{i}]"
        if not isinstance(s, dict):
            g.append(f"{where}: harus berupa objek")
            continue
        unknown(where, s, SCENE_KEYS)
        st = s.get("set") or prev_set
        su = s.get("suasana") or A.get("suasana", "sore")
        points, kinds = {}, {}
        if st not in P["set"]:
            g.append(f'{where}.set: "{st}" tidak ada. {choices(st, P["set"])}. Set baru dibuat dengan alat create set')
        else:
            D = _load(ROOT / "set" / st / "set.json")
            points, kinds = D["titik"], {k: v["jenis"] for k, v in D["titik"].items()}
        if style["suasana"] and su not in style["suasana"]:
            g.append(f'{where}.suasana: "{su}" tidak ada. {choices(su, style["suasana"])}')
        if st != prev_set:
            prev_props, prev_positions = {}, {}
        prev_set = st
        if "musik" in s:
            g += _check_music(f"{where}.musik", s["musik"])
        for dj, d in ((where, s), ("arahan", A if not i else {})):
            if "jam" in d and not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", str(d["jam"])):
                g.append(f'{dj}.jam: tulis seperti "08:40"')
        if not s.get("niat"):
            g.append(f"{where}.niat: tulis satu kalimat, apa yang diinginkan tokoh di adegan ini")
        props = dict(prev_props)
        for n, b in (s.get("benda") or {}).items():
            if not isinstance(b, dict):
                g.append(f'{where}.benda.{n}: tulis {{"jenis": "gelas", "di": "atas_meja"}}')
                continue
            if b.get("jenis") not in P["benda"]:
                g.append(f'{where}.benda.{n}.jenis: "{b.get("jenis")}" tidak ada. {choices(b.get("jenis"), P["benda"])}')
            if b.get("dipegang"):
                if b["dipegang"] not in names:
                    g.append(f'{where}.benda.{n}.dipegang: "{b["dipegang"]}" tidak ada. {choices(b["dipegang"], names)}')
            elif points and b.get("di") not in points:
                put = [k for k, v in kinds.items() if v == "taruh"]
                g.append(f'{where}.benda.{n}.di: "{b.get("di")}" tidak ada di {st}. {choices(b.get("di"), put or points)}')
            props[n] = b
        prev_props = props
        pos = {**prev_positions, **(s.get("posisi") or {})}
        for n, q in (s.get("posisi") or {}).items():
            if n not in names:
                g.append(f'{where}.posisi: "{n}" bukan tokoh video ini. {choices(n, names)}')
            elif q != "luar" and points and (q not in points or kinds[q] not in ("berdiri", "duduk")):
                g.append(f'{where}.posisi.{n}: "{q}" tidak bisa ditempati di {st}. {choices(q, [k for k, v in kinds.items() if v in ("berdiri", "duduk")])}')
        if points:
            entering = _entering(s, names, pos)
            present = [n for n in names if pos.get(n, "luar") != "luar" or n in entering]
            if not present:
                g.append(f"{where}.posisi: tentukan tempat tokoh, misalnya {{\"{names[0] if names else 'raka'}\": \"{next((k for k, v in kinds.items() if v == 'berdiri'), '')}\"}}. {choices('', [k for k, v in kinds.items() if v in ('berdiri', 'duduk')])}")
            used = [q for q in pos.values() if q != "luar"]
            for q in {q for q in used if used.count(q) > 1}:
                g.append(f'{where}.posisi: titik "{q}" dipakai lebih dari satu tokoh')
        else:
            present = names
        leaving, walks_again = {}, set()
        for j, b in enumerate(s.get("baris") or []):
            for a in (b.get("aksi") or []) if isinstance(b, dict) else []:
                if isinstance(a, dict) and a.get("lakukan") == "jalan" and a.get("ke") == "luar":
                    leaving.setdefault(a.get("siapa", b.get("tokoh")), j)
        for j, b in enumerate(s.get("baris") or []):
            if not isinstance(b, dict) or not points:
                continue
            for n in {b.get("tokoh"), *(a.get("siapa") for a in b.get("aksi") or [] if isinstance(a, dict))} - {None}:
                if n in entering and j < entering[n]:
                    g.append(f'{where}.baris[{j}]: {n} masih di luar. Ia masuk di baris {entering[n]}; pindahkan aksi jalan masuknya ke sini atau lebih awal')
                elif n in leaving and j > leaving[n] and n not in walks_again:
                    walks_again.add(n)
                    g.append(f"{where}.baris[{j}]: {n} sudah keluar di baris {leaving[n]}. Untuk masuk lagi, mulai adegan baru")
        prev_positions = {**pos, **{n: next((a["ke"] for b in s["baris"] for a in b.get("aksi") or [] if a.get("siapa", b.get("tokoh")) == n and a.get("lakukan") == "jalan" and a.get("ke") in points), _door(points)) for n in entering}, **dict.fromkeys(leaving, "luar")} if points and not g else pos
        for n, e in (s.get("emosi") or {}).items():
            if n not in names:
                g.append(f'{where}.emosi: "{n}" bukan tokoh video ini. {choices(n, names)}')
            if e not in P["emosi"]:
                g.append(f'{where}.emosi.{n}: "{e}" tidak ada. {choices(e, P["emosi"], limit=20)}')
        for j, mo in enumerate(s.get("modul") or []):
            n = mo.get("nama") if isinstance(mo, dict) else mo
            if n not in P["modul"]:
                g.append(f'{where}.modul[{j}]: "{n}" tidak ada. {choices(n, P["modul"])}. Modul baru dibuat dengan alat create modul')
        if not s.get("baris"):
            g.append(f'{where}.baris: kosong. Isi dialog, atau {{"diam": 1.5, "aksi": [...]}} untuk adegan tanpa kata')
        for j, b in enumerate(s.get("baris") or []):
            g += _check_line(f"{where}.baris[{j}]", b, P, names, present, points, kinds, props, unknown, st)
    g += compare_script(A)
    return g


def _door(points: dict) -> str:
    """The point where people enter and leave: the door, or the end of the street in outdoor sets."""
    return next((n for n in ("pintu_masuk", "kiri_jauh", "kanan_jauh") if n in points), None) or max((n for n, v in points.items() if v["jenis"] == "berdiri"), key=lambda n: abs(points[n]["pos"][0]))


def _entering(s: dict, names: list[str], pos: dict) -> dict[str, int]:
    """Characters who start outside and then walk in: the line number where each one enters."""
    h = {}
    for j, b in enumerate(s.get("baris") or []):
        for a in (b.get("aksi") or []) if isinstance(b, dict) else []:
            if isinstance(a, dict) and a.get("lakukan") == "jalan" and a.get("ke") != "luar":
                n = a.get("siapa", b.get("tokoh"))
                if n in names and pos.get(n, "luar") == "luar":
                    h.setdefault(n, j)
    return h


def _check_line(where, b, P, names, present, points, kinds, props, unknown, st):
    g = []
    if not isinstance(b, dict):
        return [f"{where}: harus berupa objek"]
    unknown(where, b, LINE_KEYS)
    text = b.get("teks", "")
    if not text and "diam" not in b:
        g.append(f'{where}: isi "teks", atau "diam" dalam detik untuk baris tanpa kata')
    if "diam" in b and not (isinstance(b["diam"], (int, float)) and 0.1 <= b["diam"] <= 8):
        g.append(f"{where}.diam: isi detik antara 0.1 dan 8")
    if text and len(text) > 300:
        g.append(f"{where}.teks: {len(text)} huruf. Pecah menjadi beberapa baris, maksimal 300")
    if text and b.get("tokoh") not in present:
        t = b.get("tokoh")
        g.append(f'{where}.tokoh: "{t}" ' + ("belum punya posisi di adegan ini" if t in names else f"tidak ada. {choices(t, present)}"))
    if b.get("emosi") and b["emosi"] not in P["emosi"]:
        g.append(f'{where}.emosi: "{b["emosi"]}" tidak ada. {choices(b["emosi"], P["emosi"], limit=20)}')
    if b.get("kepada") and b["kepada"] not in (*present, *FREE_TARGETS, *points):
        g.append(f'{where}.kepada: "{b["kepada"]}" tidak ada. {choices(b["kepada"], [*present, "kamera"])}')
    if b.get("tempo") and b["tempo"] not in TEMPO:
        g.append(f'{where}.tempo: "{b["tempo"]}" tidak ada. {choices(b["tempo"], TEMPO)}')
    if "jeda" in b and not (isinstance(b["jeda"], (int, float)) and 0 <= b["jeda"] <= 5):
        g.append(f"{where}.jeda: isi detik antara 0 dan 5")
    for k in b.get("tekan") or []:
        if find_word(text, k) is None:
            g.append(f'{where}.tekan: "{k}" tidak ada di teks. {choices(plain(k), [plain(x) for x in text.split()])}')
    if "kamera" in b:
        _, e = parse_camera(b["kamera"], present, list(props))
        if e:
            g.append(f"{where}.kamera: {e}")
    if b.get("gerak_kamera") and b["gerak_kamera"] not in CAMERA_MOVES:
        g.append(f'{where}.gerak_kamera: "{b["gerak_kamera"]}" tidak ada. {choices(b["gerak_kamera"], CAMERA_MOVES)}')
    music = b.get("musik") or []
    if not isinstance(music, list) or not all(isinstance(m, dict) for m in music):
        g.append(f'{where}.musik: harus daftar perintah, misalnya [{{"lakukan": "henti", "sebelum_kata": "..."}}]. Musik untuk satu adegan ditulis di adegan: "musik": "lucu"')
        music = []
    for n, m in enumerate(music):
        if m.get("lakukan") not in COMMANDS:
            g.append(f'{where}.musik[{n}].lakukan: "{m.get("lakukan")}" tidak ada. {choices(m.get("lakukan"), COMMANDS)}')
        if "lagu" in m:
            g += _check_music(f"{where}.musik[{n}].lagu", m["lagu"])
    items = [(f"{where}.aksi[{n}]", a, True) for n, a in enumerate(b.get("aksi") or [])] + [(f"{where}.bunyi[{n}]", a, False) for n, a in enumerate(b.get("bunyi") or [])] + [(f"{where}.musik[{n}]", a, None) for n, a in enumerate(music)]
    cards = b.get("kartu") or []
    if not isinstance(cards, list):
        g.append(f'{where}.kartu: harus daftar, misalnya [{{"jenis": "ponsel", "merek": "...", "ketik": "..."}}]')
        cards = []
    for n, k in enumerate(cards):
        items.append((f"{where}.kartu[{n}]", k, None))
        g += _check_card(f"{where}.kartu[{n}]", k) if isinstance(k, dict) else []
    for da, a, is_action in items:
        if not isinstance(a, dict):
            g.append(f"{da}: harus berupa objek, misalnya " + ('{"lakukan": "angguk", "pada_kata": "..."}' if is_action else '{"nama": "gelas", "pada_kata": "..."}'))
            continue
        for w in TIMING_KEYS:
            if w in a:
                if not text:
                    g.append(f"{da}.{w}: baris ini tidak punya teks; pakai tunda (detik dari awal baris)")
                elif find_word(text, str(a[w])) is None:
                    everything = [plain(x) for x in text.split()]
                    g.append(f'{da}.{w}: "{a[w]}" tidak ada di teks. {choices(plain(str(a[w]).split("#")[0]), everything, "Kata yang ada")}')
        if is_action is None:
            continue
        if not is_action:
            if a.get("nama") not in P["bunyi"]:
                g.append(f'{da}.nama: "{a.get("nama")}" tidak ada. {choices(a.get("nama"), P["bunyi"], limit=30)}')
            continue
        who = a.get("siapa", b.get("tokoh"))
        if who not in present:
            g.append(f'{da}.siapa: "{who}" tidak ada di adegan ini. {choices(who, present)}')
        k = a.get("lakukan")
        if isinstance(k, dict):
            g += _check_sequence(f"{da}.lakukan", k)
            continue
        if k in P["gerak"]:
            continue
        if k not in P["aksi"]:
            g.append(f'{da}.lakukan: "{k}" tidak ada. {choices(k, [*P["aksi"], *P["gerak"]], limit=40)}. Bila memang belum ada, rangkai sendiri: {{"nama": "...", "langkah": [{{"lama": 0.3, "badan": {{"miring": 10}}}}]}}')
            continue
        for w in P["aksi"][k]["wajib"]:
            if w not in a:
                g.append(f'{da}: "{k}" perlu "{w}" ({P["aksi"][k]["isi"][w]})')
        ke = a.get("ke")
        if ke is not None:
            allowed = [*names, *points, *props] + (list(FREE_TARGETS) if k not in ("jalan", "beri") else [])
            if k == "beri":
                allowed = [n for n in present if n != who]
            if k == "jalan":
                allowed = [*present, *(t for t, v in kinds.items() if v in ("berdiri", "duduk", "taruh")), *props, "luar"]
            if ke not in allowed:
                g.append(f'{da}.ke: "{ke}" tidak ada{" di " + st if st else ""}. {choices(ke, allowed, limit=20)}')
        if k == "duduk" and a.get("di") and kinds.get(a["di"]) != "duduk":
            g.append(f'{da}.di: "{a["di"]}" bukan tempat duduk. {choices(a["di"], [t for t, v in kinds.items() if v == "duduk"])}')
        if k == "taruh" and a.get("di") and kinds.get(a["di"]) != "taruh":
            g.append(f'{da}.di: "{a["di"]}" bukan tempat menaruh. {choices(a["di"], [t for t, v in kinds.items() if v == "taruh"])}')
        if a.get("benda") is not None and a["benda"] not in props:
            g.append(f'{da}.benda: "{a["benda"]}" belum ada di adegan. {choices(a["benda"], props)}. Tambahkan di adegan.benda')
        if k == "emosi" and a.get("jadi") not in P["emosi"]:
            g.append(f'{da}.jadi: "{a.get("jadi")}" tidak ada. {choices(a.get("jadi"), P["emosi"], limit=20)}')
    return g


BODY_PARTS = {"kepala": {"putar": 100, "angkat": 43, "miring": 34}, "badan": {"putar": 360, "miring": 86, "condong": 51, "naik": 2, "jongkok": 1, "geser": 2, "gepeng": 0.35},
          "tangan_kiri": {"samping": 1, "atas": 1, "depan": 1}, "tangan_kanan": {"samping": 1, "atas": 1, "depan": 1},
          "wajah": {k: 1.5 for k in ("kelopak", "senyum", "alis", "alis_miring", "alis_beda", "belalak", "sipit", "pipi", "keringat", "gelombang", "mulut_miring", "lebar", "buka", "bulat", "tatap_y")}}
QUALITIES = ("biasa", "lembut", "berat", "ragu", "tersentak", "pegas")


def _check_music(where: str, m) -> list[str]:
    from .songs import MOODS
    N = music_names()
    return [] if m in N else [f'{where}: "{m}" tidak ada. {choices(m, ["tanpa", *MOODS])}. Lagu tertentu: cari musik']


def _check_card(where: str, k: dict) -> list[str]:
    if k.get("jenis") not in CARD_KEYS:
        return [f'{where}.jenis: "{k.get("jenis")}" tidak ada. {choices(k.get("jenis"), CARD_KEYS)}']
    allowed = CARD_KEYS[k["jenis"]]
    g = [f'{where}: "{n}" tidak dikenal. {choices(n, sorted(allowed), "Yang ada", 20)}' for n in k if n not in allowed]
    for n in ("teks", "hasil"):
        if n in k and not (isinstance(k[n], list) and 0 < len(k[n]) <= 6 and all(isinstance(x, str) for x in k[n])):
            g.append(f"{where}.{n}: isi daftar 1 sampai 6 kalimat pendek")
    for n in ("logo", "gambar"):
        j = k.get(n)
        if j is not None:
            f = (ROOT / str(j)).resolve()
            if not f.is_relative_to(ROOT / "assets") or not f.is_file() or f.suffix not in (".svg", ".png", ".jpg", ".webp"):
                g.append(f'{where}.{n}: "{j}" tidak ada. Simpan gambar svg, png, jpg, atau webp di folder assets/brands/')
    for n in ("warna", "sorot"):
        if n in k and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(k[n])):
            g.append(f'{where}.{n}: tulis seperti "#2c3a9e"')
    if "lama" in k and not (isinstance(k["lama"], (int, float)) and 0.5 <= k["lama"] <= 15):
        g.append(f"{where}.lama: isi detik antara 0.5 dan 15")
    return g


def _place_card(items: list[dict], k: dict, start: float, finished: float) -> None:
    """Adjacent cards of the same kind become one, so the phone screen does not slide in and out on every line."""
    content = {n: v for n, v in k.items() if n not in (*TIMING_KEYS, "tunda", "lama")}
    prev = items[-1] if items else None
    if prev and prev["jenis"] == k["jenis"] and start - prev["sampai"] < 0.5:
        prev.update(content, sampai=round(finished, 3))
    else:
        prev = {**content, "t": round(start, 3), "sampai": round(finished, 3)}
        items.append(prev)
    if "hasil" in k:
        prev["hasil_t"] = round(start, 3)


def _check_sequence(where, r):
    """Free-form sequence: body part, time, quality. Its limits are physical, not taste."""
    g = []
    L = r.get("langkah")
    if not isinstance(L, list) or not L:
        return [f'{where}.langkah: isi minimal satu langkah, misalnya [{{"lama": 0.3, "kepala": {{"miring": 15}}}}]']
    for i, l in enumerate(L):
        for k, v in l.items():
            if k in ("lama", "sesudah"):
                if not isinstance(v, (int, float)) or not 0 <= v <= 6:
                    g.append(f"{where}.langkah[{i}].{k}: isi detik antara 0 dan 6")
            elif k == "kualitas":
                if v not in QUALITIES:
                    g.append(f'{where}.langkah[{i}].kualitas: "{v}" tidak ada. {choices(v, QUALITIES)}')
            elif k not in BODY_PARTS:
                g.append(f'{where}.langkah[{i}]: bagian "{k}" tidak ada. {choices(k, [*BODY_PARTS, "lama", "sesudah", "kualitas"])}')
            elif not isinstance(v, dict):
                g.append(f'{where}.langkah[{i}].{k}: tulis misalnya {{"{next(iter(BODY_PARTS[k]))}": 0.5}}')
            else:
                for n, x in v.items():
                    if n not in BODY_PARTS[k]:
                        g.append(f'{where}.langkah[{i}].{k}: "{n}" tidak ada. {choices(n, BODY_PARTS[k], limit=16)}')
                    elif not isinstance(x, (int, float)) or abs(x) > BODY_PARTS[k][n]:
                        g.append(f"{where}.langkah[{i}].{k}.{n}: {x} di luar batas -{BODY_PARTS[k][n]} sampai {BODY_PARTS[k][n]}")
    return g


_EQUIVALENTS = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _canonical(t: str) -> list[str]:
    """Normalises equivalent punctuation (straight/curly quotes, ellipsis); words and tone are still compared exactly."""
    return [k for k in t.translate(_EQUIVALENTS).replace("…", "...").split() if k != "-"]


def _dialogue(script: str) -> list[tuple[str, str]]:
    """Owner script: "NAME: sentence" per line. Other lines count as notes."""
    return [(m[1].strip().lower().replace(" ", "_"), " ".join(m[2].split())) for m in re.finditer(r"^\s*([\w .]{1,30}?)\s*(?:\([^)]*\))?\s*:\s*(\S.*)$", script, re.M)]


_DIALOGUE_LINE = re.compile(r"^\s*([\w .]{1,30}?)\s*(?:\([^)]*\))?\s*:\s*(\S.*)$", re.M)


def number_script(script: str) -> str:
    """Script for the agent: every dialogue line gets a number, so the agent points to a line and does not copy the sentence."""
    n = iter(range(1, 10 ** 6))
    return _DIALOGUE_LINE.sub(lambda m: f"[{next(n)}] {m[0].strip()}", script)


def fill_from_script(A: dict) -> list[str]:
    """Replace {"naskah": 12} with the character and sentence from the script. Returns the errors; missing and repeated lines are named together."""
    wanted, used, g = _dialogue(A.get("naskah") or ""), [], []
    for i, s in enumerate(A.get("adegan") or []):
        for j, b in enumerate((s.get("baris") or []) if isinstance(s, dict) else []):
            if not isinstance(b, dict) or "naskah" not in b:
                continue
            n = b["naskah"]
            if not isinstance(n, int) or not 1 <= n <= len(wanted):
                g.append(f"adegan[{i}].baris[{j}].naskah: {n!r} tidak ada. Isi nomor 1 sampai {len(wanted)}" if wanted else f"adegan[{i}].baris[{j}].naskah: video ini tidak punya naskah pemilik; tulis tokoh dan teks")
                continue
            b.pop("naskah")
            b["tokoh"], b["teks"] = wanted[n - 1]
            used.append(n)
    if used and not g and not any(b.get("teks") for s in A["adegan"] for b in s["baris"] if (b.get("tokoh"), b.get("teks")) not in wanted):
        missing, duplicates = sorted(set(range(1, len(wanted) + 1)) - set(used)), sorted({n for n in used if used.count(n) > 1})
        if missing:
            g.append(f"nomor naskah yang belum dipakai: {', '.join(map(str, missing))}")
        if duplicates:
            g.append(f"nomor naskah yang dipakai dua kali: {', '.join(map(str, duplicates))}")
        if not missing and not duplicates and used != sorted(used):
            n = next(b for a, b in zip(used, used[1:]) if b < a)
            g.append(f"urutan naskah tidak boleh ditukar: nomor {n} terlambat")
    return g


def compare_script(A: dict) -> list[str]:
    """The dialogue must match the owner's script word for word."""
    if not A.get("naskah"):
        return []
    wanted = _dialogue(A["naskah"])
    if not wanted:
        return ['naskah: tidak ada dialog yang terbaca. Tulis per baris: "NAMA: kalimat"']
    # one script sentence may be split over several direction lines; what is compared is the sequence of words
    a = [(k, n, i) for i, (n, t) in enumerate(wanted) for k in _canonical(t)]
    b = [(k, str(x.get("tokoh")), f"adegan[{i}].baris[{j}]") for i, s in enumerate(A["adegan"]) if isinstance(s, dict) for j, x in enumerate(s.get("baris") or []) if isinstance(x, dict) for k in _canonical(str(x.get("teks") or ""))]
    for p, q in zip(a, b):
        if p[0] != q[0]:
            return [f'{q[2]}.teks: "{q[0]}" seharusnya "{p[0]}". Dialog naskah pemilik tidak boleh diubah: "{wanted[p[2]][1]}"']
        if p[1] != q[1]:
            return [f'{q[2]}.tokoh: di naskah kalimat ini milik "{p[1]}", bukan "{q[1]}"']
    if len(a) > len(b):
        return [f'dialog naskah belum lengkap. Lanjutkan dari: "{wanted[a[len(b)][2]][1]}"']
    if len(b) > len(a):
        return [f'{b[len(a)][2]}.teks: dialog ini tidak ada di naskah pemilik: "{b[len(a)][0]} ..."']
    return []


# ---------------------------------------------------------------- mouth and subtitles
VOWELS = {"a": (0.92, 0.0), "e": (0.55, 0.0), "i": (0.36, -0.1), "o": (0.66, 0.85), "u": (0.4, 1.0)}
CLOSED_CONSONANTS, TEETH_CONSONANTS = set("mbp"), set("fvw")


def mouth_shapes(words: list[dict], t0: float, x: np.ndarray | None = None, sr: int = 1) -> list[dict]:
    """Mouth shape per sound. Closes fully on m, b, p and in silence; the opening follows the energy of the voice."""
    energy = None
    if x is not None and len(x):
        n = max(1, sr // 100)
        m = len(x) // n
        energy = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) if m else None
        peak = float(np.percentile(energy, 92)) + 1e-6 if energy is not None else 1

    def loudness_at(t):
        if energy is None:
            return 1.0
        i = min(len(energy) - 1, max(0, int(t * 100)))
        return float(np.clip((energy[max(0, i - 2):i + 3].max() / peak) ** 0.55, 0.25, 1.08))

    u = []
    last = -1.0
    for k in words:
        a, b = k["mulai"], k["selesai"]
        if a - last > 0.09:
            if last >= 0:
                u.append((last + 0.05, 0, 0))
            u.append((a - 0.045, 0, 0))
        h = re.sub(r"[^a-z]", "", plain(k["teks"])) or "aa"  # digits and symbols: plain open and close
        if h == "aa":
            h = "asala" * max(1, round((b - a) / 0.35))
        h = re.sub(r"ng|ny|kh|sy", "n", h)
        weights = [1.0 if c in VOWELS else 0.62 for c in h]
        t, s = a, (b - a) / sum(weights)
        for c, w in zip(h, weights):
            d = w * s
            q = t + d * 0.5
            if c in VOWELS:
                u.append((q, VOWELS[c][0] * loudness_at(q), VOWELS[c][1]))
            elif c in CLOSED_CONSONANTS:
                u += [(t + d * 0.22, 0, 0), (t + d * 0.78, 0, 0)]
            elif c in TEETH_CONSONANTS:
                u.append((q, 0.1, 0.25))
            else:
                u.append((q, 0.22 * loudness_at(q), 0.0))
            t += d
        last = b
    if u:
        u.append((last + 0.06, 0, 0))
    u.sort(key=lambda p: p[0])
    done = []
    for t, b, o in u:
        if done and t + t0 - done[-1]["t"] < 0.012:
            if b == 0:
                done[-1].update(buka=0, bulat=0)
            continue
        done.append({"t": round(t + t0, 3), "buka": round(b, 2), "bulat": round(o, 2)})
    return done


CONNECTIVES = {"yang", "di", "ke", "dari", "dan", "atau", "tapi", "buat", "untuk", "sama", "dengan", "kalau", "karena", "supaya", "biar", "jadi", "terus", "pas", "waktu", "soalnya", "padahal", "sampai", "sebelum", "sesudah", "habis"}
STICKY_WORDS = CONNECTIVES | {"tidak", "nggak", "gak", "jangan", "belum", "sudah", "udah", "mau", "bisa", "harus", "lagi", "akan", "se", "satu", "dua", "tiga", "jam", "bu", "pak", "mbah", "mas", "mbak", "si", "paling", "sangat", "para", "ini", "itu"} - {"lagi", "ini", "itu"}


def split_subtitles(words: list[dict], t0: float, max_chars: int = 24) -> list[dict]:
    """Cut by phrase: at punctuation, before connectives, and balanced. Never leaves one short word alone while the sentence still fits."""
    result, sentence = [], [[]]
    for k in words:
        if sentence[-1] and k["mulai"] - sentence[-1][-1]["selesai"] > 0.45:
            sentence.append([])
        sentence[-1].append(k)
        if re.search(r"[.?!…:;]$", k["teks"]):
            sentence.append([])

    def span_length(a, b, K):
        return len(" ".join(q["teks"] for q in K[a:b]))
    for K in filter(None, sentence):
        n = len(K)
        cheapest = [0.0] + [float("inf")] * n
        came_from = [0] * (n + 1)
        for b in range(1, n + 1):
            for a in range(max(0, b - 6), b):
                p = span_length(a, b, K)
                if p > max_chars and b - a > 1:
                    continue
                c = cheapest[a] + 1.0 + ((max_chars * 0.75 - p) / max_chars) ** 2 * 2 + (1.5 if b - a == 1 and n > 1 and p < 9 else 0)
                if b < n:
                    last, first = K[b - 1]["teks"], plain(K[b]["teks"])
                    c += -0.8 if last.endswith(",") else -0.3 if first in CONNECTIVES else 0.4
                    c += 1.2 if plain(last) in STICKY_WORDS else 0
                if c < cheapest[b]:
                    cheapest[b], came_from[b] = c, a
        cuts, b = [], n
        while b:
            cuts.append((came_from[b], b))
            b = came_from[b]
        for a, b in reversed(cuts):
            result.append({"t": round(K[a]["mulai"] + t0, 3), "sampai": round(K[b - 1]["selesai"] + t0, 3), "teks": " ".join(k["teks"] for k in K[a:b])})
    for a, b in zip(result, result[1:]):  # hold until the next segment so it does not flicker
        a["sampai"] = b["t"] if b["t"] - a["sampai"] < 0.35 else round(a["sampai"] + 0.18, 3)
    if result:
        result[-1]["sampai"] = round(result[-1]["sampai"] + 0.22, 3)
    return result


def stresses(words: list[dict], chosen: set[int], t0: float, x=None, sr=1) -> list[float]:
    """Words that get a movement accent: the requested ones, plus energetic words spaced far enough apart."""
    strengths = []
    for i, k in enumerate(words):
        e = float(np.sqrt(np.mean(x[int(k["mulai"] * sr):int(k["selesai"] * sr) + 1] ** 2))) if x is not None and len(x) else 1
        strengths.append((i in chosen, e * min(1.4, len(plain(k["teks"])) / 5), i))
    picked = []
    for chosen_, _, i in sorted(strengths, reverse=True):
        t = words[i]["mulai"] + 0.3 * (words[i]["selesai"] - words[i]["mulai"])
        if chosen_ or all(abs(t - q) > 0.95 for q in picked):
            picked.append(t)
    return [round(t + t0, 3) for t in sorted(picked)]


# ---------------------------------------------------------------- laying out time
def default_pause(text: str) -> float:
    e = text.rstrip(" \"'”’)")
    return 0.55 if e.endswith(("...", "…")) else 0.3 if e.endswith((".", "!", "?")) else 0.16


def _random(*k):
    from random import Random
    return Random("/".join(map(str, k))).random()


def compile_plan(A: dict, voices: dict, P: dict | None = None) -> dict:
    """direction + audio per line -> plan. voices[(i, j)] = (x, sr, words, warnings)."""
    P = P or library()
    cards = dict(character_name(t) for t in A["tokoh"])
    names = list(cards)
    t, rooms, clips, sounds, warnings, line_map = 0.35, [], [], [], [], []
    music = [{"t": 0.0, "lagu": A.get("musik", "tanpa")}]
    set_, mood = A.get("set"), A.get("suasana", "sore")
    positions, emotion, props = {}, {}, {}
    eaten: set[str] = set()
    vid = A.get("id", "video")
    for i, s in enumerate(A["adegan"]):
        new_set = s.get("set") or set_
        new_mood = s.get("suasana") or A.get("suasana", "sore")
        if new_set != set_ and i:
            positions, props = {}, {}
        set_, mood = new_set, new_mood
        positions = {**positions, **(s.get("posisi") or {})}
        entering = _entering(s, names, positions)
        continues = bool(rooms) and not entering and new_set == rooms[-1]["set"] and new_mood == rooms[-1]["suasana"] and not s.get("posisi") and not s.get("benda") and not s.get("modul") and not s.get("hadap") and not s.get("jam")
        emotion = {**emotion, **(s.get("emosi") or {})}
        props = {**{n: b for n, b in props.items() if n not in eaten}, **(s.get("benda") or {})}  # what was eaten does not reappear
        eaten = {x["benda"] for b in s["baris"] for x in b.get("aksi") or [] if x.get("lakukan") == "makan" and x.get("benda")}
        if not continues:
            if rooms:
                rooms[-1]["sampai"] = round(t, 3)
            door = _door(_set_points(set_)) if _set_points(set_) else None
            present = [n for n in names if positions.get(n, "luar") != "luar" or n in entering]
            rooms.append({"id": f"{vid}-{len(rooms)}", "seed": f"{vid}/{len(rooms)}", "mulai": round(t, 3) if rooms else 0.0, "gaya": A.get("gaya", "utama@1"), "set": set_, **({"pintu": door} if door else {}), "suasana": mood, "fps": 30, "ukuran": A.get("ukuran", [1080, 1920]),
                          "tokoh": [{"nama": n, "kartu": cards[n], "di": door if n in entering else positions[n], **({"muncul": 1e9} if n in entering else {}), "emosi": emotion.get(n, "netral"), **({"hadap": s["hadap"][n]} if n in (s.get("hadap") or {}) else {}), "kejadian": [], "ucapan": [], "tekanan": []} for n in present],
                          "benda": [{"nama": n, **b} for n, b in props.items()], **({"jam": clock} if (clock := s.get("jam") or A.get("jam")) else {}), "kamera": [], "subtitle": [], "kartu": [], "modul": [m if isinstance(m, dict) else {"nama": m} for m in s.get("modul") or []]})
        elif s.get("emosi"):
            for n, e in s["emosi"].items():
                q = next((x for x in rooms[-1]["tokoh"] if x["nama"] == n), None)
                if q:
                    q["kejadian"].append({"t": round(t, 3), "lakukan": "emosi", "jadi": e})
        R = rooms[-1]
        if "musik" in s:
            music.append({"t": round(t, 3) if i else 0.0, "lagu": s["musik"]})
        T = {x["nama"]: x for x in R["tokoh"]}
        speaker = None
        last_shot = None
        for j, b in enumerate(s["baris"]):
            text, who = b.get("teks", ""), b.get("tokoh")
            start = t
            if b.get("sela") and j:
                start = max(t - 0.55, 0)
            words, x, sr = [], None, 1
            if text:
                x, sr, words, line_warnings = voices[(i, j)]
                warnings += [f"adegan[{i}].baris[{j}]: {q}" for q in line_warnings]
                clips.append({"t": round(start, 3), "kunci": [i, j], "tokoh": who})
                duration = len(x) / sr
                speaker_track = T[who]
                speaker_track["ucapan"] += mouth_shapes(words, start, x, sr)
                speaker_track["tekanan"] += stresses(words, {find_word(text, k) for k in b.get("tekan") or []}, start, x, sr)
                if A.get("subtitle", True):
                    R["subtitle"] += split_subtitles(words, start)
                if b.get("emosi") and emotion.get(who) != b["emosi"]:
                    speaker_track["kejadian"].append({"t": round(max(0, start - 0.14), 3), "lakukan": "emosi", "jadi": b["emosi"]})
                    emotion[who] = b["emosi"]
            else:
                duration = float(b["diam"])
            line_map.append({"di": f"adegan[{i}].baris[{j}]", "mulai": round(start, 3), "selesai": round(start + duration, 3), "tokoh": who, "teks": text, "kata": [{**k, "mulai": round(k["mulai"] + start, 3), "selesai": round(k["selesai"] + start, 3)} for k in words]})

            def time_of(a):
                d = float(a.get("tunda", 0))
                for w in TIMING_KEYS:
                    if w in a and words:
                        k = words[find_word(text, str(a[w]))]
                        return start + d + {"pada_kata": k["mulai"] - 0.06, "sebelum_kata": k["mulai"] - 0.4, "sesudah_kata": k["selesai"] + 0.04}[w]
                return start + d
            turning = set()
            for a in b.get("aksi") or []:
                n = a.get("siapa", who)
                e = {k: v for k, v in a.items() if k not in (*TIMING_KEYS, "siapa", "tunda")}
                if isinstance(e["lakukan"], str) and e["lakukan"] in P["gerak"]:
                    e["lakukan"] = P["gerak"][e["lakukan"]]
                e["t"] = round(max(0.0, time_of(a)), 3)
                T[n]["kejadian"].append(e)
                if e["lakukan"] in ("nengok", "lirik", "hadap", "jalan", "tunjuk", "ambil", "taruh", "beri"):
                    turning.add(n)
                if e["lakukan"] == "emosi":
                    emotion[n] = e["jadi"]
                if e["lakukan"] == "jalan":  # without words, the line does not end before the character is halfway there
                    if T[n].get("muncul") == 1e9:
                        T[n]["muncul"] = round(e["t"] - 0.02, 3)
                    positions[n] = "luar" if e["ke"] == "luar" else e["ke"] if (_set_points(set_).get(e["ke"]) or {}).get("jenis") in ("berdiri", "duduk") else positions[n]
                if e["lakukan"] == "duduk" and e.get("di"):
                    positions[n] = e["di"]
            for a in b.get("musik") or []:
                music.append({"t": round(max(0.0, time_of(a)), 3), "lakukan": a["lakukan"], **({"lagu": a["lagu"]} if "lagu" in a else {})})
            for a in b.get("bunyi") or []:
                sounds.append({"t": round(max(0.0, time_of(a)), 3), "nama": a["nama"], "kuat": a.get("kuat", 1.0)})
            # listeners turn to the speaker after varying delays; the speaker looks at the person spoken to
            if text:
                ke = b.get("kepada") or (speaker if speaker and speaker != who else next((n for n in T if n != who and positions.get(n, "luar") != "luar"), "kamera"))
                if who not in turning and (speaker != who or b.get("kepada")):
                    T[who]["kejadian"].append({"t": round(max(0, start - 0.1), 3), "lakukan": "nengok", "ke": ke})
                if speaker != who:
                    for n in T:
                        if n not in (who, *turning):
                            T[n]["kejadian"].append({"t": round(start + 0.16 + 0.34 * _random(vid, i, j, n), 3), "lakukan": "nengok", "ke": who})
                # listeners react in the middle and at the end of a sentence, unless the direction already gives them an action on this line
                busy = {a.get("siapa", who) for a in b.get("aksi") or []}
                for n in T:
                    if n != who and n not in busy and duration > 1.0 and positions.get(n, "luar") != "luar":
                        for ke_, u in enumerate((0.45, 0.95) if duration > 2.6 else (0.9,)):
                            if _random(vid, i, j, n, "simak", ke_) < 0.8:
                                T[n]["kejadian"].append({"t": round(start + duration * u + 0.25 * _random(vid, i, j, n, ke_), 3), "lakukan": "_simak", "rasa": emotion.get(n, "netral")})
            # camera
            if "kamera" in b:
                k, _ = parse_camera(b["kamera"], list(T), list(props))
                k["gerak"] = b.get("gerak_kamera", k.get("gerak", "potong"))
            else:
                k = _default_camera(R, T, who, j, speaker, last_shot, b)
            if k:
                tk = start - 0.1 if R["kamera"] else R["mulai"]
                if k["bidik"] == "lebar" and who:
                    k["bicara"] = who
                R["kamera"].append({"t": round(max(R["mulai"], tk), 3), **k})
                last_shot = k
                # the wide shot is long enough to introduce the place; the rest of the sentence moves to the speaker so the face is readable
                moving = any(e.get("lakukan") in ("jalan", "lompat", "duduk", "berdiri") for e in b.get("aksi") or [])
                if k["bidik"] == "lebar" and words and len(T) > 1 and not moving and not k.get("tetap"):
                    switch_at = next((q["mulai"] for q in words[1:] if q["mulai"] >= 1.0), None)
                    if switch_at and duration - switch_at >= 0.9:
                        last_shot = {"bidik": "sedang", "siapa": who, "gerak": "potong"}
                        R["kamera"].append({"t": round(start + switch_at - 0.06, 3), **last_shot})
            if text:
                speaker = who
            last = start + duration + (float(b["jeda"]) if "jeda" in b else default_pause(text) if text else 0)
            for a in b.get("kartu") or []:
                m = round(max(R["mulai"], time_of(a)), 3)
                _place_card(R["kartu"], a, m, m + a["lama"] if "lama" in a else last)
            t = last
    for k in rooms[-1]["kartu"]:  # a card that reaches the end closes the video; it does not vanish before the last frame
        if k["sampai"] >= t - 0.05:
            k["sampai"] = round(t + 1, 3)
    t += 0.45
    rooms[-1]["sampai"] = round(t, 3)
    for R in rooms:
        R["durasi"] = round(t, 3)
        for x in R["tokoh"]:
            x["kejadian"].sort(key=lambda e: e["t"])
        if not R["kamera"]:
            R["kamera"] = [{"t": R["mulai"], "bidik": "lebar"}]
        if A.get("subtitle", True):
            for a, b in zip(R["subtitle"], R["subtitle"][1:]):
                a["sampai"] = min(a["sampai"], b["t"])
    return {"id": vid, "judul": A.get("judul", vid), "fps": 30, "ukuran": A.get("ukuran", [1080, 1920]), "durasi": round(t, 3), "musik": music, "ruang": rooms, "klip": clips, "bunyi": sounds, "baris": line_map, "peringatan": warnings}


def _set_points(name_set: str) -> dict:
    return _load(ROOT / "set" / name_set / "set.json")["titik"]


def _default_camera(R, T, who, j, speaker, prev, b):
    """Safe choice when the agent names no camera: introduce the room, then follow whoever speaks."""
    people = list(T)
    if j == 0:
        return {"bidik": "dua", "siapa": people[:2], "gerak": "potong"} if len(people) > 1 else {"bidik": "sedang", "siapa": people[0], "gerak": "potong"}
    if who and who != speaker:
        size = "sedang" if prev and prev.get("bidik") == "dekat" and _random(R["seed"], j) < 0.45 else "dekat"
        return {"bidik": size, "siapa": who, "gerak": "potong"}
    return None


def summarise(R: dict) -> dict:
    return {"durasi": R["durasi"], "ruang": len(R["ruang"]), "baris": len(R["baris"]), "peringatan": R["peringatan"][:5]}


