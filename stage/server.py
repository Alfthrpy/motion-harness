"""Server MCP. Galat dikembalikan sebagai teks yang bisa langsung diperbaiki."""
import functools
import io
from contextlib import redirect_stdout

from mcp.server.mcpserver import Image, MCPServer

from . import alat, tinjauan

server = MCPServer("panggung", instructions="Membuat video motion dengan tokoh 2D di ruang 3D. Mulai dengan mulai(id), lalu panduan('arahan'). Arahan menempel ke kata, bukan detik. Jangan mengubah naskah pemilik. Setelah serahkan(), berhenti dan tunggu pemilik. Jangan menyatakan hasil bagus.")


def mulai(id: str, kebutuhan: str = "", naskah: str = "") -> dict:
    h = alat.mulai(id, kebutuhan, naskah)
    return {**alat.mulai(id), "baru": h["baru"]} if tinjauan.pastikan(id) else h


def tulis_arahan(id: str, arahan: dict | str, baris: str = "") -> dict:
    tinjauan.jaga(id, "arahan")
    h = alat.tulis_arahan(id, arahan, baris)
    return {**h, "langkah_berikutnya": tinjauan.untuk_agen(id)[1] or h["langkah_berikutnya"]}


def suara(aksi: str, id: str = "", penyedia: str = "", tokoh_: str = "", pilih: str = "") -> dict:
    if aksi == "buat":
        tinjauan.jaga(id, "suara")
    return alat.suara(aksi, id, penyedia, tokoh_, pilih)


def render(id: str, mode: str = "draf", tunggu: int = 50) -> dict:
    tinjauan.jaga(id, "final" if mode == "final" else "draf")
    return alat.render(id, mode, tunggu)


def periksa(id: str) -> dict:
    h = alat.periksa(id)
    return h if h["jumlah"] else {**h, "langkah_berikutnya": tinjauan.untuk_agen(id)[1] or h["langkah_berikutnya"]}


for f in (mulai, tulis_arahan, suara, render, periksa):  # versi agen dari alat yang sama, dengan titik tinjau pemilik
    f.__doc__ = getattr(alat, f.__name__).__doc__
ALAT = {f.__name__: f for f in (mulai, alat.panduan, alat.cari, tulis_arahan, suara, alat.buat, periksa, render, tinjauan.serahkan, tinjauan.jawab_catatan)}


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
            h = alat.lihat(id, waktu, baris)
        return [str(h), Image(path=h["lembar"])]
    except (ValueError, RuntimeError) as e:
        return [f"GALAT: {str(e)[:2000]}"]
