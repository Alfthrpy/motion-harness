"""Alur satu video: arahan -> suara -> rencana -> bunyi -> lihat -> render. Semua keadaan ada di folder video/<id>/."""
import json
import os
import re
import subprocess
import sys
import threading
from pathlib import Path

from .direction import GalatArahan, isi_naskah, nama_tokoh, periksa, ringkas, susun
from .environment import AKAR, butuh

VIDEO = AKAR / "video"


def folder(id_: str) -> Path:
    if not re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", id_ or ""):
        raise ValueError(f'id "{id_}" tidak sah. Pakai huruf kecil, angka, - atau _')
    return VIDEO / id_


def muat(id_: str, nama: str = "arahan.json") -> dict:
    f = folder(id_) / nama
    if not f.is_file():
        raise ValueError(f"{f.relative_to(AKAR)} belum ada. " + ("Tulis arahannya dulu" if nama == "arahan.json" else f"Jalankan dulu: stage siapkan {id_}"))
    return json.loads(f.read_text("utf8"))


def tulis(f: Path, d) -> None:
    f.parent.mkdir(parents=True, exist_ok=True)
    t = f.with_suffix(".tmp")
    t.write_text(json.dumps(d, ensure_ascii=False, indent=1), "utf8")
    os.replace(t, f)


def simpan_arahan(id_: str, A: dict, jaga=None) -> dict:
    """Simpan hanya bila lolos pemeriksa. Galat dilempar sekaligus, paling banyak 10."""
    A = {**A, "id": id_}
    naskah = folder(id_) / "naskah.txt"
    if naskah.is_file():
        A["naskah"] = naskah.read_text("utf8")
    A = json.loads(json.dumps(A))  # yang diisi salinannya; tulisan agen tidak ikut berubah
    g = isi_naskah(A) or periksa(A)
    if g:
        raise GalatArahan(g)
    A.pop("naskah", None)
    if jaga:
        jaga(A)
    tulis(folder(id_) / "arahan.json", A)
    return A


def suara_tokoh(A: dict) -> tuple[str, int, dict[str, dict]]:
    s = A.get("suara", "dalang")
    s = {"penyedia": s} if isinstance(s, str) else s
    nama = s.get("penyedia", "dalang")
    hasil, galat = {}, []
    for t in A["tokoh"]:
        n, k = nama_tokoh(t)
        kartu = json.loads((AKAR / "characters" / f"{k}.json").read_text("utf8"))
        v = (s.get("tokoh") or {}).get(n) or (kartu.get("suara") or {}).get(nama)
        if not v:
            galat.append(f'{n}: belum punya suara {nama}. Pilih dengan: stage suara pilih {k} {nama} <suara>')
        hasil[n] = {"suara": v, "tempo": (kartu.get("suara") or {}).get("tempo", "normal"), "ejaan": A.get("ejaan") or {}}
    if galat:
        raise ValueError("\n".join(galat))
    return nama, int(s.get("batas_karakter", 2000)), hasil


def baris_suara(A: dict) -> tuple[str, int, list]:
    nama, batas, v = suara_tokoh(A)
    hasil, emosi = [], {}
    for i, s in enumerate(A["adegan"]):
        emosi.update(s.get("emosi") or {})
        for j, b in enumerate(s["baris"]):
            if not b.get("teks"):
                continue
            n = b["tokoh"]
            emosi[n] = b.get("emosi") or emosi.get(n, "netral")
            hasil.append(((i, j), {"teks": b["teks"], "suara": v[n]["suara"], "emosi": emosi[n], "tempo": b.get("tempo") or v[n]["tempo"], "ejaan": b.get("ejaan") or {}, "tekan": [re.sub(r"#\d+$", "", k) for k in b.get("tekan") or []]}))
    return nama, batas, hasil


def node(*arg, lapor=None) -> dict:
    galat = []
    with subprocess.Popen([butuh("node"), str(AKAR / "tools/render.mjs"), *map(str, arg)], stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, encoding="utf8", cwd=AKAR) as p:
        baca = threading.Thread(target=lambda: [(galat.append(x.rstrip()), lapor and lapor(x.rstrip())) for x in p.stderr])
        baca.start()
        keluar = p.stdout.read()
        baca.join()
    if p.returncode:
        raise RuntimeError(([x for x in galat if x] or ["render gagal"])[-1].removeprefix("GALAT: "))
    return json.loads(keluar.strip().splitlines()[-1])


def siapkan(id_: str) -> dict:
    """Suara, rencana, bunyi dari gerak, dan campuran. Aman diulang; yang tidak berubah diambil dari simpanan."""
    from .sound import campur
    from .voice import buat
    A = muat(id_)
    g = periksa(A)
    if g:
        raise GalatArahan(g)
    d = folder(id_)
    nama, batas, baris = baris_suara(A)
    hasil = dict(zip([k for k, _ in baris], buat(nama, [b for _, b in baris], batas))) if baris else {}
    R = susun(A, hasil)
    tulis(d / "rencana.json", R)
    lap = node(d, "--laporan")
    L = json.loads((d / "laporan.json").read_text("utf8"))
    audio = campur(R, hasil, L["bunyi"], d / "audio.wav")
    R["peringatan"] += lap["peringatan"]
    if (audio["musik_saat_dialog_db"] or -99) > -12:
        R["peringatan"].append(f"musik hanya {-audio['musik_saat_dialog_db']} dB di bawah dialog; kata bisa tertutup")
    tulis(d / "rencana.json", R)
    return {**ringkas(R), "peringatan": R["peringatan"][:8], "audio": audio, "penyedia": nama}


def tempel_suara(id_: str, berkas: str) -> None:
    """Ganti suara di MP4 tanpa menggambar ulang."""
    d = folder(id_)
    t = d / f"{berkas}.baru.mp4"
    p = subprocess.run([butuh("ffmpeg"), "-v", "error", "-y", "-i", str(d / berkas), "-i", str(d / "audio.wav"), "-map", "0:v", "-map", "1:a", "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(t)], capture_output=True, text=True)
    if p.returncode:
        t.unlink(missing_ok=True)
        raise RuntimeError(f"ffmpeg: {p.stderr[:300]}")
    t.replace(d / berkas)


def _rencana(id_: str) -> dict:
    """Rencana yang masih cocok dengan arahannya; yang basi menampilkan gambar lama tanpa tanda apa pun."""
    d = folder(id_)
    R = muat(id_, "rencana.json")
    if (d / "arahan.json").is_file() and (d / "arahan.json").stat().st_mtime > (d / "rencana.json").stat().st_mtime:
        raise ValueError(f"arahan {id_} berubah setelah suara dibuat. Panggil suara('buat') dulu")
    return R


def lihat(id_: str, waktu: list[float] | None = None, baris: str | None = None, lembar: bool = True) -> dict:
    """Render beberapa frame dan gabungkan menjadi satu lembar kecil berlabel waktu."""
    from PIL import Image, ImageDraw

    from .factory.textures import huruf
    R = _rencana(id_)
    if baris:
        b = next((x for x in R["baris"] if x["di"] == baris or x["di"].replace("adegan[", "").replace("].baris[", ".").rstrip("]") == baris), None)
        if not b:
            raise ValueError(f'baris "{baris}" tidak ada. Contoh: 0.2 untuk adegan 0 baris 2')
        n = 6
        waktu = [b["mulai"] + (b["selesai"] - b["mulai"] + 0.25) * i / (n - 1) for i in range(n)]
    if not waktu:
        waktu = [(b["mulai"] + b["selesai"]) / 2 for b in R["baris"]]
        if len(waktu) > 12:
            waktu = [waktu[round(i * (len(waktu) - 1) / 11)] for i in range(12)]
    waktu = [round(min(max(0, t), R["durasi"] - 0.04), 2) for t in waktu]
    h = node(folder(id_), "--lihat", ",".join(map(str, waktu)))
    if not lembar:
        return h
    w = 270
    G = [Image.open(f).convert("RGB") for f in h["frame"]]
    G = [g.resize((w, round(g.height * w / g.width))) for g in G]
    k = min(6, len(G))
    L = Image.new("RGB", (k * (w + 6), -(-len(G) // k) * (G[0].height + 6)), "#1d1a22")
    t_ = ImageDraw.Draw(L)
    for i, (g, t) in enumerate(zip(G, waktu)):
        x, y = i % k * (w + 6), i // k * (g.height + 6)
        L.paste(g, (x, y))
        t_.rectangle([x, y, x + 66, y + 26], fill="#1d1a22")
        t_.text((x + 6, y + 1), f"{t:.2f}", font=huruf(18), fill="#ffd05c")
    f = folder(id_) / "lembar.jpg"
    L.save(f, quality=88)
    return {"lembar": str(f), "waktu": waktu, "peringatan": h["peringatan"]}


def render(id_: str, mode: str = "draf", dari: float | None = None, sampai: float | None = None) -> dict:
    _rencana(id_)
    a = [folder(id_), "--mode", mode]
    for k, v in (("--dari", dari), ("--sampai", sampai)):
        if v is not None:
            a += [k, v]
    return node(*a, lapor=lambda x: print(x, file=sys.stderr, flush=True))  # kemajuan, dibaca dari log
