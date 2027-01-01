"""Titik berhenti untuk pemilik (SPEC-014). Keadaannya di video/<id>/tinjauan.json.

Agen: serahkan, jawab. Pemilik lewat aplikasi: catat, ulangi, putuskan, ganti_mode.
"""
import difflib
import hashlib
import json
import os
import shutil
import time
from contextlib import contextmanager

from .environment import AKAR
from .suggest import pilihan
from .music import nama_musik
from .video import folder, lihat, muat, siapkan, tempel_suara, tulis

TAHAP = {"cerita": "Cerita", "papan": "Papan cerita", "draf": "Draf"}
MODE = {"penuh": ["cerita", "papan", "draf"], "ringkas": ["cerita", "draf"], "bebas": []}
PUTARAN = 3


@contextmanager
def _ubah(id_: str):
    """Baca, ubah, simpan tanpa bertabrakan dengan proses lain."""
    k = folder(id_) / "tinjauan.kunci"
    for _ in range(200):
        try:
            os.close(os.open(k, os.O_CREAT | os.O_EXCL))
            break
        except (FileExistsError, PermissionError):
            try:
                if time.time() - k.stat().st_mtime > 20:  # sisa proses yang mati
                    k.unlink(missing_ok=True)
            except OSError:
                pass
            time.sleep(0.05)
    else:
        raise RuntimeError("tinjauan sedang dipakai proses lain. Coba lagi")
    try:
        T = baca(id_)
        yield T
        tulis(folder(id_) / "tinjauan.json", T)
    finally:
        k.unlink(missing_ok=True)


def baca(id_: str) -> dict:
    f = folder(id_) / "tinjauan.json"
    return json.loads(f.read_text("utf8")) if f.is_file() else {"mode": "", "tahap": {}, "versi": [], "catatan": []}


def pastikan(id_: str, mode: str = "ringkas") -> bool:
    """Pasang titik tinjau bila belum ada. True bila baru dipasang."""
    if baca(id_)["mode"]:
        return False
    ganti_mode(id_, mode)
    return True


def ganti_mode(id_: str, mode: str) -> dict:
    if mode not in MODE:
        raise ValueError(f'mode "{mode}" tidak ada. {pilihan(mode, MODE)}')
    with _ubah(id_) as T:
        T["mode"] = mode
    return T


def sidik(id_: str, tahap: str) -> str:
    """Berubah bila hal yang disetujui berubah. Cerita: kata-katanya saja. Lainnya: semua yang membentuk gambar dan suara."""
    A, h = muat(id_), hashlib.sha256()
    if tahap == "cerita":
        h.update(json.dumps([A.get("set"), A["tokoh"], [[s.get("set"), [[b.get("tokoh"), b.get("teks")] for b in s["baris"]]] for s in A["adegan"]]], ensure_ascii=False).encode())
        return h.hexdigest()[:20]
    d, nama = folder(id_), lambda t: t if isinstance(t, str) else (t.get("kartu") or t.get("id") or "")
    berkas = [d / "arahan.json", d / "rencana.json", *(AKAR / "characters" / f"{nama(t)}.json" for t in A["tokoh"]), *(AKAR / "set" / s / "set.json" for s in sorted({A.get("set") or "", *(x.get("set") or "" for x in A["adegan"])} - {""})),
              AKAR / "styles" / f"{A.get('gaya', 'utama@1')}.json", AKAR / "library/emotions.json", AKAR / "stage/sound.py", AKAR / "stage/music.py", AKAR / "stage/songs.py", AKAR / "assets/music/index.json", *sorted((AKAR / "music").glob("*.*")), *sorted((AKAR / "engine").glob("*.js"))]
    for f in berkas:
        h.update(f.name.encode() + (f.read_bytes() if f.is_file() else b"-"))
    return h.hexdigest()[:20]


def menunggu(T: dict) -> str:
    """Tahap yang sedang di tangan pemilik, atau kosong."""
    return next((n for n, v in T["tahap"].items() if v["status"] == "menunggu"), "")


def terbuka(T: dict) -> list[dict]:
    return [c for c in T["catatan"] if c["status"] == "terbuka"]


def pernah(T: dict, tahap: str) -> bool:
    return bool(T["tahap"].get(tahap, {}).get("disetujui"))


def sah(id_: str, T: dict, tahap: str = "draf") -> bool:
    v = T["tahap"].get(tahap, {})
    return v.get("status") == "setuju" and v.get("sidik") == sidik(id_, tahap)


def jaga(id_: str, langkah: str) -> None:
    """Hentikan agen yang melangkahi pemilik. langkah: arahan, suara, draf, final."""
    T = baca(id_)
    perlu = MODE.get(T["mode"], [])
    if not perlu:
        return
    m = menunggu(T)
    if m:
        raise ValueError(f"{TAHAP[m]} sedang ditinjau pemilik. Berhenti di sini dan jangan mengubah apa pun sampai pemilik menjawab")
    if langkah in ("suara", "draf") and "cerita" in perlu and not pernah(T, "cerita"):
        raise ValueError(f"cerita belum disetujui pemilik. Panggil serahkan(id='{id_}', tahap='cerita'), lalu berhenti")
    if langkah == "draf" and "papan" in perlu and not pernah(T, "papan"):
        raise ValueError(f"papan cerita belum disetujui pemilik. Setelah suara('buat'), panggil serahkan(id='{id_}', tahap='papan'), lalu berhenti")
    if langkah == "final" and not sah(id_, T):
        alasan = "sudah berubah sejak disetujui" if pernah(T, "draf") else "belum disetujui pemilik"
        raise ValueError(f"draf {alasan}. Render draf lagi, panggil serahkan(id='{id_}', tahap='draf'), lalu berhenti")


def _baris(A: dict) -> list[tuple[str, str]]:
    return [(f"{i}.{j}", json.dumps(b, ensure_ascii=False, sort_keys=True)) for i, s in enumerate(A["adegan"]) for j, b in enumerate(s["baris"])]


def beda(lama: dict, baru: dict) -> list[dict]:
    """Baris yang ditambah, diubah, atau dihapus. Sisipan di tengah tidak membuat semua baris sesudahnya dianggap berubah."""
    a, b = _baris(lama), _baris(baru)
    hasil = []
    for jenis, a0, a1, b0, b1 in difflib.SequenceMatcher(None, [x[1] for x in a], [x[1] for x in b], autojunk=False).get_opcodes():
        if jenis == "equal":
            continue
        for k in range(max(a1 - a0, b1 - b0)):
            ka, kb = a0 + k < a1, b0 + k < b1
            hasil.append({"jenis": "diubah" if ka and kb else "ditambah" if kb else "dihapus", "baris": b[b0 + k][0] if kb else "", "dulu": a[a0 + k][0] if ka else ""})
    return hasil


def serahkan(id: str, tahap: str) -> dict:
    """Serahkan hasil kepada pemilik lalu berhenti bekerja. tahap: cerita, papan, draf."""
    id_ = id
    pastikan(id_)
    T = baca(id_)
    perlu = MODE[T["mode"]]
    if tahap not in TAHAP:
        raise ValueError(f'tahap "{tahap}" tidak ada. {pilihan(tahap, TAHAP)}')
    if tahap not in perlu:
        raise ValueError(f"mode {T['mode']} tidak meninjau {tahap}. " + (f"Tahapnya: {', '.join(perlu)}" if perlu else "Lanjutkan sampai render('final')"))
    jaga(id_, {"cerita": "arahan", "papan": "suara", "draf": "draf"}[tahap])
    belum = [c for c in terbuka(T)]
    if belum:
        raise ValueError("catatan pemilik belum dijawab: " + "; ".join(f"no {c['no']} ({c['isi'][:60]})" for c in belum[:6]) + ". Perbaiki, lalu jawab_catatan(id, no, jawaban) untuk tiap nomor")
    d, A = folder(id_), muat(id_)
    if tahap != "cerita":
        R, seg = d / "rencana.json", (d / "arahan.json").stat().st_mtime
        if not R.is_file() or R.stat().st_mtime < seg or not (d / "audio.wav").is_file():
            raise ValueError("suara belum dibuat untuk arahan terbaru. Panggil suara('buat') dulu")
        if tahap == "draf" and (not (d / "draf.mp4").is_file() or (d / "draf.mp4").stat().st_mtime < R.stat().st_mtime):
            raise ValueError("draf belum dirender untuk arahan terbaru. Panggil render(mode='draf') dulu")
    v = d / "versi"
    v.mkdir(exist_ok=True)
    n = len(T["versi"]) + 1
    lalu = T["versi"][-1]["n"] if T["versi"] else 0
    ubah = beda(json.loads((v / f"{lalu}-arahan.json").read_text("utf8")), A) if lalu else []
    minta = {c["baris"] for c in T["catatan"] if c["status"] == "dijawab"}
    semua = any(c["status"] == "dijawab" and not c["baris"] for c in T["catatan"])  # catatan untuk seluruh video boleh menyentuh baris mana pun
    for u in ubah:
        u["diminta"] = semua or u["baris"] in minta or u["dulu"] in minta
    tulis(v / f"{n}-arahan.json", A)
    if tahap == "draf":
        shutil.copyfile(d / "draf.mp4", v / f"{n}.mp4")
        shutil.copyfile(d / "rencana.json", v / f"{n}-rencana.json")
    if tahap == "papan":
        R = muat(id_, "rencana.json")
        F = lihat(id_, [b["mulai"] + (b["selesai"] - b["mulai"]) * 0.55 for b in R["baris"]], lembar=False)["frame"]
        (v / f"{n}-papan").mkdir(exist_ok=True)
        for i, f in enumerate(F):
            from PIL import Image
            Image.open(f).convert("RGB").resize((360, 640)).save(v / f"{n}-papan" / f"{i}.jpg", quality=86)
    with _ubah(id_) as T:
        T["versi"].append({"n": n, "tahap": tahap, "pada": time.time(), "berubah": ubah})
        T["tahap"][tahap] = {**T["tahap"].get(tahap, {}), "status": "menunggu", "sidik": sidik(id_, tahap), "versi": n}
    return {"diserahkan": tahap, "versi": n, "baris_berubah": ubah, "langkah_berikutnya": "BERHENTI. Pemilik sedang meninjau. Jawab singkat tanpa memanggil alat lagi"}


def jawab_catatan(id: str, no: int, jawaban: str) -> dict:
    """Jawab satu catatan pemilik setelah diperbaiki: apa yang diubah, atau kenapa tidak bisa."""
    if not str(jawaban).strip():
        raise ValueError("jawaban kosong. Tulis apa yang diubah, atau kenapa tidak bisa")
    with _ubah(id) as T:
        c = next((c for c in terbuka(T) if c["no"] == int(no)), None)
        if not c:
            raise ValueError(f"catatan no {no} tidak ada atau sudah dijawab. Yang terbuka: {[c['no'] for c in terbuka(T)]}")
        c["status"] = "dijawab"
        c["riwayat"].append({"dari": "agen", "isi": str(jawaban)[:600], "pada": time.time()})
    sisa = [c["no"] for c in terbuka(T)]
    return {"dijawab": int(no), "sisa": sisa, "langkah_berikutnya": f"Kerjakan catatan no {sisa[0]}" if sisa else "Bila sudah dirender, serahkan() tahap yang sama lagi"}


# ------------------------------------------------------------- pemilik
def catat(id_: str, isi: str, baris: str = "", t: float | None = None) -> dict:
    isi = (isi or "").strip()
    if not isi:
        raise ValueError("catatan masih kosong")
    A = muat(id_)
    if baris and baris not in {k for k, _ in _baris(A)}:
        raise ValueError(f'baris "{baris}" tidak ada')
    with _ubah(id_) as T:
        m = menunggu(T)
        if not m:
            raise ValueError("belum ada yang diserahkan agen untuk ditinjau")
        c = {"no": max((c["no"] for c in T["catatan"]), default=0) + 1, "tahap": m, "baris": baris, "t": t, "isi": isi[:1000], "status": "terbuka", "putaran": 1, "riwayat": []}
        T["catatan"].append(c)
    return c


def hapus(id_: str, no: int) -> dict:
    with _ubah(id_) as T:
        if not menunggu(T):
            raise ValueError("catatan sudah dikirim ke agen dan tidak bisa dihapus")
        sisa = [c for c in T["catatan"] if not (c["no"] == no and c["status"] == "terbuka" and not c["riwayat"])]
        if len(sisa) == len(T["catatan"]):
            raise ValueError("catatan itu tidak bisa dihapus")
        T["catatan"] = sisa
    return {"dihapus": no}


def ulangi(id_: str, no: int, isi: str = "") -> dict:
    """Perbaikan agen belum beres menurut pemilik."""
    with _ubah(id_) as T:
        if not menunggu(T):
            raise ValueError("agen masih bekerja. Tunggu sampai ia menyerahkan hasil berikutnya")
        c = next((c for c in T["catatan"] if c["no"] == no and c["status"] == "dijawab"), None)
        if not c:
            raise ValueError("catatan itu belum dijawab agen")
        c["riwayat"].append({"dari": "pemilik", "isi": (isi or "Belum beres").strip()[:600], "pada": time.time()})
        c["status"] = "mentok" if c["putaran"] >= PUTARAN else "terbuka"
        c["putaran"] += c["status"] == "terbuka"
    return c


def buka_draf(id_: str) -> dict:
    """Pemilik sendiri meminta meninjau draf yang sudah ada; ceritanya dianggap sudah dibaca."""
    pastikan(id_)
    T = baca(id_)
    if "draf" not in MODE[T["mode"]]:
        ganti_mode(id_, "ringkas")
    with _ubah(id_) as T:
        for n in ("cerita", "papan"):
            T["tahap"].setdefault(n, {}).update({"status": "setuju", "disetujui": T["tahap"].get(n, {}).get("disetujui") or time.time()})
    return serahkan(id_, "draf")


def putuskan(id_: str, setuju: bool) -> dict:
    with _ubah(id_) as T:
        m = menunggu(T)
        if not m:
            raise ValueError("tidak ada yang menunggu keputusan")
        if setuju:
            if sidik(id_, m) != T["tahap"][m]["sidik"]:
                raise ValueError("isi video berubah setelah diserahkan. Minta agen menyerahkan ulang, supaya yang disetujui sama dengan yang ditonton")
            T["tahap"][m] |= {"status": "setuju", "disetujui": time.time()}
            for c in T["catatan"]:
                c["status"] = "selesai"
        else:
            if not terbuka(T):
                raise ValueError("tulis minimal satu catatan supaya agen tahu apa yang harus diperbaiki")
            T["tahap"][m]["status"] = "perbaiki"
            for c in T["catatan"]:
                if c["status"] == "dijawab":  # tidak diulangi berarti sudah beres
                    c["status"] = "selesai"
    return T


def ganti_musik(id_: str, lagu: str) -> dict:
    """Pemilik mengganti musik sendiri: suara dicampur ulang dan ditempel ke video yang ada. Tanpa agen, tanpa menggambar ulang."""
    if lagu not in nama_musik():
        raise ValueError(f'musik "{lagu}" tidak ada. {pilihan(lagu, nama_musik())}')
    d, A, T = folder(id_), muat(id_), baca(id_)
    R = d / "rencana.json"
    segar = lambda n: (d / n).is_file() and R.is_file() and (d / n).stat().st_mtime >= R.stat().st_mtime >= (d / "arahan.json").stat().st_mtime
    berkas, tadi_sah = [n for n in ("draf.mp4", "final.mp4") if segar(n)], [t for t in T["tahap"] if t != "cerita" and R.is_file() and sah(id_, T, t)]
    A["musik"] = lagu
    for s in A["adegan"]:
        s.pop("musik", None)
        for b in s["baris"]:
            for m in b.get("musik") or []:
                m.pop("lagu", None)  # saat berhenti dan masuknya tetap; lagunya ikut pilihan pemilik
    tulis(d / "arahan.json", A)
    if R.is_file():
        siapkan(id_)
        for n in berkas:
            tempel_suara(id_, n)
    with _ubah(id_) as T:
        m = menunggu(T)
        for t in {*tadi_sah, *([m] if m else [])}:
            T["tahap"][t]["sidik"] = sidik(id_, t)
        if m:
            n = T["tahap"][m]["versi"]
            tulis(d / "versi" / f"{n}-arahan.json", A)
            if m == "draf" and "draf.mp4" in berkas:
                shutil.copyfile(d / "draf.mp4", d / "versi" / f"{n}.mp4")
                shutil.copyfile(R, d / "versi" / f"{n}-rencana.json")
    return {"musik": lagu, "ditempel": berkas}


def untuk_agen(id_: str) -> tuple[dict, str]:
    """Ringkasan tinjauan untuk mulai(id), dan langkah berikutnya bila tinjauan menentukannya."""
    T = baca(id_)
    if not MODE.get(T["mode"]):
        return {}, ""
    d, B = folder(id_), terbuka(T)
    ada = (d / "arahan.json").is_file()
    isi = dict(_baris(muat(id_))) if ada else {}
    info = {"mode": T["mode"], "catatan_pemilik": [{"no": c["no"], "baris": c["baris"] or "seluruh video", "catatan": c["isi"], **({"lanjutan": [r["isi"] for r in c["riwayat"] if r["dari"] == "pemilik"]} if c["putaran"] > 1 else {}), **({"isi_baris_sekarang": json.loads(isi[c["baris"]])} if c["baris"] in isi else {})} for c in B]}
    m, waktu = menunggu(T), lambda n: (d / n).stat().st_mtime if (d / n).is_file() else 0
    if m:
        return info, f"BERHENTI. Pemilik sedang meninjau {TAHAP[m].lower()}"
    if B:
        ke = B[0]["tahap"]
        return info, "Ubah hanya baris yang dicatat dengan tulis_arahan(id, {baris baru}, baris='...'), " + {"cerita": "", "papan": "lalu suara('buat'), ", "draf": "lalu suara('buat'), render('draf'), periksa(), "}[ke] + f"lalu jawab_catatan untuk tiap nomor, lalu serahkan(tahap='{ke}')"
    if not ada:
        return info, ""
    if not pernah(T, "cerita"):
        return info, "serahkan(tahap='cerita'), lalu berhenti"
    if waktu("rencana.json") < waktu("arahan.json") or not waktu("audio.wav"):
        return info, "suara('buat')"
    if "papan" in MODE[T["mode"]] and not pernah(T, "papan"):
        return info, "serahkan(tahap='papan'), lalu berhenti"
    if waktu("draf.mp4") < waktu("rencana.json"):
        return info, "render('draf')"
    return info, "render('final')" if sah(id_, T) else "periksa(), perbaiki temuan, lalu serahkan(tahap='draf')"
