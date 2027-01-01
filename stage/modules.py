"""Modul kode dan rangkaian gerak buatan agen: karantina, uji otomatis, lalu pustaka (SPEC-011)."""
import base64
import hashlib
import json
import re
import subprocess
from difflib import SequenceMatcher
from pathlib import Path

from .direction import _periksa_rangkaian, pustaka
from .environment import AKAR, butuh
from .suggest import pilihan

NAMA = re.compile(r"[a-z][a-z0-9_]{1,40}")
# Peramban sudah terputus dari jaringan. Daftar ini memberi pesan yang jelas dan menutup jalan pintas yang merusak pengulangan.
LARANGAN = {
    r"\bimport\b": "modul tidak boleh mengimpor. Three.js ada di alat.THREE",
    r"\b(fetch|XMLHttpRequest|WebSocket|WebTransport|EventSource|RTCPeerConnection|sendBeacon|Worker|SharedWorker)\b": "modul tidak boleh memakai jaringan atau pekerja",
    r"\bDate\b|performance\s*\.\s*now": "waktu hanya dari t di gambar(t)",
    r"Math\s*\.\s*random|\bcrypto\b": "pakai alat.acak(alat.seed, nomor), supaya hasilnya selalu sama",
    r"\b(eval|Function|constructor)\b": "kode tidak boleh dibuat saat berjalan",
    r"\b(setTimeout|setInterval|requestAnimationFrame|queueMicrotask)\b": "gambar hanya dari t; tanpa pewaktu",
    r"\b(window|globalThis|self|document|navigator|location|localStorage|sessionStorage|indexedDB|parent|top|frames)\b": "modul hanya memakai yang ada di alat. Kanvas: alat.kanvas(lebar, tinggi)",
}
MANIFES = ("guna", "isi", "contoh")


class GalatModul(ValueError):
    pass


def _tanpa_komentar(s: str) -> str:
    return re.sub(r"/\*.*?\*/|(?<![:'\"])//[^\n]*", " ", s, flags=re.S)


def periksa_kode(kode: str) -> list[str]:
    g, k = [], _tanpa_komentar(kode)
    if len(kode) > 20000:
        g.append(f"{len(kode)} huruf; maksimal 20000")
    if not re.search(r"export\s+(async\s+)?function\s+bangun\s*\(|export\s+const\s+bangun\b", k):
        g.append("tulis: export function bangun(alat, isi) { ...; return { gambar(t) { ... } }; }")
    for pola, sebab in LARANGAN.items():
        m = re.search(pola, k)
        if m:
            g.append(f'baris {k[:m.start()].count(chr(10)) + 1}: "{m[0]}" dilarang. {sebab}')
    return g


def kembaran(nama: str, guna: str, kode: str = "") -> str | None:
    """Modul atau gerak lama yang sangat mirip; yang lama sebaiknya dipakai atau diperluas."""
    kata = lambda s: {w for w in re.findall(r"[a-z]{3,}", s.lower()) if w not in ("yang", "dan", "untuk", "dengan", "dari", "satu")}
    for f in [*(AKAR / "modules").glob("*.json"), *(AKAR / "library/gestures").glob("*.json")]:
        if f.stem == nama:
            continue
        m = json.loads(f.read_text("utf8"))
        a, b = kata(guna), kata(m.get("guna", ""))
        mirip_guna = len(a & b) / max(1, len(a | b))
        js = f.with_suffix(".js")
        mirip_kode = SequenceMatcher(None, _tanpa_komentar(kode), _tanpa_komentar(js.read_text("utf8")), autojunk=False).quick_ratio() if kode and js.is_file() else 0
        if mirip_guna > 0.6 or (mirip_kode > 0.97 and mirip_guna > 0.25):
            return f.stem
    return None


def buat_modul(nama: str, kode: str, manifes: dict, set_: str = "uji@1", ganti: bool = False) -> dict:
    """Simpan ke karantina setelah lolos uji. Modul pustaka tidak ditimpa; buat nama baru, mis. hujan2."""
    _nama(nama)
    g = periksa_kode(kode)
    g += [f'manifes.{k}: belum diisi' for k in MANIFES if k not in manifes]
    lama = AKAR / "modules" / f"{nama}.json"
    if lama.is_file() and json.loads(lama.read_text("utf8")).get("status") == "pustaka":
        g.append(f'"{nama}" sudah di pustaka dan dipakai video lain. Pakai nama baru, misalnya {nama}2')
    k = None if ganti else kembaran(nama, str(manifes.get("guna", "")), kode)
    if k:
        g.append(f'mirip dengan "{k}" yang sudah ada. Pakai itu, atau kirim ulang dengan ganti=true bila memang berbeda')
    if g:
        raise GalatModul("Modul belum bisa dipakai:\n- " + "\n- ".join(g))
    f = AKAR / "modules" / f"{nama}.js"
    f.parent.mkdir(exist_ok=True)
    coba = f.with_name(f"_coba_{nama}.js")
    coba.write_text(kode, "utf8")
    try:
        h = uji(coba, manifes.get("contoh") or {}, set_)
        if not h["lolos"]:
            raise GalatModul("Modul gagal diuji:\n- " + "\n- ".join(h["galat"]))
        f.write_text(kode, "utf8")
    finally:
        coba.unlink(missing_ok=True)
    lama.write_text(json.dumps({"nama": nama, **{k: manifes[k] for k in MANIFES}, "pembuat": manifes.get("pembuat", "agen"), "lisensi": manifes.get("lisensi", "sama dengan repo"), "status": "karantina", "sidik": sidik(f), "ms": h["ms"]}, ensure_ascii=False, indent=1), "utf8")
    gambar = AKAR / "out/modules" / f"{nama}.png"
    gambar.parent.mkdir(parents=True, exist_ok=True)
    gambar.write_bytes(base64.b64decode(h["gambar"]))
    return {"modul": nama, "status": "karantina", "diam": h["diam"], "gambar": str(gambar), "pakai": {"modul": [{"nama": nama, "isi": manifes["contoh"]}]}}


def uji(f: Path, isi: dict, set_: str) -> dict:
    try:
        p = subprocess.run([butuh("node"), str(AKAR / "tools/module_trial.mjs"), f.relative_to(AKAR).as_posix(), json.dumps(isi), set_], capture_output=True, text=True, cwd=AKAR, timeout=45)
        return json.loads(p.stdout.strip().splitlines()[-1])
    except (subprocess.TimeoutExpired, IndexError, ValueError):
        return {"lolos": False, "galat": ["pengujian berhenti tanpa hasil; kemungkinan perulangan tanpa akhir atau memori habis"]}


def sidik(f: Path) -> str:
    return hashlib.sha256(f.read_bytes()).hexdigest()[:16]


def _nama(nama: str) -> None:
    if not NAMA.fullmatch(nama or ""):
        raise GalatModul(f'nama "{nama}" tidak sah. Huruf kecil, angka, dan _, misalnya hujan_deras')


def buat_gerak(nama: str, langkah: list, guna: str) -> dict:
    _nama(nama)
    g = _periksa_rangkaian("gerak", {"langkah": langkah})
    if nama in pustaka()["aksi"]:
        g.append(f'"{nama}" sudah ada sebagai aksi bawaan')
    f = AKAR / "library/gestures" / f"{nama}.json"
    if f.is_file() and json.loads(f.read_text("utf8")).get("status") == "pustaka":
        g.append(f'"{nama}" sudah di pustaka. Pakai nama baru, misalnya {nama}2')
    k = kembaran(nama, guna)
    if k:
        g.append(f'mirip dengan "{k}" yang sudah ada')
    if g:
        raise GalatModul("Gerak belum bisa dipakai:\n- " + "\n- ".join(g[:10]))
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(json.dumps({"nama": nama, "guna": guna, "langkah": langkah, "status": "karantina"}, ensure_ascii=False, indent=1), "utf8")
    return {"gerak": nama, "status": "karantina", "pakai": {"lakukan": nama}}


def setujui(nama: str) -> dict:
    """Naikkan dari karantina ke pustaka. Hanya lewat CLI oleh pemilik, tidak tersedia di MCP."""
    for f in (AKAR / "modules" / f"{nama}.json", AKAR / "library/gestures" / f"{nama}.json"):
        if f.is_file():
            m = json.loads(f.read_text("utf8"))
            js = f.with_suffix(".js")
            if js.is_file() and sidik(js) != m["sidik"]:
                raise GalatModul(f'kode "{nama}" berubah sejak diuji. Uji ulang dengan stage buat modul')
            m["status"] = "pustaka"
            f.write_text(json.dumps(m, ensure_ascii=False, indent=1), "utf8")
            return m
    ada = [f.stem for f in [*(AKAR / "modules").glob("*.json"), *(AKAR / "library/gestures").glob("*.json")]]
    raise GalatModul(f'"{nama}" tidak ada. {pilihan(nama, ada)}')
