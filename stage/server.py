"""Server MCP. Galat dikembalikan sebagai teks yang bisa langsung diperbaiki."""
import functools
import io
from contextlib import redirect_stdout

from mcp.server.mcpserver import Image, MCPServer

from . import tools, review

server = MCPServer("stage", instructions="Membuat video motion dengan tokoh 2D di ruang 3D. Mulai dengan mulai(id), lalu panduan('direction'). Arahan menempel ke kata, bukan detik. Jangan mengubah naskah pemilik. Setelah serahkan(), berhenti dan tunggu pemilik. Jangan menyatakan hasil bagus.")


def mulai(id: str, kebutuhan: str = "", naskah: str = "") -> dict:
    h = tools.mulai(id, kebutuhan, naskah)
    return {**tools.mulai(id), "baru": h["baru"]} if review.pastikan(id) else h


def tulis_arahan(id: str, arahan: dict | str, baris: str = "") -> dict:
    review.jaga(id, "arahan")
    h = tools.tulis_arahan(id, arahan, baris)
    return {**h, "langkah_berikutnya": review.untuk_agen(id)[1] or h["langkah_berikutnya"]}


def suara(aksi: str, id: str = "", penyedia: str = "", tokoh_: str = "", pilih: str = "") -> dict:
    if aksi == "buat":
        review.jaga(id, "suara")
    return tools.suara(aksi, id, penyedia, tokoh_, pilih)


def render(id: str, mode: str = "draf", tunggu: int = 50) -> dict:
    review.jaga(id, "final" if mode == "final" else "draf")
    return tools.render(id, mode, tunggu)


def periksa(id: str) -> dict:
    h = tools.periksa(id)
    return h if h["jumlah"] else {**h, "langkah_berikutnya": review.untuk_agen(id)[1] or h["langkah_berikutnya"]}


for f in (mulai, tulis_arahan, suara, render, periksa):  # versi agen dari alat yang sama, dengan titik tinjau pemilik
    f.__doc__ = getattr(tools, f.__name__).__doc__
ALAT = {f.__name__: f for f in (mulai, tools.panduan, tools.cari, tulis_arahan, suara, tools.buat, periksa, render, review.serahkan, review.jawab_catatan)}


def _alat(f):
    @functools.wraps(f)
    def aman(*a, **k):
        try:
            with redirect_stdout(io.StringIO()):  # stdout milik protokol
                return f(*a, **k)
        except (ValueError, RuntimeError, FileNotFoundError, KeyError) as e:
            return {"galat": str(e)[:3000], "langkah_berikutnya": "Perbaiki sesuai pesan, lalu panggil lagi"}
    return server.tool()(aman)


for f in ALAT.values():
    _alat(f)


@server.tool()
def lihat(id: str, waktu: list[float] | None = None, baris: str = "") -> list:
    """Lembar frame sebagai gambar. baris="0.2" menampilkan enam frame dari adegan 0 baris 2."""
    try:
        with redirect_stdout(io.StringIO()):
            h = tools.lihat(id, waktu, baris)
        return [str(h), Image(path=h["lembar"])]
    except (ValueError, RuntimeError) as e:
        return [f"GALAT: {str(e)[:2000]}"]
