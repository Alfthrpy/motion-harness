"""Memeriksa arahan dari agen dan mengubahnya menjadi rencana berdetik (SPEC-008)."""
import json
import re
from pathlib import Path

import numpy as np

from .environment import AKAR
from .music import PERINTAH, nama_musik
from .suggest import pilihan
from .voice.timing import pecah, polos

TEMPO = ("lambat", "normal", "cepat")
BIDIK1 = ("sangat_dekat", "dekat", "sedang", "penuh")
GERAK_KAM = ("potong", "geser", "lembut", "dorong", "tarik", "diam")
KE_BEBAS = ("kiri", "kanan", "atas", "bawah", "kamera", "depan")
ISI_BARIS = {"tokoh", "teks", "emosi", "kepada", "tempo", "jeda", "diam", "tekan", "ejaan", "kamera", "gerak_kamera", "aksi", "sela", "bunyi", "musik", "kartu"}
ISI_ADEGAN = {"niat", "set", "suasana", "posisi", "emosi", "hadap", "benda", "baris", "modul", "musik", "jam"}
ISI_ATAS = {"id", "judul", "gaya", "set", "suasana", "suara", "tokoh", "adegan", "musik", "naskah", "cerita", "subtitle", "ukuran", "jam"}
_KARTU = {"jenis", "lama", "tunda", "pada_kata", "sebelum_kata", "sesudah_kata", "warna", "sorot", "merek", "logo", "alamat"}
ISI_KARTU = {"ponsel": _KARTU | {"label", "ketik", "tombol", "hasil", "cap", "tiap"}, "penutup": _KARTU | {"oleh", "teks", "gambar", "tidur", "catatan"}}
WAKTU = ("pada_kata", "sebelum_kata", "sesudah_kata")


def _muat(jalur: Path):
    return json.loads(jalur.read_text("utf8"))


def pustaka() -> dict:
    """Semua nama yang boleh dipakai saat ini."""
    benda = re.findall(r"^  ([a-z_]+): \[", (AKAR / "engine/props.js").read_text("utf8"), re.M)
    from .sound import BUNYI
    return {
        "tokoh": sorted(f.stem for f in (AKAR / "characters").glob("*@*.json")), "set": sorted(f.parent.name for f in (AKAR / "set").glob("*@*/set.json")),
        "gaya": sorted(f.stem for f in (AKAR / "styles").glob("*@*.json")), "modul": sorted(f.stem for f in (AKAR / "modules").glob("*.js")),
        "aksi": _muat(AKAR / "library/actions.json"), "emosi": _muat(AKAR / "library/emotions.json"), "benda": benda, "bunyi": list(BUNYI),
        "gerak": {f.stem: _muat(f) for f in (AKAR / "library/gestures").glob("*.json")}}


class GalatArahan(ValueError):
    def __init__(self, galat: list[str], batas: int = 10):
        self.galat = galat
        lebih = f"\n(dan {len(galat) - batas} lagi; perbaiki ini dulu)" if len(galat) > batas else ""
        super().__init__("Arahan belum bisa dipakai:\n- " + "\n- ".join(galat[:batas]) + lebih)


def nama_tokoh(t) -> tuple[str, str]:
    if isinstance(t, dict):
        k = str(t.get("kartu", ""))
        return t.get("nama") or k.split("@")[0], k
    return str(t).split("@")[0], str(t)


def urai_kamera(k, tokoh: list[str], benda: list[str]):
    """"dekat_raka" -> {bidik, siapa}. Mengembalikan (kamera, galat)."""
    if isinstance(k, dict):
        b = k.get("bidik")
        if b not in (*BIDIK1, "dua", "bahu", "lebar", "benda", "bebas"):
            return None, f'bidik "{b}" tidak ada. {pilihan(b, [*BIDIK1, "dua", "bahu", "lebar", "benda", "bebas"])}'
        for s in [k.get("siapa") or []] if isinstance(k.get("siapa"), str) else [k.get("siapa") or []][0]:
            if s not in tokoh:
                return None, f'siapa "{s}" tidak ada di video ini. {pilihan(s, tokoh)}'
        return dict(k), None
    k = str(k)
    if k == "lebar":
        return {"bidik": "lebar"}, None
    for b in BIDIK1:
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            return ({"bidik": b, "siapa": s}, None) if s in tokoh else (None, f'tokoh "{s}" tidak ada di video ini. {pilihan(s, tokoh)}')
    for b in ("dua", "bahu"):
        if k.startswith(b + "_"):
            s = k[len(b) + 1:]
            if len(tokoh) < 2:
                return None, f'"{k}" perlu dua tokoh yang hadir di adegan ini; yang punya posisi: {", ".join(tokoh) or "belum ada. Isi posisi di adegan"}'
            for x in tokoh:
                if s.startswith(x + "_") and s[len(x) + 1:] in tokoh:
                    return {"bidik": b, "siapa": [x, s[len(x) + 1:]]}, None
            return None, f'"{k}" perlu dua tokoh, misalnya {b}_{tokoh[0]}_{tokoh[-1]}'
    if k.startswith("benda_"):
        return ({"bidik": "benda", "benda": k[6:]}, None) if k[6:] in benda else (None, f'benda "{k[6:]}" tidak ada di adegan ini. {pilihan(k[6:], benda)}')
    contoh = ["lebar", *(f"{b}_{t}" for t in tokoh for b in BIDIK1), *(f"dua_{a}_{b}" for a in tokoh for b in tokoh if a != b), *(f"bahu_{a}_{b}" for a in tokoh for b in tokoh if a != b)]
    return None, f'"{k}" tidak dikenal. {pilihan(k, contoh)}'


def cari_kata(teks: str, kata: str) -> int | None:
    """Letak kata di teks; "pulang#2" berarti kemunculan kedua. Frasa beberapa kata diwakili kata pertamanya."""
    nomor = 1
    m = re.match(r"^(.*)#(\d+)$", kata)
    if m:
        kata, nomor = m[1], int(m[2])
    semua, cari = [polos(k) for k in pecah(teks)["tampil"]], [polos(k) for k in kata.split() if polos(k)]
    if not cari:
        return None
    ada = [i for i in range(len(semua)) if semua[i:i + len(cari)] == cari]
    return ada[nomor - 1] if len(ada) >= nomor else None


def periksa(A: dict, P: dict | None = None) -> list[str]:
    P = P or pustaka()
    g: list[str] = []
    if not isinstance(A, dict):
        return ["arahan harus berupa satu objek JSON"]

    def asing(di, d, boleh):
        for k in d:
            if k not in boleh:
                g.append(f'{di}: "{k}" tidak dikenal. {pilihan(k, sorted(boleh), "Yang ada", 20)}')

    asing("arahan", A, ISI_ATAS)
    for k, daftar in (("gaya", P["gaya"]),):
        if A.get(k, "utama@1") not in daftar:
            g.append(f'{k}: "{A.get(k)}" tidak ada. {pilihan(A.get(k), daftar)}')
    if not A.get("tokoh"):
        g.append(f'tokoh: isi minimal satu, misalnya ["raka@1"]. {pilihan("", P["tokoh"])}')
    nama = []
    for i, t in enumerate(A.get("tokoh") or []):
        n, k = nama_tokoh(t)
        nama.append(n)
        if k not in P["tokoh"]:
            g.append(f'tokoh[{i}]: "{k}" tidak ada. {pilihan(k, P["tokoh"])}. Tokoh baru dibuat dengan alat buat tokoh')
    if len(set(nama)) < len(nama):
        g.append('tokoh: ada nama yang sama. Pakai {"nama": "penjaga2", "kartu": "penjaga@1"}')
    g += _periksa_musik("musik", A.get("musik", "tanpa"))
    if not A.get("adegan"):
        g.append("adegan: isi minimal satu adegan berisi baris")
        return g
    gaya = _muat(AKAR / "styles" / f"{A.get('gaya', 'utama@1')}.json") if A.get("gaya", "utama@1") in P["gaya"] else {"suasana": {}}
    lalu_set, lalu_benda, lalu_posisi = A.get("set"), {}, {}
    for i, s in enumerate(A["adegan"]):
        di = f"adegan[{i}]"
        if not isinstance(s, dict):
            g.append(f"{di}: harus berupa objek")
            continue
        asing(di, s, ISI_ADEGAN)
        st = s.get("set") or lalu_set
        su = s.get("suasana") or A.get("suasana", "sore")
        titik, jenis = {}, {}
        if st not in P["set"]:
            g.append(f'{di}.set: "{st}" tidak ada. {pilihan(st, P["set"])}. Set baru dibuat dengan alat buat set')
        else:
            D = _muat(AKAR / "set" / st / "set.json")
            titik, jenis = D["titik"], {k: v["jenis"] for k, v in D["titik"].items()}
        if gaya["suasana"] and su not in gaya["suasana"]:
            g.append(f'{di}.suasana: "{su}" tidak ada. {pilihan(su, gaya["suasana"])}')
        if st != lalu_set:
            lalu_benda, lalu_posisi = {}, {}
        lalu_set = st
        if "musik" in s:
            g += _periksa_musik(f"{di}.musik", s["musik"])
        for dj, d in ((di, s), ("arahan", A if not i else {})):
            if "jam" in d and not re.fullmatch(r"([01]?\d|2[0-3]):[0-5]\d", str(d["jam"])):
                g.append(f'{dj}.jam: tulis seperti "08:40"')
        if not s.get("niat"):
            g.append(f"{di}.niat: tulis satu kalimat, apa yang diinginkan tokoh di adegan ini")
        benda = dict(lalu_benda)
        for n, b in (s.get("benda") or {}).items():
            if not isinstance(b, dict):
                g.append(f'{di}.benda.{n}: tulis {{"jenis": "gelas", "di": "atas_meja"}}')
                continue
            if b.get("jenis") not in P["benda"]:
                g.append(f'{di}.benda.{n}.jenis: "{b.get("jenis")}" tidak ada. {pilihan(b.get("jenis"), P["benda"])}')
            if b.get("dipegang"):
                if b["dipegang"] not in nama:
                    g.append(f'{di}.benda.{n}.dipegang: "{b["dipegang"]}" tidak ada. {pilihan(b["dipegang"], nama)}')
            elif titik and b.get("di") not in titik:
                taruh = [k for k, v in jenis.items() if v == "taruh"]
                g.append(f'{di}.benda.{n}.di: "{b.get("di")}" tidak ada di {st}. {pilihan(b.get("di"), taruh or titik)}')
            benda[n] = b
        lalu_benda = benda
        pos = {**lalu_posisi, **(s.get("posisi") or {})}
        for n, q in (s.get("posisi") or {}).items():
            if n not in nama:
                g.append(f'{di}.posisi: "{n}" bukan tokoh video ini. {pilihan(n, nama)}')
            elif q != "luar" and titik and (q not in titik or jenis[q] not in ("berdiri", "duduk")):
                g.append(f'{di}.posisi.{n}: "{q}" tidak bisa ditempati di {st}. {pilihan(q, [k for k, v in jenis.items() if v in ("berdiri", "duduk")])}')
        if titik:
            masuk = _masuk(s, nama, pos)
            hadir = [n for n in nama if pos.get(n, "luar") != "luar" or n in masuk]
            if not hadir:
                g.append(f"{di}.posisi: tentukan tempat tokoh, misalnya {{\"{nama[0] if nama else 'raka'}\": \"{next((k for k, v in jenis.items() if v == 'berdiri'), '')}\"}}. {pilihan('', [k for k, v in jenis.items() if v in ('berdiri', 'duduk')])}")
            pakai = [q for q in pos.values() if q != "luar"]
            for q in {q for q in pakai if pakai.count(q) > 1}:
                g.append(f'{di}.posisi: titik "{q}" dipakai lebih dari satu tokoh')
        else:
            hadir = nama
        keluar, jalan_lagi = {}, set()
        for j, b in enumerate(s.get("baris") or []):
            for a in (b.get("aksi") or []) if isinstance(b, dict) else []:
                if isinstance(a, dict) and a.get("lakukan") == "jalan" and a.get("ke") == "luar":
                    keluar.setdefault(a.get("siapa", b.get("tokoh")), j)
        for j, b in enumerate(s.get("baris") or []):
            if not isinstance(b, dict) or not titik:
                continue
            for n in {b.get("tokoh"), *(a.get("siapa") for a in b.get("aksi") or [] if isinstance(a, dict))} - {None}:
                if n in masuk and j < masuk[n]:
                    g.append(f'{di}.baris[{j}]: {n} masih di luar. Ia masuk di baris {masuk[n]}; pindahkan aksi jalan masuknya ke sini atau lebih awal')
                elif n in keluar and j > keluar[n] and n not in jalan_lagi:
                    jalan_lagi.add(n)
                    g.append(f"{di}.baris[{j}]: {n} sudah keluar di baris {keluar[n]}. Untuk masuk lagi, mulai adegan baru")
        lalu_posisi = {**pos, **{n: next((a["ke"] for b in s["baris"] for a in b.get("aksi") or [] if a.get("siapa", b.get("tokoh")) == n and a.get("lakukan") == "jalan" and a.get("ke") in titik), _pintu(titik)) for n in masuk}, **dict.fromkeys(keluar, "luar")} if titik and not g else pos
        for n, e in (s.get("emosi") or {}).items():
            if n not in nama:
                g.append(f'{di}.emosi: "{n}" bukan tokoh video ini. {pilihan(n, nama)}')
            if e not in P["emosi"]:
                g.append(f'{di}.emosi.{n}: "{e}" tidak ada. {pilihan(e, P["emosi"], batas=20)}')
        for j, mo in enumerate(s.get("modul") or []):
            n = mo.get("nama") if isinstance(mo, dict) else mo
            if n not in P["modul"]:
                g.append(f'{di}.modul[{j}]: "{n}" tidak ada. {pilihan(n, P["modul"])}. Modul baru dibuat dengan alat buat modul')
        if not s.get("baris"):
            g.append(f'{di}.baris: kosong. Isi dialog, atau {{"diam": 1.5, "aksi": [...]}} untuk adegan tanpa kata')
        for j, b in enumerate(s.get("baris") or []):
            g += _periksa_baris(f"{di}.baris[{j}]", b, P, nama, hadir, titik, jenis, benda, asing, st)
    g += banding_naskah(A)
    return g


def _pintu(titik: dict) -> str:
    """Titik tempat orang masuk dan keluar: pintu, atau ujung jalan di set luar ruangan."""
    return next((n for n in ("pintu_masuk", "kiri_jauh", "kanan_jauh") if n in titik), None) or max((n for n, v in titik.items() if v["jenis"] == "berdiri"), key=lambda n: abs(titik[n]["pos"][0]))


def _masuk(s: dict, nama: list[str], pos: dict) -> dict[str, int]:
    """Tokoh yang mulai di luar lalu jalan ke dalam: nomor baris saat ia masuk."""
    h = {}
    for j, b in enumerate(s.get("baris") or []):
        for a in (b.get("aksi") or []) if isinstance(b, dict) else []:
            if isinstance(a, dict) and a.get("lakukan") == "jalan" and a.get("ke") != "luar":
                n = a.get("siapa", b.get("tokoh"))
                if n in nama and pos.get(n, "luar") == "luar":
                    h.setdefault(n, j)
    return h


def _periksa_baris(di, b, P, nama, hadir, titik, jenis, benda, asing, st):
    g = []
    if not isinstance(b, dict):
        return [f"{di}: harus berupa objek"]
    asing(di, b, ISI_BARIS)
    teks = b.get("teks", "")
    if not teks and "diam" not in b:
        g.append(f'{di}: isi "teks", atau "diam" dalam detik untuk baris tanpa kata')
    if "diam" in b and not (isinstance(b["diam"], (int, float)) and 0.1 <= b["diam"] <= 8):
        g.append(f"{di}.diam: isi detik antara 0.1 dan 8")
    if teks and len(teks) > 300:
        g.append(f"{di}.teks: {len(teks)} huruf. Pecah menjadi beberapa baris, maksimal 300")
    if teks and b.get("tokoh") not in hadir:
        t = b.get("tokoh")
        g.append(f'{di}.tokoh: "{t}" ' + ("belum punya posisi di adegan ini" if t in nama else f"tidak ada. {pilihan(t, hadir)}"))
    if b.get("emosi") and b["emosi"] not in P["emosi"]:
        g.append(f'{di}.emosi: "{b["emosi"]}" tidak ada. {pilihan(b["emosi"], P["emosi"], batas=20)}')
    if b.get("kepada") and b["kepada"] not in (*hadir, *KE_BEBAS, *titik):
        g.append(f'{di}.kepada: "{b["kepada"]}" tidak ada. {pilihan(b["kepada"], [*hadir, "kamera"])}')
    if b.get("tempo") and b["tempo"] not in TEMPO:
        g.append(f'{di}.tempo: "{b["tempo"]}" tidak ada. {pilihan(b["tempo"], TEMPO)}')
    if "jeda" in b and not (isinstance(b["jeda"], (int, float)) and 0 <= b["jeda"] <= 5):
        g.append(f"{di}.jeda: isi detik antara 0 dan 5")
    for k in b.get("tekan") or []:
        if cari_kata(teks, k) is None:
            g.append(f'{di}.tekan: "{k}" tidak ada di teks. {pilihan(polos(k), [polos(x) for x in teks.split()])}')
    if "kamera" in b:
        _, e = urai_kamera(b["kamera"], hadir, list(benda))
        if e:
            g.append(f"{di}.kamera: {e}")
    if b.get("gerak_kamera") and b["gerak_kamera"] not in GERAK_KAM:
        g.append(f'{di}.gerak_kamera: "{b["gerak_kamera"]}" tidak ada. {pilihan(b["gerak_kamera"], GERAK_KAM)}')
    musik = b.get("musik") or []
    if not isinstance(musik, list) or not all(isinstance(m, dict) for m in musik):
        g.append(f'{di}.musik: harus daftar perintah, misalnya [{{"lakukan": "henti", "sebelum_kata": "..."}}]. Musik untuk satu adegan ditulis di adegan: "musik": "lucu"')
        musik = []
    for n, m in enumerate(musik):
        if m.get("lakukan") not in PERINTAH:
            g.append(f'{di}.musik[{n}].lakukan: "{m.get("lakukan")}" tidak ada. {pilihan(m.get("lakukan"), PERINTAH)}')
        if "lagu" in m:
            g += _periksa_musik(f"{di}.musik[{n}].lagu", m["lagu"])
    daftar = [(f"{di}.aksi[{n}]", a, True) for n, a in enumerate(b.get("aksi") or [])] + [(f"{di}.bunyi[{n}]", a, False) for n, a in enumerate(b.get("bunyi") or [])] + [(f"{di}.musik[{n}]", a, None) for n, a in enumerate(musik)]
    kartu = b.get("kartu") or []
    if not isinstance(kartu, list):
        g.append(f'{di}.kartu: harus daftar, misalnya [{{"jenis": "ponsel", "merek": "...", "ketik": "..."}}]')
        kartu = []
    for n, k in enumerate(kartu):
        daftar.append((f"{di}.kartu[{n}]", k, None))
        g += _periksa_kartu(f"{di}.kartu[{n}]", k) if isinstance(k, dict) else []
    for da, a, aksi in daftar:
        if not isinstance(a, dict):
            g.append(f"{da}: harus berupa objek, misalnya " + ('{"lakukan": "angguk", "pada_kata": "..."}' if aksi else '{"nama": "gelas", "pada_kata": "..."}'))
            continue
        for w in WAKTU:
            if w in a:
                if not teks:
                    g.append(f"{da}.{w}: baris ini tidak punya teks; pakai tunda (detik dari awal baris)")
                elif cari_kata(teks, str(a[w])) is None:
                    semua = [polos(x) for x in teks.split()]
                    g.append(f'{da}.{w}: "{a[w]}" tidak ada di teks. {pilihan(polos(str(a[w]).split("#")[0]), semua, "Kata yang ada")}')
        if aksi is None:
            continue
        if not aksi:
            if a.get("nama") not in P["bunyi"]:
                g.append(f'{da}.nama: "{a.get("nama")}" tidak ada. {pilihan(a.get("nama"), P["bunyi"], batas=30)}')
            continue
        siapa = a.get("siapa", b.get("tokoh"))
        if siapa not in hadir:
            g.append(f'{da}.siapa: "{siapa}" tidak ada di adegan ini. {pilihan(siapa, hadir)}')
        k = a.get("lakukan")
        if isinstance(k, dict):
            g += _periksa_rangkaian(f"{da}.lakukan", k)
            continue
        if k in P["gerak"]:
            continue
        if k not in P["aksi"]:
            g.append(f'{da}.lakukan: "{k}" tidak ada. {pilihan(k, [*P["aksi"], *P["gerak"]], batas=40)}. Bila memang belum ada, rangkai sendiri: {{"nama": "...", "langkah": [{{"lama": 0.3, "badan": {{"miring": 10}}}}]}}')
            continue
        for w in P["aksi"][k]["wajib"]:
            if w not in a:
                g.append(f'{da}: "{k}" perlu "{w}" ({P["aksi"][k]["isi"][w]})')
        ke = a.get("ke")
        if ke is not None:
            boleh = [*nama, *titik, *benda] + (list(KE_BEBAS) if k not in ("jalan", "beri") else [])
            if k == "beri":
                boleh = [n for n in hadir if n != siapa]
            if k == "jalan":
                boleh = [*hadir, *(t for t, v in jenis.items() if v in ("berdiri", "duduk", "taruh")), *benda, "luar"]
            if ke not in boleh:
                g.append(f'{da}.ke: "{ke}" tidak ada{" di " + st if st else ""}. {pilihan(ke, boleh, batas=20)}')
        if k == "duduk" and a.get("di") and jenis.get(a["di"]) != "duduk":
            g.append(f'{da}.di: "{a["di"]}" bukan tempat duduk. {pilihan(a["di"], [t for t, v in jenis.items() if v == "duduk"])}')
        if k == "taruh" and a.get("di") and jenis.get(a["di"]) != "taruh":
            g.append(f'{da}.di: "{a["di"]}" bukan tempat menaruh. {pilihan(a["di"], [t for t, v in jenis.items() if v == "taruh"])}')
        if a.get("benda") is not None and a["benda"] not in benda:
            g.append(f'{da}.benda: "{a["benda"]}" belum ada di adegan. {pilihan(a["benda"], benda)}. Tambahkan di adegan.benda')
        if k == "emosi" and a.get("jadi") not in P["emosi"]:
            g.append(f'{da}.jadi: "{a.get("jadi")}" tidak ada. {pilihan(a.get("jadi"), P["emosi"], batas=20)}')
    return g


BAGIAN = {"kepala": {"putar": 100, "angkat": 43, "miring": 34}, "badan": {"putar": 360, "miring": 86, "condong": 51, "naik": 2, "jongkok": 1, "geser": 2, "gepeng": 0.35},
          "tangan_kiri": {"samping": 1, "atas": 1, "depan": 1}, "tangan_kanan": {"samping": 1, "atas": 1, "depan": 1},
          "wajah": {k: 1.5 for k in ("kelopak", "senyum", "alis", "alis_miring", "alis_beda", "belalak", "sipit", "pipi", "keringat", "gelombang", "mulut_miring", "lebar", "buka", "bulat", "tatap_y")}}
KUALITAS = ("biasa", "lembut", "berat", "ragu", "tersentak", "pegas")


def _periksa_musik(di: str, m) -> list[str]:
    from .songs import SUASANA
    N = nama_musik()
    return [] if m in N else [f'{di}: "{m}" tidak ada. {pilihan(m, ["tanpa", *SUASANA])}. Lagu tertentu: cari musik']


def _periksa_kartu(di: str, k: dict) -> list[str]:
    if k.get("jenis") not in ISI_KARTU:
        return [f'{di}.jenis: "{k.get("jenis")}" tidak ada. {pilihan(k.get("jenis"), ISI_KARTU)}']
    boleh = ISI_KARTU[k["jenis"]]
    g = [f'{di}: "{n}" tidak dikenal. {pilihan(n, sorted(boleh), "Yang ada", 20)}' for n in k if n not in boleh]
    for n in ("teks", "hasil"):
        if n in k and not (isinstance(k[n], list) and 0 < len(k[n]) <= 6 and all(isinstance(x, str) for x in k[n])):
            g.append(f"{di}.{n}: isi daftar 1 sampai 6 kalimat pendek")
    for n in ("logo", "gambar"):
        j = k.get(n)
        if j is not None:
            f = (AKAR / str(j)).resolve()
            if not f.is_relative_to(AKAR / "assets") or not f.is_file() or f.suffix not in (".svg", ".png", ".jpg", ".webp"):
                g.append(f'{di}.{n}: "{j}" tidak ada. Simpan gambar svg, png, jpg, atau webp di folder assets/brands/')
    for n in ("warna", "sorot"):
        if n in k and not re.fullmatch(r"#[0-9a-fA-F]{6}", str(k[n])):
            g.append(f'{di}.{n}: tulis seperti "#2c3a9e"')
    if "lama" in k and not (isinstance(k["lama"], (int, float)) and 0.5 <= k["lama"] <= 15):
        g.append(f"{di}.lama: isi detik antara 0.5 dan 15")
    return g


def _pasang_kartu(daftar: list[dict], k: dict, mulai: float, selesai: float) -> None:
    """Kartu sejenis yang bersambung menjadi satu, sehingga layar ponsel tidak keluar-masuk tiap baris."""
    isi = {n: v for n, v in k.items() if n not in (*WAKTU, "tunda", "lama")}
    lalu = daftar[-1] if daftar else None
    if lalu and lalu["jenis"] == k["jenis"] and mulai - lalu["sampai"] < 0.5:
        lalu.update(isi, sampai=round(selesai, 3))
    else:
        lalu = {**isi, "t": round(mulai, 3), "sampai": round(selesai, 3)}
        daftar.append(lalu)
    if "hasil" in k:
        lalu["hasil_t"] = round(mulai, 3)


def _periksa_rangkaian(di, r):
    """Rangkaian bebas: bagian tubuh, waktu, kualitas. Batasnya fisik, bukan selera."""
    g = []
    L = r.get("langkah")
    if not isinstance(L, list) or not L:
        return [f'{di}.langkah: isi minimal satu langkah, misalnya [{{"lama": 0.3, "kepala": {{"miring": 15}}}}]']
    for i, l in enumerate(L):
        for k, v in l.items():
            if k in ("lama", "sesudah"):
                if not isinstance(v, (int, float)) or not 0 <= v <= 6:
                    g.append(f"{di}.langkah[{i}].{k}: isi detik antara 0 dan 6")
            elif k == "kualitas":
                if v not in KUALITAS:
                    g.append(f'{di}.langkah[{i}].kualitas: "{v}" tidak ada. {pilihan(v, KUALITAS)}')
            elif k not in BAGIAN:
                g.append(f'{di}.langkah[{i}]: bagian "{k}" tidak ada. {pilihan(k, [*BAGIAN, "lama", "sesudah", "kualitas"])}')
            elif not isinstance(v, dict):
                g.append(f'{di}.langkah[{i}].{k}: tulis misalnya {{"{next(iter(BAGIAN[k]))}": 0.5}}')
            else:
                for n, x in v.items():
                    if n not in BAGIAN[k]:
                        g.append(f'{di}.langkah[{i}].{k}: "{n}" tidak ada. {pilihan(n, BAGIAN[k], batas=16)}')
                    elif not isinstance(x, (int, float)) or abs(x) > BAGIAN[k][n]:
                        g.append(f"{di}.langkah[{i}].{k}.{n}: {x} di luar batas -{BAGIAN[k][n]} sampai {BAGIAN[k][n]}")
    return g


_SAMA = str.maketrans({"’": "'", "‘": "'", "“": '"', "”": '"', "–": "-", "—": "-"})


def _baku(t: str) -> list[str]:
    """Menyamakan bentuk tanda baca yang setara (kutip lurus/lengkung, elipsis); kata dan nadanya tetap dibandingkan persis."""
    return [k for k in t.translate(_SAMA).replace("…", "...").split() if k != "-"]


def _dialog(naskah: str) -> list[tuple[str, str]]:
    """Naskah pemilik: "NAMA: kalimat" per baris. Baris lain dianggap keterangan."""
    return [(m[1].strip().lower().replace(" ", "_"), " ".join(m[2].split())) for m in re.finditer(r"^\s*([\w .]{1,30}?)\s*(?:\([^)]*\))?\s*:\s*(\S.*)$", naskah, re.M)]


_BARIS_DIALOG = re.compile(r"^\s*([\w .]{1,30}?)\s*(?:\([^)]*\))?\s*:\s*(\S.*)$", re.M)


def nomori_naskah(naskah: str) -> str:
    """Naskah untuk agen: tiap dialog diberi nomor, sehingga agen menunjuk baris dan tidak menyalin kalimatnya."""
    n = iter(range(1, 10 ** 6))
    return _BARIS_DIALOG.sub(lambda m: f"[{next(n)}] {m[0].strip()}", naskah)


def isi_naskah(A: dict) -> list[str]:
    """Ganti {"naskah": 12} dengan tokoh dan kalimat dari naskah. Mengembalikan galat; yang hilang dan berulang disebut sekaligus."""
    mau, pakai, g = _dialog(A.get("naskah") or ""), [], []
    for i, s in enumerate(A.get("adegan") or []):
        for j, b in enumerate((s.get("baris") or []) if isinstance(s, dict) else []):
            if not isinstance(b, dict) or "naskah" not in b:
                continue
            n = b["naskah"]
            if not isinstance(n, int) or not 1 <= n <= len(mau):
                g.append(f"adegan[{i}].baris[{j}].naskah: {n!r} tidak ada. Isi nomor 1 sampai {len(mau)}" if mau else f"adegan[{i}].baris[{j}].naskah: video ini tidak punya naskah pemilik; tulis tokoh dan teks")
                continue
            b.pop("naskah")
            b["tokoh"], b["teks"] = mau[n - 1]
            pakai.append(n)
    if pakai and not g and not any(b.get("teks") for s in A["adegan"] for b in s["baris"] if (b.get("tokoh"), b.get("teks")) not in mau):
        hilang, ganda = sorted(set(range(1, len(mau) + 1)) - set(pakai)), sorted({n for n in pakai if pakai.count(n) > 1})
        if hilang:
            g.append(f"nomor naskah yang belum dipakai: {', '.join(map(str, hilang))}")
        if ganda:
            g.append(f"nomor naskah yang dipakai dua kali: {', '.join(map(str, ganda))}")
        if not hilang and not ganda and pakai != sorted(pakai):
            n = next(b for a, b in zip(pakai, pakai[1:]) if b < a)
            g.append(f"urutan naskah tidak boleh ditukar: nomor {n} terlambat")
    return g


def banding_naskah(A: dict) -> list[str]:
    """Dialog harus sama dengan naskah pemilik, kata demi kata."""
    if not A.get("naskah"):
        return []
    mau = _dialog(A["naskah"])
    if not mau:
        return ['naskah: tidak ada dialog yang terbaca. Tulis per baris: "NAMA: kalimat"']
    # satu kalimat naskah boleh dipecah menjadi beberapa baris arahan; yang dibandingkan adalah kata-kata berurutan
    a = [(k, n, i) for i, (n, t) in enumerate(mau) for k in _baku(t)]
    b = [(k, str(x.get("tokoh")), f"adegan[{i}].baris[{j}]") for i, s in enumerate(A["adegan"]) if isinstance(s, dict) for j, x in enumerate(s.get("baris") or []) if isinstance(x, dict) for k in _baku(str(x.get("teks") or ""))]
    for p, q in zip(a, b):
        if p[0] != q[0]:
            return [f'{q[2]}.teks: "{q[0]}" seharusnya "{p[0]}". Dialog naskah pemilik tidak boleh diubah: "{mau[p[2]][1]}"']
        if p[1] != q[1]:
            return [f'{q[2]}.tokoh: di naskah kalimat ini milik "{p[1]}", bukan "{q[1]}"']
    if len(a) > len(b):
        return [f'dialog naskah belum lengkap. Lanjutkan dari: "{mau[a[len(b)][2]][1]}"']
    if len(b) > len(a):
        return [f'{b[len(a)][2]}.teks: dialog ini tidak ada di naskah pemilik: "{b[len(a)][0]} ..."']
    return []


# ---------------------------------------------------------------- mulut dan subtitle
VOKAL = {"a": (0.92, 0.0), "e": (0.55, 0.0), "i": (0.36, -0.1), "o": (0.66, 0.85), "u": (0.4, 1.0)}
KATUP, GIGI = set("mbp"), set("fvw")


def bentuk_mulut(kata: list[dict], t0: float, x: np.ndarray | None = None, sr: int = 1) -> list[dict]:
    """Bentuk mulut per bunyi. Menutup rapat pada m, b, p dan saat hening; bukaan mengikuti tenaga suara."""
    tenaga = None
    if x is not None and len(x):
        n = max(1, sr // 100)
        m = len(x) // n
        tenaga = np.sqrt((x[:m * n].reshape(m, n) ** 2).mean(1)) if m else None
        puncak = float(np.percentile(tenaga, 92)) + 1e-6 if tenaga is not None else 1

    def kuat(t):
        if tenaga is None:
            return 1.0
        i = min(len(tenaga) - 1, max(0, int(t * 100)))
        return float(np.clip((tenaga[max(0, i - 2):i + 3].max() / puncak) ** 0.55, 0.25, 1.08))

    u = []
    akhir = -1.0
    for k in kata:
        a, b = k["mulai"], k["selesai"]
        if a - akhir > 0.09:
            if akhir >= 0:
                u.append((akhir + 0.05, 0, 0))
            u.append((a - 0.045, 0, 0))
        h = re.sub(r"[^a-z]", "", polos(k["teks"])) or "aa"  # angka dan simbol: buka-tutup biasa
        if h == "aa":
            h = "asala" * max(1, round((b - a) / 0.35))
        h = re.sub(r"ng|ny|kh|sy", "n", h)
        bobot = [1.0 if c in VOKAL else 0.62 for c in h]
        t, s = a, (b - a) / sum(bobot)
        for c, w in zip(h, bobot):
            d = w * s
            q = t + d * 0.5
            if c in VOKAL:
                u.append((q, VOKAL[c][0] * kuat(q), VOKAL[c][1]))
            elif c in KATUP:
                u += [(t + d * 0.22, 0, 0), (t + d * 0.78, 0, 0)]
            elif c in GIGI:
                u.append((q, 0.1, 0.25))
            else:
                u.append((q, 0.22 * kuat(q), 0.0))
            t += d
        akhir = b
    if u:
        u.append((akhir + 0.06, 0, 0))
    u.sort(key=lambda p: p[0])
    jadi = []
    for t, b, o in u:
        if jadi and t + t0 - jadi[-1]["t"] < 0.012:
            if b == 0:
                jadi[-1].update(buka=0, bulat=0)
            continue
        jadi.append({"t": round(t + t0, 3), "buka": round(b, 2), "bulat": round(o, 2)})
    return jadi


SAMBUNG = {"yang", "di", "ke", "dari", "dan", "atau", "tapi", "buat", "untuk", "sama", "dengan", "kalau", "karena", "supaya", "biar", "jadi", "terus", "pas", "waktu", "soalnya", "padahal", "sampai", "sebelum", "sesudah", "habis"}
LEKAT = SAMBUNG | {"tidak", "nggak", "gak", "jangan", "belum", "sudah", "udah", "mau", "bisa", "harus", "lagi", "akan", "se", "satu", "dua", "tiga", "jam", "bu", "pak", "mbah", "mas", "mbak", "si", "paling", "sangat", "para", "ini", "itu"} - {"lagi", "ini", "itu"}


def potong_subtitle(kata: list[dict], t0: float, maks_huruf: int = 24) -> list[dict]:
    """Potong per frasa: di tanda baca, sebelum kata sambung, dan seimbang. Tidak menyisakan satu kata pendek sendirian bila kalimatnya masih muat."""
    hasil, kalimat = [], [[]]
    for k in kata:
        if kalimat[-1] and k["mulai"] - kalimat[-1][-1]["selesai"] > 0.45:
            kalimat.append([])
        kalimat[-1].append(k)
        if re.search(r"[.?!…:;]$", k["teks"]):
            kalimat.append([])

    def panjang(a, b, K):
        return len(" ".join(q["teks"] for q in K[a:b]))
    for K in filter(None, kalimat):
        n = len(K)
        murah = [0.0] + [float("inf")] * n
        dari = [0] * (n + 1)
        for b in range(1, n + 1):
            for a in range(max(0, b - 6), b):
                p = panjang(a, b, K)
                if p > maks_huruf and b - a > 1:
                    continue
                c = murah[a] + 1.0 + ((maks_huruf * 0.75 - p) / maks_huruf) ** 2 * 2 + (1.5 if b - a == 1 and n > 1 and p < 9 else 0)
                if b < n:
                    akhir, awal = K[b - 1]["teks"], polos(K[b]["teks"])
                    c += -0.8 if akhir.endswith(",") else -0.3 if awal in SAMBUNG else 0.4
                    c += 1.2 if polos(akhir) in LEKAT else 0
                if c < murah[b]:
                    murah[b], dari[b] = c, a
        batas, b = [], n
        while b:
            batas.append((dari[b], b))
            b = dari[b]
        for a, b in reversed(batas):
            hasil.append({"t": round(K[a]["mulai"] + t0, 3), "sampai": round(K[b - 1]["selesai"] + t0, 3), "teks": " ".join(k["teks"] for k in K[a:b])})
    for a, b in zip(hasil, hasil[1:]):  # tahan sampai potongan berikutnya agar tidak berkedip
        a["sampai"] = b["t"] if b["t"] - a["sampai"] < 0.35 else round(a["sampai"] + 0.18, 3)
    if hasil:
        hasil[-1]["sampai"] = round(hasil[-1]["sampai"] + 0.22, 3)
    return hasil


def tekanan(kata: list[dict], pilih: set[int], t0: float, x=None, sr=1) -> list[float]:
    """Kata yang diberi penekanan gerak: yang diminta, ditambah kata bertenaga yang berjarak cukup."""
    kuat = []
    for i, k in enumerate(kata):
        e = float(np.sqrt(np.mean(x[int(k["mulai"] * sr):int(k["selesai"] * sr) + 1] ** 2))) if x is not None and len(x) else 1
        kuat.append((i in pilih, e * min(1.4, len(polos(k["teks"])) / 5), i))
    ambil = []
    for dipilih, _, i in sorted(kuat, reverse=True):
        t = kata[i]["mulai"] + 0.3 * (kata[i]["selesai"] - kata[i]["mulai"])
        if dipilih or all(abs(t - q) > 0.95 for q in ambil):
            ambil.append(t)
    return [round(t + t0, 3) for t in sorted(ambil)]


# ---------------------------------------------------------------- penyusunan waktu
def jeda_bawaan(teks: str) -> float:
    e = teks.rstrip(" \"'”’)")
    return 0.55 if e.endswith(("...", "…")) else 0.3 if e.endswith((".", "!", "?")) else 0.16


def _acak(*k):
    from random import Random
    return Random("/".join(map(str, k))).random()


def susun(A: dict, suara: dict, P: dict | None = None) -> dict:
    """arahan + audio tiap baris -> rencana. suara[(i, j)] = (x, sr, kata, peringatan)."""
    P = P or pustaka()
    kartu = dict(nama_tokoh(t) for t in A["tokoh"])
    nama = list(kartu)
    t, ruang, klip, bunyi, catatan, peta = 0.35, [], [], [], [], []
    musik = [{"t": 0.0, "lagu": A.get("musik", "tanpa")}]
    set_, suasana = A.get("set"), A.get("suasana", "sore")
    posisi, emosi, benda = {}, {}, {}
    habis: set[str] = set()
    vid = A.get("id", "video")
    for i, s in enumerate(A["adegan"]):
        baru_set = s.get("set") or set_
        baru_suasana = s.get("suasana") or A.get("suasana", "sore")
        if baru_set != set_ and i:
            posisi, benda = {}, {}
        masuk = _masuk(s, nama, posisi)
        sambung = bool(ruang) and not masuk and baru_set == ruang[-1]["set"] and baru_suasana == ruang[-1]["suasana"] and not s.get("posisi") and not s.get("benda") and not s.get("modul") and not s.get("hadap") and not s.get("jam")
        set_, suasana = baru_set, baru_suasana
        posisi = {**posisi, **(s.get("posisi") or {})}
        emosi = {**emosi, **(s.get("emosi") or {})}
        benda = {**{n: b for n, b in benda.items() if n not in habis}, **(s.get("benda") or {})}  # yang sudah dimakan tidak muncul lagi
        habis = {x["benda"] for b in s["baris"] for x in b.get("aksi") or [] if x.get("lakukan") == "makan" and x.get("benda")}
        if not sambung:
            if ruang:
                ruang[-1]["sampai"] = round(t, 3)
            pintu = _pintu(_titik(set_)) if _titik(set_) else None
            hadir = [n for n in nama if posisi.get(n, "luar") != "luar" or n in masuk]
            ruang.append({"id": f"{vid}-{len(ruang)}", "seed": f"{vid}/{len(ruang)}", "mulai": round(t, 3) if ruang else 0.0, "gaya": A.get("gaya", "utama@1"), "set": set_, **({"pintu": pintu} if pintu else {}), "suasana": suasana, "fps": 30, "ukuran": A.get("ukuran", [1080, 1920]),
                          "tokoh": [{"nama": n, "kartu": kartu[n], "di": pintu if n in masuk else posisi[n], **({"muncul": 1e9} if n in masuk else {}), "emosi": emosi.get(n, "netral"), **({"hadap": s["hadap"][n]} if n in (s.get("hadap") or {}) else {}), "kejadian": [], "ucapan": [], "tekanan": []} for n in hadir],
                          "benda": [{"nama": n, **b} for n, b in benda.items()], **({"jam": jam} if (jam := s.get("jam") or A.get("jam")) else {}), "kamera": [], "subtitle": [], "kartu": [], "modul": [m if isinstance(m, dict) else {"nama": m} for m in s.get("modul") or []]})
        elif s.get("emosi"):
            for n, e in s["emosi"].items():
                q = next((x for x in ruang[-1]["tokoh"] if x["nama"] == n), None)
                if q:
                    q["kejadian"].append({"t": round(t, 3), "lakukan": "emosi", "jadi": e})
        R = ruang[-1]
        if "musik" in s:
            musik.append({"t": round(t, 3) if i else 0.0, "lagu": s["musik"]})
        T = {x["nama"]: x for x in R["tokoh"]}
        pembicara = None
        bidik_lalu = None
        for j, b in enumerate(s["baris"]):
            teks, siapa = b.get("teks", ""), b.get("tokoh")
            mulai = t
            if b.get("sela") and j:
                mulai = max(t - 0.55, 0)
            kata, x, sr = [], None, 1
            if teks:
                x, sr, kata, per = suara[(i, j)]
                catatan += [f"adegan[{i}].baris[{j}]: {q}" for q in per]
                klip.append({"t": round(mulai, 3), "kunci": [i, j], "tokoh": siapa})
                lama = len(x) / sr
                pel = T[siapa]
                pel["ucapan"] += bentuk_mulut(kata, mulai, x, sr)
                pel["tekanan"] += tekanan(kata, {cari_kata(teks, k) for k in b.get("tekan") or []}, mulai, x, sr)
                if A.get("subtitle", True):
                    R["subtitle"] += potong_subtitle(kata, mulai)
                if b.get("emosi") and emosi.get(siapa) != b["emosi"]:
                    pel["kejadian"].append({"t": round(max(0, mulai - 0.14), 3), "lakukan": "emosi", "jadi": b["emosi"]})
                    emosi[siapa] = b["emosi"]
            else:
                lama = float(b["diam"])
            peta.append({"di": f"adegan[{i}].baris[{j}]", "mulai": round(mulai, 3), "selesai": round(mulai + lama, 3), "tokoh": siapa, "teks": teks, "kata": [{**k, "mulai": round(k["mulai"] + mulai, 3), "selesai": round(k["selesai"] + mulai, 3)} for k in kata]})

            def saat(a):
                d = float(a.get("tunda", 0))
                for w in WAKTU:
                    if w in a and kata:
                        k = kata[cari_kata(teks, str(a[w]))]
                        return mulai + d + {"pada_kata": k["mulai"] - 0.06, "sebelum_kata": k["mulai"] - 0.4, "sesudah_kata": k["selesai"] + 0.04}[w]
                return mulai + d
            menoleh = set()
            for a in b.get("aksi") or []:
                n = a.get("siapa", siapa)
                e = {k: v for k, v in a.items() if k not in (*WAKTU, "siapa", "tunda")}
                if isinstance(e["lakukan"], str) and e["lakukan"] in P["gerak"]:
                    e["lakukan"] = P["gerak"][e["lakukan"]]
                e["t"] = round(max(0.0, saat(a)), 3)
                T[n]["kejadian"].append(e)
                if e["lakukan"] in ("nengok", "lirik", "hadap", "jalan", "tunjuk", "ambil", "taruh", "beri"):
                    menoleh.add(n)
                if e["lakukan"] == "emosi":
                    emosi[n] = e["jadi"]
                if e["lakukan"] == "jalan":  # baris tidak selesai sebelum tokoh sampai setengah jalan bila tanpa kata
                    if T[n].get("muncul") == 1e9:
                        T[n]["muncul"] = round(e["t"] - 0.02, 3)
                    posisi[n] = "luar" if e["ke"] == "luar" else e["ke"] if (_titik(set_).get(e["ke"]) or {}).get("jenis") in ("berdiri", "duduk") else posisi[n]
                if e["lakukan"] == "duduk" and e.get("di"):
                    posisi[n] = e["di"]
            for a in b.get("musik") or []:
                musik.append({"t": round(max(0.0, saat(a)), 3), "lakukan": a["lakukan"], **({"lagu": a["lagu"]} if "lagu" in a else {})})
            for a in b.get("bunyi") or []:
                bunyi.append({"t": round(max(0.0, saat(a)), 3), "nama": a["nama"], "kuat": a.get("kuat", 1.0)})
            # pendengar menoleh ke pembicara dengan jeda yang berbeda-beda; pembicara menatap lawan bicaranya
            if teks:
                ke = b.get("kepada") or (pembicara if pembicara and pembicara != siapa else next((n for n in T if n != siapa and posisi.get(n, "luar") != "luar"), "kamera"))
                if siapa not in menoleh and (pembicara != siapa or b.get("kepada")):
                    T[siapa]["kejadian"].append({"t": round(max(0, mulai - 0.1), 3), "lakukan": "nengok", "ke": ke})
                if pembicara != siapa:
                    for n in T:
                        if n not in (siapa, *menoleh):
                            T[n]["kejadian"].append({"t": round(mulai + 0.16 + 0.34 * _acak(vid, i, j, n), 3), "lakukan": "nengok", "ke": siapa})
                # pendengar menanggapi di tengah dan akhir kalimat, kecuali arahan sudah memberinya aksi di baris ini
                sibuk = {a.get("siapa", siapa) for a in b.get("aksi") or []}
                for n in T:
                    if n != siapa and n not in sibuk and lama > 1.0 and posisi.get(n, "luar") != "luar":
                        for ke_, u in enumerate((0.45, 0.95) if lama > 2.6 else (0.9,)):
                            if _acak(vid, i, j, n, "simak", ke_) < 0.8:
                                T[n]["kejadian"].append({"t": round(mulai + lama * u + 0.25 * _acak(vid, i, j, n, ke_), 3), "lakukan": "_simak", "rasa": emosi.get(n, "netral")})
            # kamera
            if "kamera" in b:
                k, _ = urai_kamera(b["kamera"], list(T), list(benda))
                k["gerak"] = b.get("gerak_kamera", k.get("gerak", "potong"))
            else:
                k = _kamera_bawaan(R, T, siapa, j, pembicara, bidik_lalu, b)
            if k:
                tk = mulai - 0.1 if R["kamera"] else R["mulai"]
                if k["bidik"] == "lebar" and siapa:
                    k["bicara"] = siapa
                R["kamera"].append({"t": round(max(R["mulai"], tk), 3), **k})
                bidik_lalu = k
                # bidikan lebar cukup untuk mengenalkan tempat; sisa kalimat dipindah ke pembicara supaya wajahnya terbaca
                gerak = any(e.get("lakukan") in ("jalan", "lompat", "duduk", "berdiri") for e in b.get("aksi") or [])
                if k["bidik"] == "lebar" and kata and len(T) > 1 and not gerak and not k.get("tetap"):
                    ganti = next((q["mulai"] for q in kata[1:] if q["mulai"] >= 1.0), None)
                    if ganti and lama - ganti >= 0.9:
                        bidik_lalu = {"bidik": "sedang", "siapa": siapa, "gerak": "potong"}
                        R["kamera"].append({"t": round(mulai + ganti - 0.06, 3), **bidik_lalu})
            if teks:
                pembicara = siapa
            akhir = mulai + lama + (float(b["jeda"]) if "jeda" in b else jeda_bawaan(teks) if teks else 0)
            for a in b.get("kartu") or []:
                m = round(max(R["mulai"], saat(a)), 3)
                _pasang_kartu(R["kartu"], a, m, m + a["lama"] if "lama" in a else akhir)
            t = akhir
    for k in ruang[-1]["kartu"]:  # kartu yang sampai ke akhir menutup video, tidak hilang sebelum frame terakhir
        if k["sampai"] >= t - 0.05:
            k["sampai"] = round(t + 1, 3)
    t += 0.45
    ruang[-1]["sampai"] = round(t, 3)
    for R in ruang:
        R["durasi"] = round(t, 3)
        for x in R["tokoh"]:
            x["kejadian"].sort(key=lambda e: e["t"])
        if not R["kamera"]:
            R["kamera"] = [{"t": R["mulai"], "bidik": "lebar"}]
        if A.get("subtitle", True):
            for a, b in zip(R["subtitle"], R["subtitle"][1:]):
                a["sampai"] = min(a["sampai"], b["t"])
    return {"id": vid, "judul": A.get("judul", vid), "fps": 30, "ukuran": A.get("ukuran", [1080, 1920]), "durasi": round(t, 3), "musik": musik, "ruang": ruang, "klip": klip, "bunyi": bunyi, "baris": peta, "peringatan": catatan}


def _titik(nama_set: str) -> dict:
    return _muat(AKAR / "set" / nama_set / "set.json")["titik"]


def _kamera_bawaan(R, T, siapa, j, pembicara, lalu, b):
    """Pilihan aman bila agen tidak menyebut kamera: kenalkan ruang, lalu ikuti siapa yang bicara."""
    orang = list(T)
    if j == 0:
        return {"bidik": "dua", "siapa": orang[:2], "gerak": "potong"} if len(orang) > 1 else {"bidik": "sedang", "siapa": orang[0], "gerak": "potong"}
    if siapa and siapa != pembicara:
        ukuran = "sedang" if lalu and lalu.get("bidik") == "dekat" and _acak(R["seed"], j) < 0.45 else "dekat"
        return {"bidik": ukuran, "siapa": siapa, "gerak": "potong"}
    return None


def ringkas(R: dict) -> dict:
    return {"durasi": R["durasi"], "ruang": len(R["ruang"]), "baris": len(R["baris"]), "peringatan": R["peringatan"][:5]}


