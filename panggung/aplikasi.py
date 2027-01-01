"""Aplikasi lokal (SPEC-016): server kecil di 127.0.0.1 untuk membuat dan meninjau video. Halamannya di aplikasi/."""
import json
import mimetypes
import os
import re
import subprocess
import sys
import threading
import time
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote, urlsplit

from . import agen, alat, lingkungan, llm, musik, tinjauan, video
from .lagu import LAGU, SUASANA
from .lingkungan import AKAR
from .saran import pilihan
from .suara import PENYEDIA

HALAMAN = AKAR / "aplikasi"
CUPLIKAN = AKAR / "out/cuplikan"
HURUF = {"badan": "atkinson-hyperlegible-next-latin-wght-normal.woff2", "600": "baloo-2-latin-600-normal.woff2", "800": "baloo-2-latin-800-normal.woff2"}
BOLEH = re.compile(r"(draf|final)\.mp4|audio\.wav|poster\.jpg|versi/\d+\.mp4|versi/\d+-papan/\d+\.jpg")
KUNCI = ("LLM_API_KEY", "LLM_BASE_URL", "LLM_MODEL", "ELEVENLABS_API_KEY")
RAHASIA = ("LLM_API_KEY", "ELEVENLABS_API_KEY")
_kelengkapan: list = []
_gembok = threading.Lock()


# ------------------------------------------------------------- pekerjaan latar
def _kerja(id_: str) -> dict:
    f = video.folder(id_) / "kerja.json"
    K = json.loads(f.read_text("utf8")) if f.is_file() else {}
    return K if K and alat._hidup(K["pid"]) else {}


def _jalankan(id_: str, apa: str, *perintah: str) -> None:
    with _gembok:
        if _kerja(id_):
            raise ValueError("video ini masih dikerjakan")
        d = video.folder(id_)
        with (d / "kerja.log").open("w", encoding="utf8") as f:
            p = subprocess.Popen([sys.executable, "-m", "panggung", *perintah], stdout=f, stderr=subprocess.STDOUT, cwd=AKAR, start_new_session=os.name != "nt", env={**os.environ, "PYTHONIOENCODING": "utf8"})
        alat._ANAK[p.pid] = p
        video.tulis(d / "kerja.json", {"pid": p.pid, "apa": apa, "mulai": time.time()})


def _hentikan(id_: str) -> None:
    K = _kerja(id_)
    p = alat._ANAK.get(K.get("pid"))
    if not K:
        return
    if not p and not (os.name != "nt" and "panggung" in _perintah(K["pid"]) and id_ in _perintah(K["pid"])):
        raise ValueError("pekerjaan ini dimulai sebelum aplikasi dibuka ulang. Tunggu sampai selesai")
    if os.name == "nt":
        subprocess.run(["taskkill", "/T", "/F", "/PID", str(K["pid"])], capture_output=True)
    else:
        import signal
        os.killpg(K["pid"], signal.SIGTERM)  # grup sendiri: agen, node, dan peramban rendernya
    if p:
        p.wait(20)
    r = alat.AKAR / "out/kerja" / f"render-{id_}-draf.json"  # render agen berjalan di grup terpisah
    if r.is_file():
        q = json.loads(r.read_text("utf8"))
        if os.name != "nt" and alat._hidup(q["pid"]) and id_ in _perintah(q["pid"]):
            os.killpg(q["pid"], signal.SIGTERM)
        r.unlink(missing_ok=True)


def _perintah(pid: int) -> str:
    return subprocess.run(["ps", "-o", "args=", "-p", str(pid)], capture_output=True, text=True).stdout


def _catatan_agen(id_: str) -> list[dict]:
    f = video.folder(id_) / "agen.jsonl"
    L = []
    for x in f.read_text("utf8").splitlines() if f.is_file() else []:
        try:
            L.append(json.loads(x))
        except ValueError:
            pass
    return L


def _kemajuan(f: Path) -> float | None:
    m = re.findall(r"(\d+)/(\d+) frame", f.read_text("utf8", "replace")) if f.is_file() else []
    return int(m[-1][0]) / int(m[-1][1]) if m else None


# ------------------------------------------------------------- keadaan video
def ringkas(id_: str) -> dict:
    d, T = video.folder(id_), tinjauan.baca(id_)
    K, m = _kerja(id_), tinjauan.menunggu(T)
    A = json.loads((d / "arahan.json").read_text("utf8")) if (d / "arahan.json").is_file() else {}
    C = json.loads((d / "catatan.json").read_text("utf8")) if (d / "catatan.json").is_file() else {}
    ada = {n: (d / n).is_file() for n in ("draf.mp4", "final.mp4")}
    final_baru = ada["final.mp4"] and (d / "final.mp4").stat().st_mtime >= max((d / n).stat().st_mtime for n in ("rencana.json", "arahan.json") if (d / n).is_file())
    if K:
        status, kata = "bekerja", "Membuat video final" if K["apa"] == "final" else "Agen sedang bekerja"
    elif m:
        status, kata = "menunggu", f"{tinjauan.TAHAP[m]} menunggu kamu"
    elif final_baru and (tinjauan.sah(id_, T) or T["mode"] == "bebas"):
        status, kata = "jadi", "Siap tayang" if T["mode"] != "bebas" else "Jadi, belum ditinjau"
    elif ada["draf.mp4"] and tinjauan.sah(id_, T):
        status, kata = "berhenti", "Draf disetujui, final belum dibuat"
    elif tinjauan.terbuka(T):
        status, kata = "berhenti", "Catatanmu belum dikerjakan"
    elif ada["draf.mp4"]:
        status, kata = "berhenti", "Ada draf, belum diserahkan"
    else:
        status, kata = "berhenti", "Belum selesai"
    return {"id": id_, "judul": C.get("judul") or A.get("judul") or id_.replace("-", " ").capitalize(), "status": status, "kata": kata, "mode": T["mode"], "poster": ada["draf.mp4"] or ada["final.mp4"], "diubah": max((f.stat().st_mtime for f in d.iterdir() if f.is_file()), default=0)}


def daftar() -> list[dict]:
    L = [ringkas(d.name) for d in video.VIDEO.iterdir() if d.is_dir() and re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,60}", d.name) and not d.name.startswith(("uji-", "tes-"))] if video.VIDEO.is_dir() else []
    return sorted(L, key=lambda v: (("menunggu", "bekerja", "berhenti", "jadi").index(v["status"]), -v["diubah"]))


def _sebut_aksi(a: dict, b: dict, kartu: dict) -> str:
    """Satu aksi dalam kata biasa: "Raka jalan ke depan etalase"."""
    rapi = lambda x: kartu.get(x, str(x or "").split("@")[0].replace("_", " "))
    siapa, apa = rapi(a.get("siapa") or b.get("tokoh")), a.get("lakukan", "")
    if apa == "emosi":
        return f"{siapa} jadi {rapi(a.get('jadi'))}"
    benda, ke = a.get("benda"), a.get("ke")
    return " ".join(x for x in (siapa, rapi(apa), rapi(benda) if benda else "", f"ke {rapi(ke)}" if isinstance(ke, str) else "") if x)


def _naskah(id_: str) -> list[dict]:
    """Semua baris dengan waktunya bila suara sudah ada."""
    d = video.folder(id_)
    if not (d / "arahan.json").is_file():
        return []
    A = video.muat(id_)
    R = video.muat(id_, "rencana.json") if (d / "rencana.json").is_file() and (d / "rencana.json").stat().st_mtime >= (d / "arahan.json").stat().st_mtime else None
    w = {x["di"]: x for x in R["baris"]} if R and "baris" in R else {}
    kartu = {}
    for t in A["tokoh"]:
        n, k = video.nama_tokoh(t)
        f = AKAR / "tokoh" / f"{k}.json"
        kartu[n] = json.loads(f.read_text("utf8")).get("nama", n) if f.is_file() else n
    hasil = []
    for i, s in enumerate(A["adegan"]):
        for j, b in enumerate(s["baris"]):
            x = w.get(f"adegan[{i}].baris[{j}]")
            aksi = [_sebut_aksi(a, b, kartu) for a in b.get("aksi") or []]
            hasil.append({"baris": f"{i}.{j}", "adegan": i, "tempat": s.get("set") or A.get("set"), "niat": s.get("niat", ""), "tokoh": b.get("tokoh"), "nama": kartu.get(b.get("tokoh"), ""), "teks": b.get("teks") or "", "emosi": b.get("emosi") or "", "aksi": aksi, "mulai": x and x["mulai"], "selesai": x and x["selesai"]})
    return hasil


def _musik(id_: str) -> str:
    """Nama musik yang dipakai, dalam kata biasa."""
    if not (video.folder(id_) / "arahan.json").is_file():
        return ""
    A = video.muat(id_)
    L = dict.fromkeys(x for x in (A.get("musik", "tanpa"), *(s.get("musik") for s in A["adegan"])) if x)
    return ", ".join(x.split("/", 1)[-1].replace("_", " ") for x in L if x != "tanpa" or len(L) == 1)


def rinci(id_: str) -> dict:
    if not video.folder(id_).is_dir():
        raise LookupError(f'video "{id_}" tidak ada')
    d, T, L, K = video.folder(id_), tinjauan.baca(id_), _catatan_agen(id_), _kerja(id_)
    C = json.loads((d / "catatan.json").read_text("utf8")) if (d / "catatan.json").is_file() else {}
    putaran = max((i for i, x in enumerate(L) if x["jenis"] == "mulai"), default=0)  # hanya pekerjaan terakhir yang ditampilkan
    maju = None
    if K:
        maju = _kemajuan(d / "kerja.log") if K["apa"] == "final" else _kemajuan(AKAR / "out/kerja" / f"render-{id_}-draf.log") if L and L[-1].get("alat") == "render" else None
    awal = L[-1]["pada"] if L and K.get("apa") == "agen" else K.get("mulai", 0)
    sisa = round((time.time() - awal) * (1 - maju) / maju) if maju else None
    galat = ""
    if not K and (d / "kerja.json").is_file():
        akhir = L[-1] if L else {}
        apa = json.loads((d / "kerja.json").read_text("utf8"))["apa"]
        if apa == "agen":
            galat = "" if akhir.get("hasil") == "diserahkan" else akhir.get("hasil") or "Agen berhenti sebelum selesai"
        elif "GALAT:" in (isi := (d / "kerja.log").read_text("utf8", "replace")):
            galat = isi.split("GALAT:")[-1].strip()[:400]
    m = tinjauan.menunggu(T)
    return {**ringkas(id_), "kebutuhan": C.get("kebutuhan", ""), "milik_naskah": (d / "naskah.txt").is_file(), "tahap": m, "urutan": [{"id": n, "nama": tinjauan.TAHAP[n], "status": T["tahap"].get(n, {}).get("status", "")} for n in tinjauan.MODE.get(T["mode"], [])],
            "catatan": T["catatan"], "versi": T["versi"], "naskah": _naskah(id_), "musik": _musik(id_), "ada": {n: int((d / n).stat().st_mtime) if (d / n).is_file() else 0 for n in ("draf.mp4", "final.mp4", "audio.wav")},
            "kerja": K.get("apa", ""), "kemajuan": maju, "sisa": sisa, "galat": galat, "langkah": [{k: x.get(k) for k in ("pada", "jenis", "sebut", "isi", "hasil")} for x in L[putaran:] if x["jenis"] in ("mulai", "alat", "galat", "selesai")][-40:], "sebut": next((x["sebut"] for x in reversed(L) if x.get("sebut")), ""), "biaya": round(agen.pengeluaran(id_)), "batas": C.get("batas_rupiah", 3000), "llm": llm.siap()}


# ------------------------------------------------------------- perintah pemilik
def baru(j: dict) -> dict:
    judul, isi = str(j.get("judul") or "").strip(), str(j.get("isi") or "").strip()
    if not isi:
        raise ValueError("isi idenya dulu, satu kalimat cukup" if j.get("jenis") != "naskah" else "tempel naskahnya dulu")
    if len(isi) > 8000:
        raise ValueError("terlalu panjang. Batasnya 8.000 huruf")
    judul = judul or " ".join(isi.split()[:5]).strip(".,!?")
    dasar = re.sub(r"[^a-z0-9]+", "-", judul.lower()).strip("-")[:48] or "video"
    if dasar.startswith(("uji-", "tes-")):
        dasar = "video-" + dasar
    id_, n = dasar, 2
    while video.folder(id_).exists():
        id_, n = f"{dasar}-{n}", n + 1
    gaya = j.get("gaya") or "utama@1"
    ada = [f.stem for f in (AKAR / "gaya").glob("*.json")]
    if gaya not in ada:
        raise ValueError(f'gaya "{gaya}" tidak ada. {pilihan(gaya, ada)}')
    suara = j.get("suara") if j.get("suara") in PENYEDIA else "dalang"
    mode = j.get("mode") or "ringkas"
    if mode not in tinjauan.MODE:
        raise ValueError(f'mode "{mode}" tidak ada. {pilihan(mode, tinjauan.MODE)}')
    naskah = j.get("jenis") == "naskah"
    lagu = j.get("musik") or ""
    if lagu and lagu not in musik.nama_musik():
        raise ValueError(f'musik "{lagu}" tidak ada. {pilihan(lagu, ["tanpa", *SUASANA])}')
    lama = "" if naskah else f" Panjang sekitar {max(10, min(120, int(j.get('durasi') or 30)))} detik."
    minta = (f"Pakai naskah pemilik kata demi kata." if naskah else isi) + f'{lama} Judul: "{judul}". Di arahan isi "gaya": "{gaya}"' + (f' dan "suara": "{suara}"' if suara != "dalang" else "") + (f' dan "musik": "{lagu}"' if lagu else "") + "."
    alat.mulai(id_, minta, isi if naskah else "")
    f = video.folder(id_) / "catatan.json"
    video.tulis(f, {**json.loads(f.read_text("utf8")), "judul": judul, "batas_rupiah": 3000})
    tinjauan.pastikan(id_, mode)
    if llm.siap():
        _jalankan(id_, "agen", "kerjakan", id_)
    return {"id": id_, "agen": llm.siap()}


def putuskan(id_: str, j: dict) -> dict:
    if _kerja(id_):
        raise ValueError("agen masih bekerja")
    m = tinjauan.menunggu(tinjauan.baca(id_))
    tinjauan.putuskan(id_, bool(j.get("setuju")))
    if j.get("setuju") and m == "draf":
        _jalankan(id_, "final", "render", id_, "--mode", "final")
    elif llm.siap():
        _jalankan(id_, "agen", "kerjakan", id_)
    return {"ok": True}


def atur_agen(id_: str, j: dict) -> dict:
    if j.get("aksi") == "henti":
        _hentikan(id_)
        return {"ok": True}
    if j.get("aksi") == "tinjau":
        if _kerja(id_):
            raise ValueError("agen masih bekerja")
        tinjauan.buka_draf(id_)
        return {"ok": True}
    if j.get("aksi") == "final":
        _jalankan(id_, "final", "render", id_, "--mode", "final")
        return {"ok": True}
    if not llm.siap():
        raise ValueError("kunci LLM belum diisi. Buka Pengaturan")
    tinjauan.pastikan(id_)
    f = video.folder(id_) / "catatan.json"
    C = json.loads(f.read_text("utf8")) if f.is_file() else {"kebutuhan": "", "percobaan": {}}
    if agen.pengeluaran(id_) >= C.get("batas_rupiah", 3000):
        if not j.get("tambah"):
            raise ValueError("batas biaya video ini sudah tercapai")
        C["batas_rupiah"] = round(agen.pengeluaran(id_)) + 2000
    video.tulis(f, C)
    _jalankan(id_, "agen", "kerjakan", id_)
    return {"ok": True}


def daftar_musik() -> dict:
    return {"suasana": [{"id": k, "guna": v, "lagu": [{"id": n, "nama": n.replace("_", " ").capitalize(), "rasa": L["rasa"]} for n, L in LAGU.items() if L["suasana"] == k]} for k, v in SUASANA.items()],
            "sendiri": [{"id": n, "nama": n.split("/", 1)[1]} for n in musik.milik()]}


def cuplikan(nama: str) -> Path:
    if nama not in musik.nama_musik() or nama == "tanpa":
        raise LookupError("musik itu tidak ada")
    sumber = [AKAR / "panggung/lagu.py", AKAR / "panggung/musik.py", *(f for f in musik.SENDIRI.glob("*") if nama.startswith("sendiri/") and f.stem == nama.split("/", 1)[1])]
    f = CUPLIKAN / (nama.replace("/", "-") + ".wav")
    with _gembok:
        if not f.is_file() or f.stat().st_mtime < max(s.stat().st_mtime for s in sumber):
            musik.contoh(nama, f)
    return f


def ganti_musik(id_: str, j: dict) -> dict:
    with _gembok:
        if _kerja(id_):
            raise ValueError("agen masih bekerja")
        return tinjauan.ganti_musik(id_, str(j.get("lagu") or ""))


def simpan_kunci(j: dict) -> dict:
    """Tulis ke .env. Nilainya tidak pernah dikembalikan."""
    nama, nilai = j.get("nama"), str(j.get("nilai") or "").strip()
    if nama not in KUNCI:
        raise ValueError("nama kunci tidak dikenal")
    if re.search(r"[\s\"'#]", nilai) or len(nilai) > 400:
        raise ValueError("isinya tidak boleh memuat spasi, kutip, atau tanda #")
    if nama == "LLM_BASE_URL" and nilai and not nilai.startswith(("https://", "http://localhost", "http://127.0.0.1")):
        raise ValueError("alamat harus https, kecuali localhost")
    with _gembok:
        f = AKAR / ".env"
        L = [x for x in (f.read_text("utf8").splitlines() if f.is_file() else []) if x.partition("=")[0].strip() != nama]
        if nilai:
            L.append(f"{nama}={nilai}")
        t = f.with_name(".env.tmp")
        t.touch(mode=0o600)
        t.write_text("\n".join(L) + "\n", "utf8")
        os.replace(t, f)
    return keadaan_kunci()


def keadaan_kunci() -> dict:
    return {n: bool(lingkungan.kunci(n)) if n in RAHASIA else lingkungan.kunci(n) for n in KUNCI} | {"model_bawaan": llm.BAWAAN}


def lengkap(ulang: bool) -> dict:
    with _gembok:
        if ulang or not _kelengkapan:
            _kelengkapan[:] = [k for k in lingkungan.periksa() if k["nama"] != "Kunci ElevenLabs"]
    return {"mesin": lingkungan.mesin(), "program": _kelengkapan, "kunci": keadaan_kunci()}


def poster(id_: str) -> Path:
    d = video.folder(id_)
    sumber = next((d / n for n in ("draf.mp4", "final.mp4") if (d / n).is_file()), None)
    f = d / "poster.jpg"
    if sumber and (not f.is_file() or f.stat().st_mtime < sumber.stat().st_mtime):
        subprocess.run([lingkungan.butuh("ffmpeg"), "-v", "error", "-y", "-ss", "4", "-i", str(sumber), "-frames:v", "1", "-vf", "scale=360:-2", str(f)], check=False)
    return f


class Penangan(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def log_message(self, *a):
        pass

    def _aman(self) -> bool:
        """Tolak DNS rebinding dan permintaan dari situs lain."""
        p = self.server.server_address[1]
        rumah = {f"127.0.0.1:{p}", f"localhost:{p}"}
        if self.headers.get("Host") not in rumah:
            return False
        asal = self.headers.get("Origin")
        if asal and asal not in {f"http://{r}" for r in rumah}:
            return False
        return self.command in ("GET", "HEAD") or (self.headers.get("X-Panggung") == "1" and (self.headers.get("Content-Type") or "").startswith("application/json"))

    def _kirim(self, kode: int, isi: bytes, jenis: str, **lain) -> None:
        self.send_response(kode)
        self.send_header("Content-Type", jenis)
        self.send_header("Content-Length", str(len(isi)))
        for k, v in {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff", "Referrer-Policy": "no-referrer", "Content-Security-Policy": "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'", **lain}.items():
            self.send_header(k.replace("_", "-"), v)
        self.end_headers()
        if self.command != "HEAD":
            self.wfile.write(isi)

    def _json(self, d, kode=200):
        self._kirim(kode, json.dumps(d, ensure_ascii=False).encode(), "application/json; charset=utf-8")

    def _berkas(self, f: Path, unduh=""):
        """Berkas dengan Range, supaya video bisa digeser."""
        if not f.is_file():
            return self._json({"galat": "berkas belum ada"}, 404)
        n, m = f.stat().st_size, re.fullmatch(r"bytes=(\d*)-(\d*)", self.headers.get("Range") or "")
        a, b = 0, n - 1
        if m and (m[1] or m[2]):
            a = int(m[1]) if m[1] else max(0, n - int(m[2]))
            b = min(int(m[2]), n - 1) if m[1] and m[2] else n - 1
            if a > b or a >= n:
                return self._kirim(416, b"", "text/plain", Content_Range=f"bytes */{n}")
        self.send_response(206 if m else 200)
        self.send_header("Content-Type", mimetypes.guess_type(f.name)[0] or "application/octet-stream")
        self.send_header("Content-Length", str(b - a + 1))
        self.send_header("Accept-Ranges", "bytes")
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        if m:
            self.send_header("Content-Range", f"bytes {a}-{b}/{n}")
        if unduh:
            self.send_header("Content-Disposition", f'attachment; filename="{unduh}"')
        self.end_headers()
        if self.command == "HEAD":
            return
        with f.open("rb") as h:
            h.seek(a)
            sisa = b - a + 1
            while sisa > 0 and (x := h.read(min(262144, sisa))):
                self.wfile.write(x)
                sisa -= len(x)

    def _layani(self, f):
        try:
            if not self._aman():
                self.close_connection = True
                return self._json({"galat": "permintaan ditolak"}, 403)
            f()
        except LookupError as e:
            self._json({"galat": str(e.args[0])}, 404)
        except (ValueError, RuntimeError, TypeError) as e:
            self._json({"galat": str(e)[:600]}, 400)
        except (BrokenPipeError, ConnectionResetError):
            self.close_connection = True

    def do_GET(self):
        self._layani(self._ambil)

    do_HEAD = do_GET

    def _ambil(self):
        u = urlsplit(self.path)
        j = unquote(u.path)
        if j in ("/", "/app.js", "/app.css"):
            f = HALAMAN / (j[1:] or "index.html")
            return self._kirim(200, f.read_bytes(), {".html": "text/html", ".js": "text/javascript", ".css": "text/css"}[f.suffix] + "; charset=utf-8")
        if m := re.fullmatch(r"/huruf/(600|800|badan)", j):
            return self._berkas(AKAR / "aset/huruf" / HURUF[m[1]])
        if m := re.fullmatch(r"/gambar/([a-z-]+)\.jpg", j):
            return self._berkas(HALAMAN / f"{m[1]}.jpg")
        if j == "/api/musik":
            return self._json(daftar_musik())
        if m := re.fullmatch(r"/cuplikan/([a-z_]+|sendiri/[^/]+)", j):
            return self._berkas(cuplikan(m[1]))
        if j == "/api/video":
            return self._json({"video": daftar(), "llm": llm.siap()})
        if j == "/api/lengkap":
            return self._json(lengkap("ulang" in u.query))
        if m := re.fullmatch(r"/api/video/([^/]+)", j):
            return self._json(rinci(m[1]))
        if m := re.fullmatch(r"/berkas/([^/]+)/(.+)", j):
            if not BOLEH.fullmatch(m[2]):
                raise LookupError("berkas tidak tersedia")
            f = poster(m[1]) if m[2] == "poster.jpg" else video.folder(m[1]) / m[2]
            return self._berkas(f, f"{m[1]}.mp4" if "unduh" in u.query else "")
        raise LookupError("halaman tidak ada")

    def do_POST(self):
        self._layani(self._ubah)

    def _ubah(self):
        n = int(self.headers.get("Content-Length") or 0)
        if n > 100_000:
            self.close_connection = True
            raise ValueError("isi terlalu besar")
        j = json.loads(self.rfile.read(n) or b"{}")
        if not isinstance(j, dict):
            raise ValueError("isi harus berupa objek")
        if self.path == "/api/video":
            return self._json(baru(j))
        if self.path == "/api/kunci":
            return self._json(simpan_kunci(j))
        m = re.fullmatch(r"/api/video/([^/]+)/(catatan|hapus|ulangi|putuskan|agen|musik)", self.path)
        if not m:
            raise LookupError("perintah tidak ada")
        id_, apa = m[1], m[2]
        if not video.folder(id_).is_dir():
            raise LookupError(f'video "{id_}" tidak ada')
        t = j.get("t")
        h = {"catatan": lambda: tinjauan.catat(id_, j.get("isi", ""), j.get("baris", ""), round(float(t), 2) if t is not None else None), "hapus": lambda: tinjauan.hapus(id_, int(j["no"])), "ulangi": lambda: tinjauan.ulangi(id_, int(j["no"]), j.get("isi", "")),
             "putuskan": lambda: putuskan(id_, j), "agen": lambda: atur_agen(id_, j), "musik": lambda: ganti_musik(id_, j)}[apa]()
        self._json(h)


def buat_server(port: int) -> ThreadingHTTPServer:
    ThreadingHTTPServer.daemon_threads = True
    return ThreadingHTTPServer(("127.0.0.1", port), Penangan)


def jalan(port: int = 4173, buka: bool = True) -> None:
    s = None
    for p in range(port, port + 20):
        try:
            s = buat_server(p)
            break
        except OSError:
            continue
    if not s:
        raise RuntimeError(f"port {port} sampai {port + 19} sedang dipakai. Coba --port lain")
    alamat = f"http://localhost:{s.server_address[1]}"
    print(f"Aplikasi: {alamat}\nTekan Ctrl+C untuk menutup", flush=True)
    if buka:
        threading.Timer(0.4, webbrowser.open, [alamat]).start()
    try:
        s.serve_forever()
    except KeyboardInterrupt:
        print("Ditutup. Pekerjaan yang sedang berjalan tetap diteruskan.")
