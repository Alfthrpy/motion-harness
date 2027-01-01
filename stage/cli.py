"""Perintah `stage`. Perilakunya sama dengan alat MCP."""
import argparse
import json
import sys
from pathlib import Path


def _cetak(d) -> None:
    print(d if isinstance(d, str) else json.dumps(d, ensure_ascii=False))


def _json(s: str):
    return json.loads(Path(s[1:]).read_text("utf8") if s.startswith("@") else s)


def utama(argumen=None) -> int:
    p = argparse.ArgumentParser(prog="stage", description="Harness video motion: tokoh 2D hidup di ruang 3D")
    s = p.add_subparsers(dest="perintah", required=True)
    b = lambda n, h: s.add_parser(n, help=h)
    b("lengkap", "periksa kelengkapan PC dan cara memasang yang kurang")
    b("unduh-model", "unduh model suara (sekitar 0,9 GB)")
    b("mcp", "jalankan server MCP lewat stdio")
    q = b("app", "buka aplikasi di peramban (localhost)")
    q.add_argument("--port", type=int, default=4173), q.add_argument("--jangan-buka", action="store_true")
    q = b("kerjakan", "jalankan agen bawaan untuk satu video; butuh kunci LLM")
    q.add_argument("id"), q.add_argument("--langkah", type=int, default=40)
    q = b("mulai", "mulai atau lanjutkan video")
    q.add_argument("id"), q.add_argument("--kebutuhan", default=""), q.add_argument("--naskah", help="file naskah pemilik")
    q = b("panduan", "panduan per topik")
    q.add_argument("topik", nargs="?", default="")
    q = b("cari", "cari tokoh, set, aksi, emosi, benda, bunyi, modul, gerak, kamera, musik, benda_set")
    q.add_argument("jenis"), q.add_argument("kata", nargs="*")
    q = b("arahan", "periksa dan simpan arahan dari file")
    q.add_argument("id"), q.add_argument("berkas"), q.add_argument("--baris", default="", help="ganti satu baris saja, misalnya 0.2")
    q = b("suara", "periksa, daftar, usul, pilih, biaya, buat")
    q.add_argument("aksi"), q.add_argument("id", nargs="?", default=""), q.add_argument("--penyedia", default=""), q.add_argument("--tokoh", default=""), q.add_argument("--pilih", default="")
    q = b("lihat", "lembar frame")
    q.add_argument("id"), q.add_argument("--waktu", help="detik dipisah koma"), q.add_argument("--baris", default="", help="misalnya 0.2")
    q = b("buat", "buat tokoh, figuran, gerak, modul, atau set dari JSON")
    q.add_argument("jenis"), q.add_argument("isi", help="JSON, atau @file.json"), q.add_argument("--kode", help="file .js untuk modul")
    q = b("periksa", "pemeriksaan teknis video")
    q.add_argument("id")
    q = b("render", "buat MP4")
    q.add_argument("--tanpa-tinjau", action="store_true", help="pemilik melewati persetujuan draf"), q.add_argument("id"), q.add_argument("--mode", default="draf", choices=["draf", "final"]), q.add_argument("--dari", type=float), q.add_argument("--sampai", type=float)
    q = b("set", "panggang set dari file denah")
    q.add_argument("denah"), q.add_argument("--sampel", type=int), q.add_argument("--atlas", type=int, default=2048)
    q = b("foto", "foto set dan denah atas")
    q.add_argument("set")
    q = b("lembar", "lembar tokoh; beberapa id = perbandingan siluet")
    q.add_argument("tokoh", nargs="+")
    q = b("setujui", "pemilik menyetujui tokoh, gerak, atau modul (tidak tersedia untuk agen di MCP)")
    q.add_argument("nama")
    a = p.parse_args(argumen)
    from . import environment
    c = a.perintah
    if c == "lengkap":
        kurang = 0
        print(environment.mesin())
        for k in environment.periksa():
            kurang += k["wajib"] and not k["ada"]
            print(f"{'ada   ' if k['ada'] else 'KURANG' if k['wajib'] else 'tidak '} {k['nama']}: {k['info'] if k['ada'] else k['cara']}")
        return 1 if kurang else 0
    if c == "unduh-model":
        environment.unduh_model()
        return 0
    if c == "mcp":
        from .server import server
        server.run()
        return 0
    if c == "app":
        from .app import jalan
        jalan(a.port, not a.jangan_buka)
        return 0
    if c == "kerjakan":
        from .agent import kerjakan
        _cetak(kerjakan(a.id, a.langkah))
        return 0
    from . import tools
    if c == "mulai":
        _cetak(tools.mulai(a.id, a.kebutuhan, Path(a.naskah).read_text("utf8") if a.naskah else ""))
    elif c == "panduan":
        _cetak(tools.panduan(a.topik))
    elif c == "cari":
        _cetak(tools.cari(a.jenis, " ".join(a.kata)))
    elif c == "arahan":
        _cetak(tools.tulis_arahan(a.id, Path(a.berkas).read_text("utf8"), a.baris))
    elif c == "suara":
        _cetak(tools.suara(a.aksi, a.id, a.penyedia, a.tokoh, a.pilih))
    elif c == "lihat":
        _cetak(tools.lihat(a.id, [float(x) for x in a.waktu.split(",")] if a.waktu else None, a.baris))
    elif c == "buat":
        isi = _json(a.isi)
        if a.kode:
            isi["kode"] = Path(a.kode).read_text("utf8")
        _cetak(tools.buat(a.jenis, isi))
    elif c == "periksa":
        _cetak(tools.periksa(a.id))
    elif c == "render":
        from . import review, video
        if a.mode == "final" and not a.tanpa_tinjau:
            review.jaga(a.id, "final")
        _cetak(video.render(a.id, a.mode, a.dari, a.sampai))
    elif c == "set":
        from .factory.set import bangun
        gpu = next(k["ada"] for k in environment.periksa() if k["nama"] == "GPU NVIDIA") if a.sampel is None else False
        from .factory.photo import foto
        denah = json.loads(Path(a.denah).read_text("utf8"))
        _cetak({**bangun(denah, sampel=a.sampel or (256 if gpu else 24), atlas=a.atlas), **foto(denah["id"])})
    elif c == "foto":
        from .factory.photo import foto
        _cetak(foto(a.set))
    elif c == "lembar":
        from . import characters
        _cetak(characters.lembar(*a.tokoh))
    elif c == "setujui":
        from . import modules, characters
        _cetak(characters.setujui(a.nama) if "@" in a.nama else modules.setujui(a.nama))
    return 0


def main() -> None:
    try:
        raise SystemExit(utama())
    except (ValueError, RuntimeError, FileNotFoundError) as e:
        print(f"GALAT: {e}", file=sys.stderr)
        raise SystemExit(1) from None


if __name__ == "__main__":
    main()
